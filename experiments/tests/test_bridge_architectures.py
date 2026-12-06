"""Matched bridge controls retain tunnel placement, transport MTU and guest profiles."""
from contextlib import redirect_stdout
import copy
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from experiments.shared import common
from experiments.controls import setup
from experiments.datapaths.head_to_head_path import validate_guest_topology
from experiments.studies import head_to_head as study
from experiments.studies import attribution_study
from experiments.analysis.analyze_head_to_head import contrasts


class BridgeArchitectureTests(unittest.TestCase):
    def test_bridge_modes_match_direct_peer_mtu_and_profile(self):
        source=json.loads((common.ROOT/'infrastructure/config.example.json').read_text());original=copy.deepcopy(source)
        for architecture,base in [('native-bridge','direct-1450'),('guest-vxlan-bridge','vm-vxlan-1450')]:
            for profile,mode in study.AVAILABLE_ARCHITECTURES[architecture].items():
                with self.subTest(mode=mode):
                    self.assertEqual(common.base_mode(mode),base)
                    self.assertEqual(common.mtu_profile(mode),common.mtu_profile(base))
                    self.assertEqual(common.mtu_profile(mode)['guest_mtu'],1500)
                    self.assertEqual(common.forwarding_profile(mode),'bpf' if profile=='optimized' else 'baseline')
                    self.assertEqual(mode in common.GUEST_ROUTING_MODES,profile=='optimized')
                    self.assertNotIn(mode,common.HOST_VXLAN_MODES)
                    self.assertNotIn(mode,common.MODES)
                    configured=setup.deployment_config(source,mode,Path('/tmp'))
                    self.assertTrue(all(h['network']==dict(mode='bridge',source='cs740br',mtu=1500) for h in configured['hypervisors']))
                    inventory=setup.hypervisor_inventory(source,mode,Path('/tmp/ssh'),'10.75.0.0/24')
                    self.assertTrue(inventory['all']['vars']['experiment_direct_bridge'])
                    self.assertEqual(inventory['all']['vars']['experiment_mode'],base)
                    links=[dict(ifname='experiment')]+([dict(ifname='cs740vx')] if base.startswith('vm-') else [])
                    validate_guest_topology(mode,links)
                    with self.assertRaises(ValueError):validate_guest_topology(mode,links+[dict(ifname='cilium_vxlan')])
        self.assertEqual(source,original)

    def test_setup_prepares_physical_bridge_without_host_tunnel(self):
        source=json.loads((common.ROOT/'infrastructure/config.example.json').read_text())
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);config=root/'config.json';config.write_text(json.dumps(source))
            (root/'ssh_config').touch();(root/'guest_inventory.json').touch()
            for architecture in ('native-bridge','guest-vxlan-bridge'):
                for profile,mode in study.AVAILABLE_ARCHITECTURES[architecture].items():
                    output=io.StringIO()
                    with patch.object(setup,'GENERATED',root),patch.object(sys,'argv',['setup.py',mode,'--config',str(config),'--reset','--dry-run']),redirect_stdout(output):setup.main()
                    text=output.getvalue()
                    self.assertIn('direct-bridge.yml',text)
                    self.assertNotIn('playbooks/host-vxlan.yml',text)
                    self.assertIn('--network-mode '+common.base_mode(mode),text)
                    self.assertIn('--forwarding-profile '+('bpf' if profile=='optimized' else 'baseline'),text)
                    self.assertFalse((root/'experiment_config.json').exists())

    def test_matched_bridge_contrasts_keep_scope(self):
        rows=[dict(architecture=a,profile='baseline',block=1,scope=scope,workload='rr',mean_us=value)
              for scope in ('cross-host','same-host') for a,value in [('guest-vxlan-bridge',500),('host-vxlan',300),('native-bridge',100),('guest-vxlan',600),('native-macvtap',120)]]
        found=contrasts(rows)
        selected=[r for r in found if r['comparison']=='baseline custom Linux placement: host vs guest bridge']
        self.assertEqual(len(selected),2)
        self.assertTrue(all(r['difference']==-200 for r in selected))
        self.assertEqual({r['scope'] for r in selected},{'same-host','cross-host'})
        self.assertTrue(any(r['comparison']=='baseline native attachment: bridge vs macvtap' for r in found))

    def test_audit_covers_all_selected_workers_including_colocated_client(self):
        source=json.loads((common.ROOT/'infrastructure/config.example.json').read_text())
        inventory={vm['name']:dict(hypervisor=host['name']) for host in source['hypervisors'] for vm in host['vms']}
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/'infrastructure').mkdir();(root/'infrastructure/config.json').write_text(json.dumps(source))
            with patch.object(study,'ROOT',root),patch.object(study,'guests',return_value=inventory),patch.object(study,'remote',return_value=json.dumps(dict(links=[]))) as remote:
                result=study.host_audit(('worker-1','worker-2','worker-3'))
            self.assertEqual(set(result),{'worker-1','worker-2','worker-3'})
            self.assertEqual(remote.call_count,3)

    def test_factorial_is_all_eight_cells_for_each_forwarding_profile(self):
        plan=attribution_study.plan(3,1,list(attribution_study.PROFILES),'factorial')
        for block in (1,2,3):
            for profile in attribution_study.PROFILES:
                cells={(s['queues'],s['affinity'],r['cpu_latency_us']) for s in plan if s['block']==block and s['forwarding']==profile and not s['reversal'] for r in attribution_study.invocation_plan(s,1)}
                self.assertEqual(cells,{(q,a,i) for q in (1,2) for a in ('original','pinned') for i in (-1,10)})
