"""Evidence publication preserves scope, missing values and counter identity."""
import json
from pathlib import Path
import tempfile
import unittest
from experiments.analysis.optimization_evidence import write


class OptimizationEvidenceTests(unittest.TestCase):
    def test_diagnostics_are_published_without_counter_duplication_or_false_scheduler_zeros(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);output=root/'analysis';output.mkdir();case=root/'case';case.mkdir()
            (case/'environment.json').write_text('{}')
            trial=case/'sample-01-rr-default';holder=trial/'cpu-latency/h1';holder.mkdir(parents=True)
            (holder/'request.jsonl').write_text('\n'.join(json.dumps(r) for r in [
                dict(kind='ready',before_us=2000000000,requested_us=-1,effective_us=2000000000,idle={'state0':{'usage':2}}),
                dict(kind='restored',effective_us=2000000000,expected_us=2000000000,idle={'state0':{'usage':3}})]))
            summary={'hypervisor-h1':dict(observed_active_seconds=10,busy_core_seconds=12,
                per_core={'cpu':{'busy_percent':95},'cpu0':{'busy_percent':20},'cpu1':{'busy_percent':80}},
                warnings=['Kernel scheduler statistics are disabled; scheduler wait counters may be unavailable'],
                threads=[dict(pid=5,tid=6,starttime=7,comm='vhost-5',domain='worker-1',cpu_percent_one_core=60,
                              scheduler_wait_ms=0,observed_cpus=[1],sampled_cpu_changes=0)],
                pod_tcp={'uid1':dict(observed_seconds=9,host_network=False,snmp_delta={'TcpOutSegs':100,'TcpRetransSegs':0})},
                nic_counter_delta={'enoX':{'tx_queue_0_packets':100}},softnet_delta={'dropped':0}),
                'worker-1':dict(warnings=['Too few active samples'])}
            item=dict(datapath='native-bridge',block=1,condition='native-q1',forwarding='original',queues=1,
                      affinity='original',reversal=False,sample=1,workload='rr',cpu_latency_us=-1,
                      case_directory=str(case),trial_directory=str(trial),source=str(trial/'measurement/phases/phase/summary.json'),summary=summary)
            text=write(root,output,[item])
            machines=json.loads((output/'evidence-machines.json').read_text())
            self.assertEqual(machines[0]['hottest_logical_cpu'],'cpu1')
            self.assertEqual(machines[0]['busy_core_equivalents'],1.2)
            self.assertIsNone(machines[1]['busy_core_equivalents'])
            threads=json.loads((output/'evidence-threads.json').read_text())
            self.assertIsNone(threads[0]['scheduler_wait_ms'])
            self.assertEqual(threads[0]['sampled_cpu_changes'],0)
            counters=json.loads((output/'evidence-counters.json').read_text())
            self.assertEqual(len([r for r in counters if r['metric']=='tx_queue_0_packets']),1)
            self.assertEqual(next(r for r in counters if r['metric']=='TcpRetransSegs')['value'],0)
            policies=json.loads((output/'evidence-idle-policy.json').read_text())
            self.assertEqual(policies[0]['effective_us'],2000000000)
            self.assertEqual(policies[0]['idle_states_after'],1)
            proof=json.loads((output/'evidence-configuration.json').read_text())
            self.assertTrue(next(r for r in proof if r['artifact']=='environment.json')['available'])
            self.assertFalse(next(r for r in proof if r['artifact']=='affinity.json')['available'])
            self.assertIn('not zero',text)
            self.assertTrue(all(r['datapath']=='native-bridge' for r in counters))

    def test_empty_evidence_does_not_invent_observations(self):
        with tempfile.TemporaryDirectory() as tmp:
            output=Path(tmp)
            text=write(output,output,[])
            self.assertEqual(json.loads((output/'evidence-machines.json').read_text()),[])
            self.assertIn('no evidence values are inferred',text)
            self.assertIn('Guest forwarding',text)
