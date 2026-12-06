"""Final-run scope, receive coverage and output-boundary regression checks."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from experiments.shared import layout
from experiments.controls.run import select_pair
from experiments.studies import head_to_head as study
from experiments.analysis import analyze_head_to_head as analysis
from experiments.analysis import trace_table
from experiments.tracing import latency_trace


class FinalWorkflowTests(unittest.TestCase):
    def test_scope_pairing_and_scope_order(self):
        hosts={n:dict(hypervisor=h,cs740_role='worker') for n,h in [('worker-1','node1'),('worker-2','node2'),('worker-3','node2')]}
        select_pair(hosts,'vxlan','worker-3','worker-2','same-host')
        for client,server,scope in [('worker-1','worker-2','same-host'),('worker-3','worker-2','cross-host'),('worker-2','worker-2','same-host')]:
            with self.assertRaises(ValueError):select_pair(hosts,'vxlan',client,server,scope)
        scopes=['cross-host','same-host']
        self.assertEqual(study.scope_order(scopes,1,1),scopes)
        self.assertEqual(study.scope_order(scopes,2,1),scopes[::-1])
        self.assertEqual(len(study.plan(3,42))*5*3*len(scopes),1440)
        with self.assertRaises(ValueError):study.scope_order(['same-host']*2,1,1)

    def test_analysis_never_pools_scopes_or_cross_matches_contrasts(self):
        rows=[]
        for scope,baseline,opt in [('cross-host',1000,500),('same-host',100,80)]:
            for profile,value in [('baseline',baseline),('optimized',opt)]:
                for repetition in (1,2):
                    rows.append(dict(scope=scope,architecture='host-vxlan',profile=profile,block=1,
                                     repetition=repetition,workload='rr',mean_us=value,p99_us=value*2))
        blocks=analysis.block_means(rows);stats=analysis.summarize(blocks)
        self.assertEqual(len(stats),4)
        differences=[r for r in analysis.contrasts(blocks) if r['metric']=='mean_us']
        self.assertEqual({r['scope']:r['difference'] for r in differences},{'cross-host':-500,'same-host':-20})
        state=dict(smoke=False,status='passed',architectures=['host-vxlan'],plan=[])
        with tempfile.TemporaryDirectory() as tmp,patch.object(analysis,'load',return_value=(state,rows)):
            out=Path(tmp)/'analysis';analysis.report(Path(tmp),out,plots=False)
            self.assertIn('Cross-host',(out/'table-B.md').read_text())
            self.assertIn('one physical host',(out/'table-B2.md').read_text())
            self.assertEqual(len(json.loads((out/'summary.json').read_text())),4)

    def test_receive_probes_keep_backend_scope_and_socket_waits_explicit(self):
        names=['handle_rx','handle_tx','tun_recvmsg','tap_recvmsg','tcp_recvmsg','tcp_sendmsg','tcp_v4_rcv','tcp_rcv_established','vxlan_rcv']
        selected=latency_trace.select_functions('\n'.join(names))
        self.assertEqual(set(selected),set(names))
        program=latency_trace.build_program(dict(tunnel='cs740hvx',devices=['cs740hvx'],duration=15),selected,{17:2},29)
        self.assertIn('kprobe:handle_rx',program)
        self.assertIn('kprobe:tcp_recvmsg',program)
        self.assertIn('if (@role[tid]==2)',program)
        self.assertIn('$skb=(struct sk_buff *)arg0;',program)
        self.assertIn('$skb=(struct sk_buff *)arg1;',program)
        case=dict(label='RX diagnostic',rr_mean_us=1000,stages=[dict(target='host',family='function',stage='handle_rx',count=5,total_us=250)])
        rows,_=trace_table.build([case])
        self.assertEqual(rows[0]['handle_rx µs'],50)
        self.assertIsNone(rows[0]['vxlan_rcv µs'])
        self.assertEqual(rows[0]['Measured RR aggregate µs'],1000)

    def test_final_collection_cannot_write_archive_or_mix_smoke(self):
        with tempfile.TemporaryDirectory() as tmp,patch.object(layout,'FINAL',Path(tmp)/'final'):
            accepted=layout.run_root(False)/'collection'
            self.assertEqual(layout.validate_final_output(accepted),accepted.resolve())
            for path in [Path(tmp)/'previous/old',layout.run_root(True)/'smoke',layout.run_root(False)/'../outside']:
                with self.assertRaises(ValueError):layout.validate_final_output(path)

    def test_final_component_export_equal_weights_setups_and_keeps_returns(self):
        from experiments.analysis.final_tables import conditions,effects
        rows=[dict(datapath='host-vxlan-bridge',block=b,forwarding='bpf',queues=2,affinity='pinned',cpu_latency_us=10,
                   reversal=reverse,workload='rr',mean_us=value,p99_us=value*2)
              for b,reverse,value in [(1,False,100),(2,False,300),(1,True,900)]]
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp);conditions(out,rows);effects(out,[])
            saved=json.loads((out/'table-C.json').read_text())
            self.assertEqual(len(saved['rows']),2)
            self.assertEqual(saved['rows'][0][7],'200.000 ± 141.421')
            self.assertIn('900.000',(out/'table-C.md').read_text())
            self.assertTrue((out/'table-D.csv').exists())

    def test_waiting_panel_preserves_intervals_without_changing_rr(self):
        case=dict(label='instrumented',rr_mean_us=500,stages=[dict(target='host',family='wakeup',stage='vhost',count=4,mean_us=20,total_us=80,max_us=30,p99_bin_upper_us=32)])
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp);trace_table.write([case],out)
            rows=json.loads((out/'table-E-waiting.json').read_text())
            self.assertEqual(rows[0]['Mean µs'],20)
            self.assertEqual(rows[0]['Measured RR aggregate µs'],500)
            self.assertIn('E3 Scheduling',(out/'table-E.md').read_text())
