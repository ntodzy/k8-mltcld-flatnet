"""Native reference must mirror every host intervention without crossing contexts."""
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from experiments.shared import common
from experiments.controls import setup,run
from experiments.datapaths.head_to_head_path import validate_guest_topology
from experiments.studies import attribution_study as study
from experiments.analysis import analyze_attribution as analysis


class NativeIsolationTests(unittest.TestCase):
    def test_every_intervention_has_native_and_vxlan_with_distinct_attempts(self):
        for design,total,setups in [('focused',900,48),('factorial',2430,90)]:
            schedule=study.plan(3,1,list(study.PROFILES),design)
            self.assertEqual(len(schedule),setups)
            self.assertEqual(sum(len(list(study.invocation_plan(s,5))) for s in schedule),total)
            self.assertEqual(len({s['name'] for s in schedule}),setups)
            contexts={}
            for step in schedule:
                key=tuple(step[k] for k in ('block','forwarding','queues','affinity','reversal'))
                contexts.setdefault(key,{})[step['datapath']]=step
            for pair in contexts.values():
                self.assertEqual(set(pair),set(study.DATAPATHS))
                self.assertEqual(list(study.invocation_plan(pair['native-bridge'],2)),list(study.invocation_plan(pair['host-vxlan-bridge'],2)))
                self.assertIsNot(pair['native-bridge']['attempts'],pair['host-vxlan-bridge']['attempts'])
            for path in study.DATAPATHS:
                for block in (1,2,3):
                    for profile in study.PROFILES:
                        cells={(s['queues'],s['affinity'],r['cpu_latency_us']) for s in schedule if s['datapath']==path and s['block']==block and s['forwarding']==profile and not s['reversal'] for r in study.invocation_plan(s,1)}
                        if design=='factorial':self.assertEqual(len(cells),8)

    def test_native_tunnel_free_profiles_match_host_bridge_mtus(self):
        source=json.loads((common.ROOT/'infrastructure/config.example.json').read_text())
        for profile,mode in study.DATAPATHS['native-bridge'].items():
            self.assertEqual(common.mtu_profile(mode),common.mtu_profile(study.PROFILES[profile]))
            self.assertEqual(common.mtu_profile(mode)['guest_mtu'],1450)
            self.assertEqual(common.forwarding_profile(mode),{'original':'baseline','legacy':'bpf-legacy','bpf':'bpf'}[profile])
            configured=setup.deployment_config(source,mode,Path('/tmp'))
            self.assertTrue(all(h['network']==dict(mode='bridge',source='cs740br',mtu=1450) for h in configured['hypervisors']))
            self.assertNotIn(mode,common.HOST_VXLAN_MODES)
            validate_guest_topology(mode,[dict(ifname='experiment')])
            with self.assertRaises(ValueError):validate_guest_topology(mode,[dict(ifname='experiment'),dict(ifname='cs740vx')])
            if profile!='original':
                run.validate_runtime_routing(dict(routing={'inter-host-routing-mode':'Native','intra-host-routing-mode':'BPF' if profile=='bpf' else 'Legacy'}),mode)
        self.assertNotEqual(common.mtu_profile('native-bridge-1450')['guest_mtu'],1450)

    def test_native_setup_passes_canonical_cluster_mode_and_prerequisites(self):
        source=json.loads((common.ROOT/'infrastructure/config.example.json').read_text())
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);config=root/'config.json';config.write_text(json.dumps(source))
            (root/'ssh_config').touch();(root/'guest_inventory.json').touch()
            for profile,mode in study.DATAPATHS['native-bridge'].items():
                output=io.StringIO()
                with patch.object(setup,'GENERATED',root),patch.object(sys,'argv',['setup.py',mode,'--config',str(config),'--reset','--dry-run']),redirect_stdout(output):setup.main()
                text=output.getvalue()
                self.assertIn('--network-mode direct-1450',text)
                self.assertIn('--forwarding-profile '+common.forwarding_profile(mode),text)
                self.assertIn('direct-bridge.yml',text)
                self.assertNotIn('playbooks/host-vxlan.yml',text)

    def test_matched_changes_and_gaps_do_not_pool_native_with_vxlan(self):
        rows=[]
        for path,base,treated in [('native-bridge',100,80),('host-vxlan-bridge',1000,500)]:
            for q,value in [(1,base),(2,treated)]:
                rows.append(dict(datapath=path,block=1,forwarding='original',queues=q,affinity='original',
                                 cpu_latency_us=-1,reversal=False,workload='rr',mean_us=value))
        blocks=analysis.block_means(rows);changes=analysis.contrasts(blocks)
        self.assertEqual(len(blocks),4)
        self.assertEqual(len(changes),2)
        self.assertEqual(len(analysis.summarize_contrasts(changes)),2)
        gaps,interaction=analysis.datapath_comparisons(blocks,changes)
        self.assertEqual(len(gaps),2)
        self.assertEqual(interaction[0]['native_change'],-20)
        self.assertEqual(interaction[0]['vxlan_change'],-500)
        self.assertEqual(interaction[0]['extra_vxlan_change'],-480)
        changes[1]['block']=2
        self.assertEqual(analysis.datapath_comparisons(blocks,changes)[1],[])

    def test_idle_pair_and_trace_checks_keep_datapaths_separate(self):
        rows=[dict(datapath=p,block=1,forwarding='bpf',queues=2,affinity='pinned',sample=1,workload='rr',
                   reversal=False,cpu_latency_us=i,mean_us=v) for p,i,v in [('native-bridge',-1,100),('host-vxlan-bridge',10,400)]]
        self.assertEqual(analysis.idle_pairs(rows),[])
        study.validate_trace_path([],dict(datapath='native-bridge'),{})
        with self.assertRaises(ValueError):study.validate_trace_path([dict(family='function',stage='vxlan_rcv',count=1)],dict(datapath='native-bridge'),{})
