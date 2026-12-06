import copy
from contextlib import redirect_stdout
import importlib.util
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from experiments.shared import common as common
from experiments.controls import setup as setup
from experiments.controls import run as runner
from experiments.studies import head_to_head as study
from experiments.datapaths import host_macvtap as host_macvtap
from experiments.analysis.analyze_head_to_head import contrasts

spec=importlib.util.spec_from_file_location('host_device',common.ROOT/'infrastructure/ansible/files/host-vxlan-device.py')
device=importlib.util.module_from_spec(spec);spec.loader.exec_module(device)


def audit_data():
    return dict(experiment_mac='02:74:00:00:00:01',physical_interface='enoX',vtep='10.75.0.1',peers=['10.75.0.2'],
        xml='<domain><devices><interface type="direct"><mac address="02:74:00:00:00:01"/>'
            '<model type="virtio"/><source dev="cs740hvx" mode="bridge"/><target dev="macvtap7"/>'
            '<driver name="vhost" queues="2"/></interface></devices></domain>',
        links=[dict(ifname='enoX',ifindex=2,mtu=1500),dict(ifname='cs740hvx',ifindex=7,mtu=1450,flags=['UP'],
            linkinfo=dict(info_kind='vxlan',info_data=dict(id=740,port=4789,local='10.75.0.1',link='enoX'))),
            dict(ifname='macvtap7',ifindex=8,link_index=7,mtu=1450,flags=['UP'],address='02:74:00:00:00:01',
                 linkinfo=dict(info_kind='macvtap',info_data=dict(mode='bridge')))],
        fdb=[dict(mac='00:00:00:00:00:00',dst='10.75.0.2')],vhost={'999':[1]})


