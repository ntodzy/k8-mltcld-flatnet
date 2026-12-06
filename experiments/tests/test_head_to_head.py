import copy
from contextlib import redirect_stdout
import hashlib
import io
import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from experiments.shared import common as common
from experiments.controls import setup as setup
from experiments.controls import run as runner
from experiments.studies import head_to_head as study
from experiments.datapaths import head_to_head_path as path_check
from experiments.analysis.analyze_head_to_head import block_means, summarize, contrasts, load
from experiments.analysis import analyze_head_to_head as analyzer


class HeadToHeadTests(unittest.TestCase):
    def test_sixteen_final_cells_per_rebuild_and_recorded_order(self):
        steps = study.plan(3, 42)
        self.assertEqual(len(steps), 48)
        self.assertEqual(steps, study.plan(3, 42))
        self.assertNotEqual(steps, study.plan(3, 43))
        expected = {(a,p) for a in study.AVAILABLE_ARCHITECTURES for p in ('baseline','optimized')}
        for block in range(1,4):
            selected = [s for s in steps if s['block']==block]
            self.assertEqual({(s['architecture'],s['profile']) for s in selected}, expected)
        self.assertEqual(len({s['name'] for s in steps}), 48)

    def test_native_selection_uses_fresh_paired_cells(self):
        self.assertEqual(len(study.plan(3, 42)), 48)
        steps = study.plan(3, 42, ['native-macvtap'])
        self.assertEqual(len(steps), 6)
        for block in range(1, 4):
            self.assertEqual({s['mode'] for s in steps if s['block'] == block},
                             {'direct-1450', 'direct-1450-bpf'})
        for selection in ([], ['native-macvtap']*2, ['unknown']):
            with self.assertRaises(ValueError):
                study.plan(3, 42, selection)

    def test_native_optimized_profile_keeps_direct_attachment_mtu_and_no_tunnel(self):
        mode = 'direct-1450-bpf'
        source = json.loads((common.ROOT/'infrastructure/config.example.json').read_text())
        original = copy.deepcopy(source)
        configured = setup.deployment_config(source, mode, Path('/tmp'))
        self.assertEqual(source, original)
        self.assertEqual(common.base_mode(mode), 'direct-1450')
        self.assertEqual(common.forwarding_profile(mode), 'bpf')
        self.assertNotIn(mode, common.MODES)
        self.assertIn(mode, common.ALL_MODES)
        self.assertEqual(common.mtu_profile(mode), dict(inner_mtu=1450, guest_mtu=1500,
                                                      physical_mtu=1500, cilium_mtu=1450))
        for host in configured['hypervisors']:
            self.assertEqual(host['network']['mode'], 'direct')
            self.assertEqual(host['network']['mtu'], 1500)
        inventory = setup.hypervisor_inventory(source, mode, Path('/tmp/ssh'), '10.75.0.0/24')
        self.assertEqual(inventory['all']['vars']['experiment_mode'], 'direct-1450')
        self.assertFalse(inventory['all']['vars']['experiment_direct_bridge'])
        runner.validate_runtime_routing({'routing': {'inter-host-routing-mode': 'Native',
                                                    'intra-host-routing-mode': 'BPF'}}, mode)
        with self.assertRaises(ValueError):
            runner.validate_runtime_routing({'routing': {'inter-host-routing-mode': 'Tunnel',
                                                        'intra-host-routing-mode': 'BPF'}}, mode)
        with self.assertRaises(ValueError):
            runner.validate_forwarding({'kube-proxy-replacement': 'false'}, mode)

    def test_native_control_requires_both_pod_cidrs_excluded_from_masquerading(self):
        cidrs = ['10.244.1.0/24', '10.244.2.0/24']
        runner.validate_native_cidr({'ipv4-native-routing-cidr': '10.244.0.0/16'}, cidrs)
        for data in ({}, {'ipv4-native-routing-cidr': '10.244.1.0/24'},
                     {'ipv4-native-routing-cidr': 'invalid'}):
            with self.assertRaises(ValueError):
                runner.validate_native_cidr(data, cidrs)

    def test_native_capture_requires_original_pod_ips_and_rejects_tunneling(self):
        import ipaddress
        def ip(src, dst, protocol):
            return struct.pack('!BBHHHBBH4s4s', 0x45, 0, 1450, 1, 0x4000, 64, protocol, 0,
                               ipaddress.IPv4Address(src).packed, ipaddress.IPv4Address(dst).packed)
        eth = bytes(12)+b'\x08\x00'
        ips = {'10.244.1.2', '10.244.2.3'}
        native = eth+ip('10.244.1.2', '10.244.2.3', 6)+bytes(20)
        tunnel = eth+ip('10.74.0.1', '10.74.0.2', 17)+struct.pack('!HHHH', 50000, 4789, 1480, 0)
        tunnel += b'\x08'+bytes(7)+native
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'capture.pcap'
            def write(frames):
                path.write_bytes(struct.pack('<IHHIIII', 0xa1b2c3d4, 2, 4, 0, 0, 128, 1)+
                    b''.join(struct.pack('<IIII', 0, 0, len(f), len(f))+f for f in frames))
            write([native])
            proof = path_check.validate_native_packets(path_check.vxlan_packets(path, ips, native=True))
            self.assertTrue(proof['source_ips_preserved'])
            self.assertEqual(proof['ip_max_length'], 1450)
            with self.assertRaises(ValueError):
                path_check.validate_native_packets(path_check.vxlan_packets(path, {'10.74.0.1', '10.244.2.3'}, native=True))
            write([native, tunnel])
            with self.assertRaisesRegex(ValueError, 'Encapsulated'):
                path_check.validate_native_packets(path_check.vxlan_packets(path, ips, native=True))
        expression = path_check.capture_filter(['10.244.1.0/24', '10.244.2.0/24'], native=True)
        self.assertIn('src net 10.244.1.0/24', expression)
        self.assertIn('port 8472 or port 4789', expression)

    def test_native_contrasts_keep_package_and_architecture_comparisons_separate(self):
        rows = [dict(architecture=a, profile=p, block=1, workload='multi', four_gbps=v)
                for a,p,v in [('native-macvtap','baseline',8), ('native-macvtap','optimized',9),
                              ('cilium-macvtap','optimized',4)]]
        differences = contrasts(rows)
        package = next(r for r in differences if r['comparison'] == 'native-macvtap optimized vs baseline')
        self.assertEqual(package['change_percent'], 12.5)
        comparison = next(r for r in differences if r['comparison'] == 'optimized cilium-macvtap vs native macvtap')
        self.assertEqual(comparison['reference'], 9)
        self.assertEqual(comparison['treatment'], 4)

    def test_native_only_analysis_does_not_omit_native_or_add_unmeasured_vxlan_rows(self):
        rows = [dict(architecture='native-macvtap', profile=p, block=b, workload='multi',
                     four_gbps=8 if p == 'baseline' else 9)
                for p in ('baseline', 'optimized') for b in (1, 2, 3)]
        state = dict(smoke=False, architectures=['native-macvtap'],
                     plan=[dict(architecture='native-macvtap')])
        with tempfile.TemporaryDirectory() as tmp, patch.object(analyzer, 'load', return_value=(state, rows)):
            report = analyzer.report(Path(tmp), Path(tmp)/'analysis', plots=False).read_text()
            self.assertIn('| native-macvtap |', report)
            self.assertNotIn('| cilium-macvtap |', report)
            self.assertIn('8.000', report)
            self.assertIn('9.000', report)

    def test_resume_cannot_add_native_to_a_saved_vxlan_collection(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/'infrastructure').mkdir()
            config = root/'infrastructure/config.json'
            config.write_text('{}')
            directory = root/'result'
            directory.mkdir()
            state = dict(study_type='vxlan-head-to-head', config_sha256=hashlib.sha256(config.read_bytes()).hexdigest(),
                         architectures=['cilium-macvtap'], plan=study.plan(3, 42, ['cilium-macvtap']))
            (directory/'collection.json').write_text(json.dumps(state))
            with patch.object(study, 'ROOT', root), patch.object(study, 'source_files', return_value=[]), \
                 patch.object(sys, 'argv', ['head_to_head.py', '--resume', str(directory),
                                           '--architectures', 'native-macvtap', '--dry-run']):
                with self.assertRaisesRegex(ValueError, 'Cannot change architectures'):
                    study.main()

    def test_sixteen_blocks_cover_every_final_order_position(self):
        steps = study.plan(16,42)
        for architecture in study.AVAILABLE_ARCHITECTURES:
            for profile in ('baseline','optimized'):
                self.assertEqual({i%16 for i,s in enumerate(steps) if (s['architecture'],s['profile'])==(architecture,profile)},set(range(16)))

    def test_cilium_attachment_variants_preserve_base_and_default_suite(self):
        source = json.loads((common.ROOT/'infrastructure/config.example.json').read_text())
        original = copy.deepcopy(source)
        for mode in common.CILIUM_TUNNEL_MODES:
            configured = setup.deployment_config(source,mode,Path('/tmp'))
            for host in configured['hypervisors']:
                self.assertEqual(host['network']['mode'],'bridge' if mode in common.DIRECT_BRIDGE_MODES else 'direct')
                self.assertEqual(host['network']['mtu'],1500)
            inventory = setup.hypervisor_inventory(source,mode,Path('/tmp/ssh'),'10.75.0.0/24')
            self.assertEqual(inventory['all']['vars']['experiment_mode'],'vxlan')
            self.assertEqual(inventory['all']['vars']['experiment_direct_bridge'],mode in common.DIRECT_BRIDGE_MODES)
        self.assertEqual(source,original)
        self.assertEqual(len(common.MODES),8)
        self.assertFalse(set(common.CILIUM_VARIANTS)&set(common.MODES))

    def test_optimized_cilium_requires_tunnel_and_bpf_without_native_fallback(self):
        status = {'routing':{'inter-host-routing-mode':'Tunnel','intra-host-routing-mode':'BPF'}}
        for mode in ('vxlan-bpf','vxlan-bridge-bpf'):
            runner.validate_runtime_routing(status,mode)
            runner.validate_forwarding({'kube-proxy-replacement':'true','enable-bpf-masquerade':'true',
                                        'enable-host-legacy-routing':'false'},mode)
            with self.assertRaises(ValueError):
                runner.validate_runtime_routing({'routing':{'inter-host-routing-mode':'Native','intra-host-routing-mode':'BPF'}},mode)

    def test_packet_captures_reject_nested_and_fragmented_paths(self):
        good = dict(port=8472, outer={'fragment':0},inner={'protocol':6,'fragment':0,'length':1450})
        self.assertEqual(path_check.validate_packets([good],8472)['matched_tcp_packets'],1)
        for key, value in [('port',4789),('inner',{'protocol':17,'fragment':0,'length':1450}),
                           ('outer',{'fragment':8192})]:
            broken = dict(good); broken[key]=value
            with self.assertRaises(ValueError):path_check.validate_packets([broken],8472)
        with self.assertRaises(ValueError):path_check.validate_packets([],8472)

    def test_pcap_extracts_actual_pod_endpoints_and_inner_length(self):
        def ip(src,dst,length,protocol):
            import ipaddress
            return struct.pack('!BBHHHBBH4s4s',0x45,0,length,1,0x4000,64,protocol,0,
                               ipaddress.IPv4Address(src).packed,ipaddress.IPv4Address(dst).packed)
        ethernet = bytes(12)+b'\x08\x00'
        frame = ethernet+ip('10.74.0.1','10.74.0.2',1500,17)+struct.pack('!HHHH',50000,8472,1480,0)
        frame += b'\x08'+bytes(7)+ethernet+ip('10.244.1.2','10.244.2.3',1450,6)+bytes(20)
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'capture.pcap'
            path.write_bytes(struct.pack('<IHHIIII',0xa1b2c3d4,2,4,0,0,128,1)+struct.pack('<IIII',0,0,len(frame),len(frame))+frame)
            packets=path_check.vxlan_packets(path,{'10.244.1.2','10.244.2.3'})
            self.assertEqual(len(packets),1)
            self.assertEqual(packets[0]['inner']['length'],1450)
            self.assertEqual(path_check.vxlan_packets(path,{'10.244.1.99','10.244.2.3'}),[])
            path.write_bytes(path.read_bytes()[:-1])
            with self.assertRaisesRegex(ValueError,'Truncated'):path_check.vxlan_packets(path,{'10.244.1.2','10.244.2.3'})

    def test_capture_filter_limits_inner_tcp_to_both_worker_pod_networks(self):
        expression=path_check.capture_filter(['10.244.2.0/24','10.244.3.0/24'])
        self.assertIn('udp[39] = 6',expression)
        self.assertIn('udp[42:4] & 0xffffff00',expression)
        self.assertIn('udp[46:4] & 0xffffff00',expression)
        self.assertIn('0xaf40200',expression)
        self.assertIn('0xaf40300',expression)
        with self.assertRaises(ValueError):path_check.capture_filter(['10.244.0.0/16','10.244.2.0/24'])
        with self.assertRaises(ValueError):path_check.capture_filter(['10.244.2.0/24'])

    def test_repetitions_are_averaged_before_between_rebuild_statistics(self):
        rows=[dict(architecture='host-vxlan',profile='baseline',block=b,workload='rr',mean_us=v)
              for b,values in [(1,[100,100,100]),(2,[300])] for v in values]
        blocks=block_means(rows)
        stats=summarize(blocks)[0]
        self.assertEqual(stats['mean_us'],200)
        self.assertEqual(stats['rebuilds'],2)
        self.assertEqual(stats['invocations'],4)
        self.assertAlmostEqual(stats['mean_us_between_boot_sd'],141.4213562)

    def test_contrasts_do_not_pair_different_rebuilds(self):
        blocks=[dict(architecture='host-vxlan',profile=p,block=b,workload='rr',mean_us=v)
                for b,p,v in [(1,'baseline',100),(1,'optimized',50),(2,'baseline',300)]]
        rows=contrasts(blocks)
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]['change_percent'],-50)

    def test_audit_rejects_wrong_attachment_queues_affinity_and_host_tunnel(self):
        mode='vxlan-bridge-bpf'
        audit={'worker-1':dict(experiment_mac='aa:bb:cc:dd:ee:ff',physical_interface='enoX',
            xml='<domain><devices><interface type="bridge"><mac address="aa:bb:cc:dd:ee:ff"/><model type="virtio"/>'
                '<source bridge="cs740br"/><driver name="vhost" queues="2"/></interface></devices></domain>',
            links=[dict(ifname='enoX',mtu=1500,master='cs740br'),dict(ifname='cs740br',mtu=1500,ifindex=2)],
            vhost={'123':[2]})}
        env={'worker-1':dict(channels='Current hardware settings:\nCombined: 2',interface={'mtu':1500})}
        study.validate_audit(mode,'optimized',audit,env)
        for mutation in ('tunnel','affinity','queues','attachment'):
            broken=copy.deepcopy(audit)
            if mutation=='tunnel':broken['worker-1']['links'].append(dict(ifname='cs740hvx'))
            elif mutation=='affinity':broken['worker-1']['vhost']['123']=[1,2]
            elif mutation=='queues':broken['worker-1']['xml']=broken['worker-1']['xml'].replace('queues="2"','queues="1"')
            else:broken['worker-1']['xml']=broken['worker-1']['xml'].replace('type="bridge"','type="direct"')
            with self.assertRaises(ValueError):study.validate_audit(mode,'optimized',broken,env)

    def test_partial_pin_failure_restores_affinity_before_replacing_queues(self):
        events=[]
        def configure(*args,**kwargs):events.append('queues-'+str(kwargs['queues']))
        def pin(*args,**kwargs):
            events.append('pin')
            raise RuntimeError('injected partial pin failure')
        with tempfile.TemporaryDirectory() as tmp, patch.object(study,'run_logged'), \
             patch.object(study.queues,'configure',side_effect=configure), \
             patch.object(study.affinity,'configure',side_effect=pin), \
             patch.object(study,'restore_affinity',side_effect=lambda *args:events.append('restore')):
            with self.assertRaisesRegex(RuntimeError,'partial pin'):
                study.execute_case(Path(tmp),dict(mode='vxlan-bpf',profile='optimized'),{},Path(tmp))
        self.assertEqual(events,['queues-2','pin','restore','queues-1'])

    def test_failed_affinity_restoration_does_not_replace_threads(self):
        events=[]
        with tempfile.TemporaryDirectory() as tmp, patch.object(study,'run_logged'), \
             patch.object(study.queues,'configure',side_effect=lambda *a,**kw:events.append(kw['queues'])), \
             patch.object(study.affinity,'configure',side_effect=RuntimeError('partial pin')), \
             patch.object(study,'restore_affinity',side_effect=RuntimeError('restoration failed')):
            with self.assertRaisesRegex(RuntimeError,'restoration failed'):
                study.execute_case(Path(tmp),dict(mode='vxlan-bpf',profile='optimized'),{},Path(tmp))
        self.assertEqual(events,[2])

    def test_policy_rejects_expiry_external_constraints_and_wrong_effective_limit(self):
        def holder(before=study.DEFAULT_QOS,effective=10,expired=False):
            return SimpleNamespace(records=[dict(kind='ready',before_us=before,effective_us=effective)],
                                   process=SimpleNamespace(poll=lambda:0 if expired else None))
        study.validate_policy([holder(),holder()],'optimized')
        for bad in (holder(before=10),holder(effective=100),holder(expired=True)):
            with self.assertRaises(ValueError):study.validate_policy([holder(),bad],'optimized')
        with self.assertRaises(ValueError):study.validate_policy([holder()],'optimized')

    def test_service_profile_rejects_stale_proxy_or_masquerade_state(self):
        for profile, proxy, flag in [('baseline',True,'false'),('optimized',False,'true')]:
            data={'kube-proxy-replacement':flag,'enable-bpf-masquerade':flag}
            statuses={vm:{'kube-proxy-replacement':{'mode':flag},
                          'masquerading':{'mode':'BPF' if profile=='optimized' else 'IPTables','enabled':True}}
                      for vm in ('worker-1','worker-2')}
            study.validate_services(data,proxy,profile,statuses)
            with self.assertRaises(ValueError):study.validate_services(data,not proxy,profile,statuses)
            data['enable-bpf-masquerade']='false' if flag=='true' else 'true'
            with self.assertRaises(ValueError):study.validate_services(data,proxy,profile,statuses)
        # The pinned chart omits the disabled masquerade flag. Live agent proof
        # is still required; an omitted config key alone is not runtime proof.
        del data['enable-bpf-masquerade']
        data['kube-proxy-replacement']='false'
        for status in statuses.values():
            status['kube-proxy-replacement']['mode']='False'
            status['masquerading']['mode']='IPTables'
        study.validate_services(data,True,'baseline',statuses)
        statuses['worker-1']['masquerading']['mode']='BPF'
        with self.assertRaises(ValueError):study.validate_services(data,True,'baseline',statuses)

    def test_fixed_hardware_identity_excludes_guest_reboots_and_queue_changes(self):
        env={'worker-1':dict(kernel='6.8',boot_id='first'),
             'hypervisor-a':dict(kernel='6.8',boot_id='host-boot',policy={'nic':'unchanged'})}
        audit={'worker-1':dict(xml='<domain><vcpu>2</vcpu><memory unit="KiB">4096</memory></domain>')}
        first=study.hardware_fingerprint(env,audit)
        env['worker-1']['boot_id']='second'
        self.assertEqual(first,study.hardware_fingerprint(env,audit))
        env['hypervisor-a']['policy']['nic']='changed'
        self.assertNotEqual(first,study.hardware_fingerprint(env,audit))

    def test_source_snapshot_covers_deployment_without_credentials_or_generated_files(self):
        paths={str(p.relative_to(common.ROOT)) for p in study.source_files()}
        self.assertIn('infrastructure/deploy.sh',paths)
        self.assertIn('infrastructure/terraform/modules/qemu_vms/main.tf',paths)
        self.assertIn('infrastructure/ansible/files/set-macvtap-mtu.py',paths)
        self.assertIn('infrastructure/kubernetes/cluster-config.yml',paths)
        self.assertNotIn('infrastructure/config.json',paths)
        self.assertFalse(any('/generated/' in p or '/.terraform/' in p for p in paths))

    def test_incomplete_collection_requires_partial_and_excludes_failed_attempts(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            state=dict(study_type='vxlan-head-to-head',status='failed',plan=[dict(status='failed',attempts=[])])
            (root/'collection.json').write_text(json.dumps(state))
            with self.assertRaisesRegex(ValueError,'incomplete'):load(root)
            self.assertEqual(load(root,partial=True)[1],[])

    def test_primary_source_revision_override_is_rejected_before_ssh(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/'infrastructure').mkdir()
            config=root/'infrastructure/config.json';config.write_text('{}')
            d=root/'result';d.mkdir()
            state=dict(study_type='vxlan-head-to-head',smoke=False,
                       config_sha256=hashlib.sha256(config.read_bytes()).hexdigest(),source_sha256={})
            (d/'collection.json').write_text(json.dumps(state))
            with patch.object(study,'ROOT',root),patch.object(study,'source_files',return_value=[]), \
                 patch.object(sys,'argv',['head_to_head.py','--resume',str(d),'--accept-smoke-source-change','--dry-run']):
                with self.assertRaisesRegex(ValueError,'Primary measurements'):study.main()

    def test_explicit_development_revision_keeps_old_passed_attempt_and_snapshot(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/'infrastructure').mkdir()
            config=root/'infrastructure/config.json';config.write_text('{}')
            source=root/'runner.py';source.write_text('new source')
            d=root/'result';d.mkdir()
            state=dict(study_type='vxlan-head-to-head',smoke=True,samples=1,scopes=['cross-host','same-host'],git_snapshot='old-git',
                       config_sha256=hashlib.sha256(config.read_bytes()).hexdigest(),source_sha256={'runner.py':'old-hash'},
                       plan=[dict(status='passed',attempts=[dict(directory='old-attempt',status='passed')])])
            original=json.dumps(state);(d/'collection.json').write_text(original)
            output=io.StringIO()
            with patch.object(study,'ROOT',root),patch.object(study,'source_files',return_value=[source]), \
                 patch.object(sys,'argv',['head_to_head.py','--resume',str(d),'--accept-smoke-source-change','--dry-run']), \
                 patch.object(study.subprocess,'check_output',return_value='new-git\n'),redirect_stdout(output):study.main()
            revised=json.loads(output.getvalue().split('\n',1)[1])
            self.assertEqual(revised['source_revisions'][0]['source_sha256'],{'runner.py':'old-hash'})
            self.assertEqual(revised['source_revisions'][1]['git_snapshot'],'new-git')
            self.assertEqual(revised['plan'][0]['attempts'][0]['source_revision'],0)
            self.assertEqual((d/'collection.json').read_text(),original)

    def test_failed_collection_stays_running_until_baseline_restoration_finishes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            state=dict(plan=[dict(name='case',mode='vxlan',profile='baseline',status='pending',attempts=[])],
                       restore_mode='vxlan')
            observed=[]
            def during_restore(*args):
                current=json.loads((root/'collection.json').read_text())
                observed.append((current['status'],current['phase'],current['measurement_status']))
            with patch.object(study,'restore_affinity'),patch.object(study,'execute_case',side_effect=RuntimeError('injected measurement failure')), \
                 patch.object(study,'run_logged',side_effect=during_restore),patch.object(study.queues,'configure'), \
                 patch.object(study,'environment',return_value={}),patch.object(study,'host_audit',return_value={}), \
                 patch.object(study,'validate_audit'),patch.object(study,'requests',return_value=[]), \
                 patch.object(study,'validate_policy'),patch.object(study,'close_requests'):
                with self.assertRaisesRegex(RuntimeError,'injected measurement failure'):study.execute(root,state)
            self.assertEqual(observed,[('running','restoring-baseline','failed')])
            self.assertEqual(state['status'],'failed')
            self.assertEqual(state['restoration']['status'],'passed')

    def test_resume_publishes_live_preflight_before_slow_remote_checks(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);state=dict(status='failed',error='old failure',plan=[],restore_mode='vxlan')
            observed=[]
            def fail_preflight(*args):
                observed.append(json.loads((root/'collection.json').read_text()))
                raise RuntimeError('unreachable during preflight')
            with patch.object(study,'restore_affinity',side_effect=fail_preflight):
                with self.assertRaisesRegex(RuntimeError,'unreachable during preflight'):study.execute(root,state)
            self.assertEqual(observed[0]['status'],'running')
            self.assertEqual(observed[0]['phase'],'preflight')
            self.assertNotIn('error',observed[0])


if __name__=='__main__':unittest.main()
