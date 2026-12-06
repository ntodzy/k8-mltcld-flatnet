import unittest
from experiments.shared.partition import select_blocks
from experiments.studies.head_to_head import plan as placement_plan
from experiments.studies.attribution_study import plan as isolation_plan,PROFILES
from experiments.analysis.analyze_distributed import unique,paired_summary

class DistributedTests(unittest.TestCase):
    def test_disjoint_shards_cover_both_full_designs(self):
        for plan in (placement_plan(3,1),isolation_plan(3,1,list(PROFILES),'focused')):
            selected=[select_blocks(plan,[b]) for b in (1,2,3)]
            identities=[x['name'] for shard in selected for x in shard]
            self.assertEqual(len(identities),len(set(identities)))
            self.assertEqual(set(identities),{x['name'] for x in plan})
    def test_exclude_completed_and_invalid_partition(self):
        plan=placement_plan(3,1);name=plan[0]['name']
        self.assertNotIn(name,[x['name'] for x in select_blocks(plan,[1],exclude=[name])])
        for blocks in ([],[1,1],[4]):
            with self.assertRaises(ValueError):select_blocks(plan,blocks)
    def test_duplicate_samples_are_rejected(self):
        row=dict(architecture='host-vxlan',profile='baseline',block=1,workload='rr',repetition=1,scope='cross-host')
        with self.assertRaises(ValueError):unique([row,dict(row,testbed='another')],'placement')
    def test_contrast_summary_weights_blocks_equally(self):
        rows=[dict(family='placement',comparison='example',workload='rr',metric='mean_us',testbed='a',block=1,difference=10,change_percent=10),dict(family='placement',comparison='example',workload='rr',metric='mean_us',testbed='b',block=2,difference=30,change_percent=30)]
        result=paired_summary(rows)[0]
        self.assertEqual(result['difference'],20);self.assertEqual(result['blocks'],2)
        with self.assertRaises(ValueError):paired_summary(rows+[rows[0]])

class TransportMtuTests(unittest.TestCase):
    def test_native_guest_mtu_and_tunnel_transport_are_distinct(self):
        from experiments.datapaths.head_to_head_path import transport_probe_payload
        self.assertEqual(transport_probe_payload('bridge-1450'),1422)
        self.assertEqual(transport_probe_payload('bridge-routing-bpf-1450'),1422)
        for mode in ('native-bridge-1450','vxlan','vm-vxlan-1450','host-vxlan-1450'):
            self.assertEqual(transport_probe_payload(mode),1472)
