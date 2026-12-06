import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch,Mock
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from experiments.studies import host_baseline as baseline
from experiments.analysis import analyze_host_baseline as analysis
from experiments.shared import cpu_latency as cpu_latency


class HostBaselineTests(unittest.TestCase):
    def test_both_directions_and_paired_idle_order(self):
        plan=baseline.plan(3,5,['a','b'])
        self.assertEqual(len(plan),60)
        for block in (1,2,3):
            for client in ('a','b'):
                for pair in range(1,6):
                    items=[r for r in plan if r['block']==block and r['client']==client and r['pair']==pair]
                    self.assertEqual([r['cpu_latency_us'] for r in items],[-1,10] if pair%2 else [10,-1])
        self.assertNotEqual(plan[0]['client'],plan[20]['client'])

    def test_latency_csv_is_not_ping_or_one_way_latency(self):
        r=baseline.parse_output('header\n10,25,100,20,40,80,40000,40000,Trans/s\n')
        self.assertEqual(r['mean_us'],25)
        self.assertEqual(r['rr_ops_s'],40000)
        self.assertEqual(r['p99_us'],80)
        for raw in ('header','10,25,100,20,40,80,0,0,Trans/s','10,nan,100,20,40,80,100,100,Trans/s'):
            with self.assertRaises(ValueError):baseline.parse_output(raw)

    def test_explicit_physical_qos_targets_do_not_require_guest_inventory(self):
        holder=Mock();holder.records=[dict(kind='ready',before_us=2000000000)]
        with tempfile.TemporaryDirectory() as tmp, patch.object(cpu_latency,'CPULatencyRequest',return_value=holder) as cls, \
             patch('experiments.studies.latency_study.targets',side_effect=AssertionError('must not discover VMs')):
            result=cpu_latency.requests(10,Path(tmp),machines={'host':('jump',True,'eno1d1')})
        self.assertEqual(result,[holder]);self.assertEqual(cls.call_args.args[0],'jump')

    def test_qos_closes_when_netperf_fails(self):
        state=dict(hosts={'a':dict(target='a',ip='10.0.0.1',interface='eth1'),
                          'b':dict(target='b',ip='10.0.0.2',interface='eth1')},port=12874,duration=30)
        item=dict(client='a',server='b',cpu_latency_us=-1,block=1)
        with tempfile.TemporaryDirectory() as tmp,patch.object(baseline,'audit_hosts',return_value={}), \
             patch.object(baseline,'requests',return_value=['holder']),patch.object(baseline,'close_requests') as close, \
             patch.object(baseline,'validate_policy'),patch.object(baseline,'remote',side_effect=RuntimeError('remote')):
            with self.assertRaises(RuntimeError):baseline.trial(Path(tmp),item,state)
            close.assert_called_once_with(['holder'])

    def test_equal_weight_measurement_blocks_are_not_pooled_invocations(self):
        def row(block,value):
            return dict(block=block,client='a',server='b',cpu_latency_us=-1,
                        **{m:value for m in analysis.METRICS})
        _,summary=analysis.summarize([row(1,10),row(1,10),row(2,30)])
        self.assertEqual(summary[0]['mean_us'],20)
        self.assertEqual(summary[0]['measurement_blocks'],2)

    def test_idle_pairs_keep_direction_and_pair_identity(self):
        def row(client,policy,value,pair=1):
            return dict(block=1,client=client,server='b' if client=='a' else 'a',pair=pair,
                        cpu_latency_us=policy,mean_us=value,p99_us=value,rr_ops_s=100)
        changes=analysis.pairs([row('a',-1,100),row('a',10,50),row('b',-1,110),row('b',10,40,2)])
        self.assertEqual(len(changes),3)
        self.assertEqual(next(r for r in changes if r['metric']=='mean_us')['difference'],-50)

    def test_physical_trace_has_no_undefined_function_maps(self):
        from experiments.tracing.latency_trace import build_program
        text=build_program(dict(tunnel='eno1d1',devices=['eno1d1'],duration=15),[],{},123)
        self.assertIn('sched_wakeup',text)
        self.assertIn('net_dev_start_xmit',text)
        self.assertNotIn('clear(@depth)',text)
        self.assertNotIn('kprobe:',text)

    def test_loader_excludes_smoke(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);(p/'collection.json').write_text(json.dumps(dict(study_type='physical-host-baseline',smoke=True,status='passed')))
            with self.assertRaises(ValueError):analysis.load(p)

    def test_cleanup_evidence_requires_two_restored_idle_holders(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)
            with self.assertRaises(ValueError):analysis.validate_idle(p,10)
            for host in ('a','b'):
                folder=p/'cpu-latency'/host;folder.mkdir(parents=True)
                data=[dict(kind='ready',before_us=2000000000,effective_us=10),
                      dict(kind='restored',effective_us=2000000000,expected_us=2000000000)]
                (folder/'request.jsonl').write_text('\n'.join(json.dumps(r) for r in data))
            analysis.validate_idle(p,10)


class HostBaselineReportTests(unittest.TestCase):
    def test_accepted_physical_path_and_idle_evidence_survive_report_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);steps=baseline.plan(1,1,['a','b'])[:2]
            state=dict(study_type='physical-host-baseline',smoke=False,status='passed',plan=steps,
                       hosts={name:dict(interface='eth1') for name in ('a','b')},
                       host_reference={name:dict(kernel='k',boot_id=name) for name in ('a','b')},
                       policy_reference={name:{} for name in ('a','b')})
            for i,step in enumerate(steps):
                step.update(status='passed',attempts=[dict(status='passed',directory=str(i))])
                work=root/str(i);work.mkdir()
                meta={k:v for k,v in step.items() if k not in ('status','attempts')}
                meta.update(status='passed',quality='primary',instrumented=False,benchmark='netperf TCP_RR',request_bytes=1,response_bytes=1)
                (work/'metadata.json').write_text(json.dumps(meta))
                (work/'metrics.json').write_text(json.dumps({m:100 if step['cpu_latency_us']==-1 else 50 for m in analysis.METRICS}))
                audits={name:dict(kernel='k',boot_id=name,policy={},link=dict(ifname='eth1',mtu=1500),route=[dict(dev='eth1')]) for name in ('a','b')}
                for edge in ('before','after'):(work/('hosts-'+edge+'.json')).write_text(json.dumps(audits))
                for host in ('a','b'):
                    folder=work/'cpu-latency'/host;folder.mkdir(parents=True)
                    records=[dict(kind='ready',before_us=2000000000,effective_us=10 if step['cpu_latency_us']==10 else 2000000000),
                             dict(kind='restored',effective_us=2000000000,expected_us=2000000000)]
                    (folder/'request.jsonl').write_text('\n'.join(json.dumps(r) for r in records))
            (root/'collection.json').write_text(json.dumps(state))
            _,rows=analysis.load(root);self.assertEqual(len(rows),2)
            analysis.report(root,root/'analysis')
            self.assertTrue((root/'analysis/idle-pairs.csv').exists())
            path=root/'0/hosts-after.json';bad=json.loads(path.read_text());bad['a']['route']=[dict(dev='cs740hvx')];path.write_text(json.dumps(bad))
            with self.assertRaises(ValueError):analysis.load(root)


if __name__=='__main__':unittest.main()
