from pathlib import Path
import sys,tempfile,json,unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from experiments.analysis.trace_table import build, write
from experiments.studies import head_to_head as h2h
from experiments.datapaths.head_to_head_path import validate_guest_topology
from experiments.catalogue import command


class TraceTableTests(unittest.TestCase):
    def test_nested_callback_times_are_not_summed_as_rr(self):
        case=dict(label='instrumented host',rr_mean_us=1000,stages=[
            dict(target='host1',family='function',stage='handle_tx',count=2,total_us=200),
            dict(target='host1',family='function',stage='vxlan_xmit',count=2,total_us=120),
            dict(target='host1',family='function',stage='vxlan_build_skb.isra.0',count=2,total_us=6)])
        rows,counts=build([case]);row=rows[0]
        self.assertEqual(row['handle_tx µs'],100)
        self.assertEqual(row['vxlan_xmit µs'],60)
        self.assertEqual(row['vxlan_build_skb µs'],3)
        self.assertEqual(row['Measured RR aggregate µs'],1000)
        self.assertIsNone(row['br_forward µs'])
        with tempfile.TemporaryDirectory() as tmp:
            text=write([case],Path(tmp))
            self.assertIn('not the sum',text)
            self.assertTrue((Path(tmp)/'table-E.csv').exists())
            self.assertEqual(json.loads((Path(tmp)/'table-E.json').read_text())['counts'],counts)

    def test_custom_guest_full_package_is_distinct_from_cilium(self):
        self.assertEqual(h2h.AVAILABLE_ARCHITECTURES['guest-vxlan'],dict(baseline='vm-vxlan-1450',optimized='vm-vxlan-bpf-1450'))
        plan=h2h.plan(3,1,['guest-vxlan'])
        self.assertEqual(len(plan),6)
        self.assertIn('guest-vxlan',command('placement','run',[]))
        selected=command('placement','run',[])[4:]
        self.assertEqual(len(h2h.plan(3,1,selected)),48)
        validate_guest_topology('vm-vxlan-1450',[dict(ifname='experiment'),dict(ifname='cs740vx')])
        validate_guest_topology('vm-vxlan-bpf-1450',[dict(ifname='experiment'),dict(ifname='cs740vx')])
        with self.assertRaises(ValueError):validate_guest_topology('host-vxlan-1450',[dict(ifname='cs740vx')])
        with self.assertRaises(ValueError):validate_guest_topology('vm-vxlan-1450',[dict(ifname='cilium_vxlan')])

    def test_table_b_includes_custom_guest_and_cpu_without_missing_values_as_zero(self):
        from experiments.analysis.analyze_head_to_head import architecture_table
        stats=[dict(architecture='guest-vxlan',profile='optimized',workload='rr',rebuilds=3,
                    mean_us=500,mean_us_between_boot_sd=10,p99_us=900,p99_us_between_boot_sd=20,
                    host_busy_cores=3,guest_busy_cores=1)]
        headers,rows=architecture_table(stats,['guest-vxlan'])
        self.assertEqual(len(rows),2)
        optimized=rows[1]
        self.assertEqual(optimized[3],'500.000 ± 10.000')
        self.assertEqual(optimized[5],'—')
        self.assertEqual(optimized[-2],'3.000 / 1.000')


if __name__=='__main__':unittest.main()