class HostMacvtapTests(unittest.TestCase):
    def test_optional_modes_preserve_base_and_attach_to_tunnel_not_physical(self):
        source=json.loads((common.ROOT/'infrastructure/config.example.json').read_text());original=copy.deepcopy(source)
        for mode in common.HOST_MACVTAP_MODES:
            self.assertNotIn(mode,common.MODES)
            self.assertIn(mode,common.ALL_MODES)
            self.assertIn(mode,common.HOST_VXLAN_MODES)
            self.assertNotIn(mode,common.HOST_BPF_MODES)
            self.assertEqual(common.base_mode(mode),'host-vxlan-1450')
            config=setup.deployment_config(source,mode,Path('/tmp'))
            for h in config['hypervisors']:
                self.assertEqual(h['network'],dict(mode='direct',source='cs740hvx',mtu=1450))
            inventory=setup.hypervisor_inventory(source,mode,Path('/tmp/ssh'),'10.75.0.0/24')
            self.assertTrue(inventory['all']['vars']['experiment_host_macvtap'])
            self.assertEqual(inventory['all']['vars']['experiment_underlay_mtu'],1500)
        self.assertEqual(source,original)
        self.assertEqual(len(common.MODES),8)

    def test_setup_prepares_parent_then_reconciles_domains_then_finalizes_tunnel(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);config=root/'config.json'
            config.write_bytes((common.ROOT/'infrastructure/config.example.json').read_bytes())
            (root/'ssh_config').touch();(root/'guest_inventory.json').touch();output=io.StringIO()
            with patch.object(setup,'GENERATED',root),patch.object(sys,'argv',[
                    'setup.py','host-vxlan-macvtap-1450','--config',str(config),'--reset','--dry-run']),redirect_stdout(output):
                setup.main()
            lines=output.getvalue().splitlines()
            prepare=next(i for i,l in enumerate(lines) if 'host_vxlan_phase=prepare' in l)
            deploy=next(i for i,l in enumerate(lines) if 'deploy.sh' in l)
            finish=next(i for i,l in enumerate(lines) if 'host-vxlan.yml' in l and 'host_vxlan_phase' not in l)
            self.assertLess(prepare,deploy);self.assertLess(deploy,finish)
            self.assertIn('--network-mode host-vxlan-1450 --forwarding-profile baseline apply',output.getvalue())

    def test_live_audit_rejects_physical_parent_bridge_wrong_mac_mtu_and_missing_fdb(self):
        data=audit_data()
        self.assertEqual(host_macvtap.validate(data,'worker-1')['status'],'passed')
        env={'worker-1':dict(channels='Current hardware settings:\nCombined: 2',interface={'mtu':1450})}
        study.validate_audit('host-vxlan-macvtap-bpf-1450','optimized',{'worker-1':data},env)
        for mutation in ['xml-parent','xml-mtu','live-parent','bridge','mac','mtu','fdb','master','vni','vtep']:
            bad=copy.deepcopy(data)
            if mutation=='xml-parent':bad['xml']=bad['xml'].replace('dev="cs740hvx"','dev="enoX"')
            if mutation=='xml-mtu':bad['xml']=bad['xml'].replace('<model','<mtu size="1450"/><model')
            if mutation=='live-parent':bad['links'][2]['link_index']=2
            if mutation=='bridge':bad['links'].append(dict(ifname='cs740br',ifindex=9,mtu=1450))
            if mutation=='mac':bad['links'][2]['address']='02:00:00:00:00:00'
            if mutation=='mtu':bad['links'][2]['mtu']=1500
            if mutation=='fdb':bad['fdb']=[]
            if mutation=='master':bad['links'][1]['master']='otherbridge'
            if mutation=='vni':bad['links'][1]['linkinfo']['info_data']['id']=741
            if mutation=='vtep':bad['vtep']='10.75.0.99'
            with self.subTest(mutation=mutation),self.assertRaises(ValueError):host_macvtap.validate(bad,'worker-1')

    def test_baseline_and_optimized_profiles_remain_distinct(self):
        runner.validate_forwarding({'kube-proxy-replacement':'false'},'host-vxlan-macvtap-1450')
        runner.validate_runtime_routing({'routing':dict(**{'inter-host-routing-mode':'Native','intra-host-routing-mode':'Legacy'})},'host-vxlan-macvtap-1450')
        flags={'kube-proxy-replacement':'true','enable-bpf-masquerade':'true','enable-host-legacy-routing':'false'}
        runner.validate_forwarding(flags,'host-vxlan-macvtap-bpf-1450')
        with self.assertRaises(ValueError):runner.validate_forwarding(flags,'host-vxlan-macvtap-1450')
        with self.assertRaises(ValueError):runner.validate_forwarding({'kube-proxy-replacement':'false'},'host-vxlan-macvtap-bpf-1450')

    def test_guest_preflight_rejects_wrong_mtu_and_guest_encapsulation(self):
        good=[dict(ifname='experiment',mtu=1450,flags=['UP'])]
        host_macvtap.validate_guest({'links':json.dumps(good)},'worker-1')
        for bad in ([dict(ifname='experiment',mtu=1500,flags=['UP'])],
                    good+[dict(ifname='unexpected',linkinfo={'info_kind':'vxlan'})],
                    [dict(ifname='experiment',mtu=1450,flags=[])]):
            with self.assertRaises(ValueError):host_macvtap.validate_guest({'links':json.dumps(bad)},'worker-1')

    def test_final_architecture_selection_and_contrasts_preserve_block(self):
        self.assertEqual(len(study.plan(3,42)),48)
        plan=study.plan(3,42,['host-vxlan','host-vxlan-macvtap'])
        self.assertEqual(len(plan),12)
        for block in (1,2,3):self.assertEqual(len([s for s in plan if s['block']==block]),4)
        rows=[dict(architecture=a,profile='baseline',block=b,workload='rr',mean_us=v)
              for a,b,v in [('host-vxlan',1,1000),('host-vxlan-macvtap',1,900),('host-vxlan-macvtap',2,800)]]
        matched=[r for r in contrasts(rows) if 'host attachment' in r['comparison']]
        self.assertEqual(len(matched),1);self.assertAlmostEqual(matched[0]['change_percent'],-10)

    def test_cleanup_never_deletes_an_active_macvtap_parent(self):
        data=audit_data();links={l['ifname']:l for l in data['links']}
        with patch.object(device,'links',return_value=links),patch.object(device,'children',return_value=[links['macvtap7']]),patch.object(device,'command') as command:
            self.assertFalse(device.cleanup()['removed']);command.assert_not_called()
        with patch.object(device,'links',return_value=links),patch.object(device,'children',return_value=[]),patch.object(device,'command') as command:
            self.assertTrue(device.cleanup()['removed']);command.assert_called_once_with(['ip','link','delete','cs740hvx'])

    def test_bridge_transition_defers_until_macvtap_children_detach(self):
        data=audit_data();links={l['ifname']:l for l in data['links']}
        links['cs740br']=dict(ifname='cs740br',ifindex=9,mtu=1450)
        with patch.object(device,'links',return_value=links),patch.object(device,'children',return_value=[links['macvtap7']]),patch.object(device,'command',return_value='[]') as command:
            result=device.reconcile('enoX','10.75.0.1',['10.75.0.2'],1450,'bridge','prepare')
            self.assertTrue(result['deferred_bridge'])
            self.assertNotIn(unittest.mock.call(['ip','link','set','cs740hvx','master','cs740br']),command.call_args_list)
            with self.assertRaisesRegex(ValueError,'Macvtap children remain'):
                device.reconcile('enoX','10.75.0.1',['10.75.0.2'],1450,'bridge','finalize')

    def test_repeated_macvtap_setup_keeps_parent_device_and_rejects_endpoint_drift(self):
        data=audit_data();links={l['ifname']:l for l in data['links']}
        with patch.object(device,'links',return_value=links),patch.object(device,'children',return_value=[links['macvtap7']]),patch.object(device,'command',return_value='[]') as command:
            device.reconcile('enoX','10.75.0.1',['10.75.0.2'],1450,'macvtap','finalize')
            self.assertFalse(any('delete' in c.args[0] for c in command.call_args_list))
            self.assertFalse(any('master' in c.args[0] for c in command.call_args_list))
            with self.assertRaisesRegex(ValueError,'endpoint differs'):
                device.reconcile('enoX','10.75.0.99',['10.75.0.2'],1450,'macvtap','prepare')

    def test_bridge_to_macvtap_removes_master_without_deleting_tunnel(self):
        data=audit_data();links={l['ifname']:l for l in data['links']}
        links['cs740br']=dict(ifname='cs740br',ifindex=9,mtu=1450)
        links['cs740hvx']['master']='cs740br'
        with patch.object(device,'links',return_value=links),patch.object(device,'children',return_value=[links['cs740br']]),patch.object(device,'command',return_value='[]') as command:
            device.reconcile('enoX','10.75.0.1',['10.75.0.2'],1450,'macvtap','prepare')
            self.assertIn(unittest.mock.call(['ip','link','set','dev','cs740hvx','nomaster']),command.call_args_list)
            self.assertFalse(any('delete' in c.args[0] for c in command.call_args_list))

    def test_cleanup_refuses_unrecognized_reserved_name(self):
        data=audit_data();links={l['ifname']:l for l in data['links']}
        links['cs740hvx']['linkinfo']['info_data']['id']=741
        with patch.object(device,'links',return_value=links),patch.object(device,'command') as command:
            with self.assertRaisesRegex(ValueError,'unrecognized'):device.cleanup()
            command.assert_not_called()


if __name__=='__main__':unittest.main()
