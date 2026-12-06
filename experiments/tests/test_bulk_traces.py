"""Bulk tracing is mandatory, workload-specific and excluded from primary means."""
import json
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch
from experiments.studies import attribution_study as study,latency_study
from experiments.tracing import latency_trace,forwarding_trace
from experiments.analysis import analyze_latency
from experiments.analysis.trace_table import write_bulk


class BulkTraceTests(unittest.TestCase):
    def test_every_nonreturn_condition_traces_all_workloads_and_brackets_them(self):
        step=dict(reversal=False,policies=[-1,10])
        self.assertEqual(len(list(study.diagnostic_plan(step))),6)
        self.assertEqual({i['workload'] for i in study.diagnostic_plan(step)},set(study.WORKLOADS))
        self.assertEqual(list(study.diagnostic_plan(dict(reversal=True))),[])
        calls=[]
        def measure(path,step,state,item,trace=False):
            (path/'measurement').mkdir(parents=True)
            (path/'measurement/metadata.json').write_text(json.dumps(dict(quality='diagnostic-trace' if trace else 'primary')))
            calls.append((path,item.copy(),trace))
        with tempfile.TemporaryDirectory() as tmp,patch.object(study,'measure_trial',side_effect=measure):
            root=Path(tmp);study.run_diagnostic_groups(root,step,{})
            self.assertEqual(len(calls),18)
            self.assertEqual(sum(c[2] for c in calls),6)
            for path,item,trace in calls:
                quality=json.loads((path/'measurement/metadata.json').read_text())['quality']
                self.assertEqual(quality,'diagnostic-trace' if trace else 'diagnostic-reference')
                self.assertIn('diagnostic-'+item['workload'],str(path))

    def test_bulk_profile_does_not_attach_full_function_duration_probes(self):
        program=latency_trace.build_program(dict(tunnel='cs740hvx',devices=['enoX'],duration=5,
            profile='queue-scheduler',path_count_available=True),[],{1:2},100)
        self.assertIn('net_dev_queue',program)
        self.assertIn('net_dev_start_xmit',program)
        self.assertIn('sched_wakeup',program)
        self.assertIn('@path_xmit_count=count()',program)
        self.assertNotIn('kretprobe:',program)
        self.assertNotIn('@function_ns',program)

    def test_multistream_trace_arms_from_its_own_active_samples(self):
        sessions=[]
        class Session:
            def __init__(self,target,spec,path):
                self.spec=spec;self.ready=threading.Event();self.ready.set();self.records=[dict(kind='ready')];self.error=None;self.started=False;sessions.append(self)
            def start(self):self.started=True
            def stop(self):self.records.append(dict(kind='result',exit_code=0))
        class Process:
            returncode=0
            def __init__(self,*a,**k):self.calls=0
            def poll(self):self.calls+=1;return None if self.calls==1 else 0
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);sample=root/'measurement/phases/sample-01-pod-multi/worker-1/samples.jsonl';sample.parent.mkdir(parents=True)
            sample.write_text(json.dumps(dict(kind='sample',netperf=[1]))+'\n')
            with patch.object(latency_study,'TraceSession',Session),patch.object(latency_study.subprocess,'Popen',Process),patch.object(latency_study.time,'sleep'):
                latency_study.measured(['benchmark'],root,'host-vxlan-1450',True,
                    trace_targets={'hypervisor-h1':('alias','worker-1','enoX')},workload='multi',trace_profile='queue-scheduler',trace_duration=5)
            self.assertTrue(sessions[0].started)
            self.assertEqual(sessions[0].spec['profile'],'queue-scheduler')
            self.assertEqual(sessions[0].spec['duration'],5)

    def test_count_only_proof_and_bulk_table_are_not_rr_latency(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);trace=root/'traces/h1/trace.jsonl';trace.parent.mkdir(parents=True)
            trace.write_text('\n'.join(json.dumps(r) for r in [dict(kind='ready',functions=[],kernel='6.8',specification={'devices':['enoX']}),
                dict(kind='result',exit_code=0,records=[dict(type='map',data={'@path_xmit_count':100})])]))
            rows=analyze_latency.trace_rows(root,dict(mode='host-vxlan-1450'))
            self.assertEqual(rows[0]['family'],'path_count');self.assertIsNone(rows[0]['mean_us'])
            forwarding_trace.validate_tunnel_execution(rows,'host-vxlan-1450',{'h1':('alias','worker-1','enoX')})
            rows[0].update(datapath='host-vxlan-bridge',condition='q2',block=1,policy='diagnostic-multi-default',workload='multi')
            perturb=[dict(datapath='host-vxlan-bridge',condition='q2',block=1,policy='diagnostic-multi-default',workload='multi',reference_before=5,instrumented=4,reference_after=5.2,change_percent=-21.57)]
            text=write_bulk(rows,perturb,root)
            self.assertIn('Instrumented Gb/s',text);self.assertNotIn('Measured RR aggregate',text)
            self.assertIsNone(json.loads((root/'table-E-throughput.json').read_text())['rows'][0][8])

    def test_primary_counts_unchanged_and_diagnostic_cost_is_explicit(self):
        for design,ordinary,groups in [('focused',900,162),('factorial',2430,432)]:
            plan=study.plan(3,1,list(study.PROFILES),design)
            self.assertEqual(sum(len(list(study.invocation_plan(s,5))) for s in plan),ordinary)
            self.assertEqual(sum(len(list(study.diagnostic_plan(s))) for s in plan),groups)

    def test_bulk_analysis_uses_goodput_references_and_preserves_workload(self):
        from experiments.analysis import analyze_attribution as analysis
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);work=root/'accepted';(work/'path-validation').mkdir(parents=True)
            mode='host-vxlan-1450'
            (work/'path-validation/validation.json').write_text(json.dumps(dict(status='passed',mode=mode)))
            step=dict(status='passed',mode=mode,name='q1',block=1,datapath='host-vxlan-bridge',attempts=[dict(status='passed',directory='accepted')])
            (root/'collection.json').write_text(json.dumps(dict(study_type='network-attribution',smoke=False,status='passed',samples=1,plan=[step])))
            entries={};group=work/'diagnostic-multi-default'
            for label,value in [('reference-before',5000),('trace',4000),('reference-after',5200)]:
                measurement=group/label/'measurement';measurement.mkdir(parents=True)
                meta=dict(diagnostic_workload='multi',quality='diagnostic-trace' if label=='trace' else 'diagnostic-reference')
                (measurement/'metadata.json').write_text(json.dumps(meta))
                entries[str(measurement)]=({'metadata':meta},[dict(domain='performance',metric='throughput',value=value)],[])
            (group/'trace/kernel-observations.json').write_text(json.dumps([dict(family='queue',stage='enoX',count=10,mean_us=5,target='hypervisor-h1')]))
            with patch.object(analysis,'invocation_plan',return_value=[]),patch.object(analysis.aggregate,'load_attempt',side_effect=lambda path:entries[str(path)]):
                _,_,traces,_,perturbation=analysis.load(root)
                self.assertEqual(traces[0]['workload'],'multi')
                self.assertEqual(perturbation[0]['metric'],'gbps')
                self.assertEqual(perturbation[0]['instrumented'],4)
                self.assertAlmostEqual(perturbation[0]['change_percent'],-21.56862745)
                entries[str(group/'reference-after/measurement')][0]['metadata']['diagnostic_workload']='rr'
                with self.assertRaisesRegex(ValueError,'Mixed diagnostic workloads'):analysis.load(root)
