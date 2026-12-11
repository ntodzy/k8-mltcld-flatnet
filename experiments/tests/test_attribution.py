import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch, Mock
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from experiments.studies import attribution_study as study
from experiments.analysis import analyze_attribution as analysis
from experiments.controls import kernel_guard as kernel_guard


class AttributionTests(unittest.TestCase):
    def test_full_factorial_and_reversals_are_separate(self):
        plan=study.plan(3,123,list(study.PROFILES),datapaths=['host-vxlan-bridge'])
        self.assertEqual(len(plan),45)
        for block in (1,2,3):
            for profile in study.PROFILES:
                selected=[s for s in plan if s['block']==block and s['forwarding']==profile]
                ordinary=[s for s in selected if not s['reversal']]
                self.assertEqual({(s['queues'],s['affinity']) for s in ordinary},
                                 {(1,'original'),(1,'pinned'),(2,'original'),(2,'pinned')})
                self.assertTrue(selected[-1]['reversal'])
                self.assertEqual((selected[-1]['queues'],selected[-1]['affinity']),(1,'original'))
        self.assertEqual(sum(len(list(study.invocation_plan(s,5))) for s in plan),1215)
        self.assertEqual(plan,study.plan(3,123,list(study.PROFILES),datapaths=['host-vxlan-bridge']))
        self.assertNotEqual([s['forwarding'] for s in plan[:15]],[s['forwarding'] for s in plan[15:30]])

    def test_original_idle_targeted_design(self):
        plan=study.plan(3,123,['original'],design='original-idle')
        self.assertEqual(len(plan),6)
        self.assertEqual({s['datapath'] for s in plan},set(study.DATAPATHS))
        self.assertTrue(all((s['queues'],s['affinity'],s['policies'],s['reversal']) ==
                            (1,'original',[-1,10],False) for s in plan))
        self.assertEqual(sum(len(list(study.invocation_plan(s,3))) for s in plan),108)
        self.assertEqual(sum(len(list(study.diagnostic_plan(s))) for s in plan),36)
        with self.assertRaises(ValueError):
            study.plan(3,123,['original','bpf'],design='original-idle')

    def test_idle_pairs_share_samples_and_reverse_order(self):
        step=study.plan(1,1,['original'],datapaths=['host-vxlan-bridge'])[0]
        items=list(study.invocation_plan(step,2))
        for workload in study.WORKLOADS:
            self.assertEqual([i['cpu_latency_us'] for i in items if i['sample']==1 and i['workload']==workload],[-1,10])
            self.assertEqual([i['cpu_latency_us'] for i in items if i['sample']==2 and i['workload']==workload],[10,-1])
        step['reversal']=True
        self.assertTrue(all(i['cpu_latency_us']==-1 for i in study.invocation_plan(step,2)))

    def test_prerequisites_are_not_confused_with_forwarding(self):
        for profile,legacy in [('original','true'),('legacy','true'),('bpf','false')]:
            added=str(profile!='original').lower()
            config={'data':{'kube-proxy-replacement':added,'enable-bpf-masquerade':added,'enable-host-legacy-routing':legacy}}
            study.validate_profile({'forwarding':profile},config)
        with self.assertRaises(ValueError):
            study.validate_profile({'forwarding':'legacy'},{'data':{'kube-proxy-replacement':'false'}})

    def test_kernel_drift_rejected_instead_of_relabelling(self):
        env={'worker-1':{'kernel':'old'},'hypervisor-node1':{'kernel':'host'}}
        study.check_kernels(env,'old','host')
        with self.assertRaises(ValueError):study.check_kernels(env,'new','host')

    def test_condition_failure_restores_affinity_before_queues(self):
        events=[]
        step={'mode':'host-vxlan-1450','queues':2,'affinity':'pinned'}
        with tempfile.TemporaryDirectory() as tmp, \
             patch.object(study.h2h,'restore_affinity',side_effect=lambda *_:events.append('restore')), \
             patch.object(study,'run_logged'), \
             patch.object(study.queues,'configure',side_effect=lambda *a,**k:events.append('queue'+str(k['queues']))), \
             patch.object(study.affinity,'configure',side_effect=RuntimeError('partial pin')):
            with self.assertRaises(RuntimeError):study.execute_case(Path(tmp),step,{},Path(tmp))
        self.assertEqual(events,['restore','queue2','restore','queue1'])

    def test_policy_closed_on_failed_measurement(self):
        with tempfile.TemporaryDirectory() as tmp, \
             patch.object(study,'environment',return_value={}), \
             patch.object(study.h2h,'host_audit',return_value={}), \
             patch.object(study.h2h,'validate_audit'), \
             patch.object(study.h2h,'validate_policy'), \
             patch.object(study,'requests',return_value=['holder']), \
             patch.object(study,'close_requests') as close, \
             patch.object(study,'measured',side_effect=RuntimeError('benchmark')):
            with self.assertRaises(RuntimeError):study.measure_trial(Path(tmp)/'trial',{'mode':'host-vxlan-1450'},
                {'condition_environment':{},'condition_vhost':{},'duration':30},dict(sample=1,cpu_latency_us=-1,workload='rr'))
            close.assert_called_once_with(['holder'])

    def test_forwarding_contrast_requires_identical_other_settings(self):
        def row(profile,queues=2,block=1):
            return dict(datapath='host-vxlan-bridge',block=block,forwarding=profile,queues=queues,affinity='pinned',cpu_latency_us=-1,
                        reversal=False,workload='rr',mean_us=1000 if profile=='legacy' else 800)
        result=analysis.contrasts([row('legacy'),row('bpf'),row('bpf',1),row('bpf',2,2)])
        forwarding=[r for r in result if r['comparison'].startswith('forwarding')]
        self.assertEqual(len(forwarding),1)
        self.assertAlmostEqual(forwarding[0]['change_percent'],-20)

    def test_smoke_cannot_be_accepted_as_primary(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/'collection.json').write_text(json.dumps(dict(study_type='network-attribution',smoke=True,status='passed')))
            with self.assertRaises(ValueError):analysis.load(root)

    def test_grub_guard_accepts_only_installed_layout_identity(self):
        grub="submenu 'Advanced options for Ubuntu' {\n menuentry 'Ubuntu, with Linux 6.8.0-147-generic' {\n"
        config=kernel_guard.grub_selection(grub,'6.8.0-147-generic')
        self.assertIn('Advanced options for Ubuntu>Ubuntu, with Linux 6.8.0-147-generic',config)
        with self.assertRaises(ValueError):kernel_guard.grub_selection(grub,'6.8.0-151-generic')
        with self.assertRaises(ValueError):kernel_guard.grub_selection(grub,'bad; command')


class AttributionSummaryTests(unittest.TestCase):
    def test_rebuild_contrasts_are_equal_weight_and_duplicate_rebuilds_rejected(self):
        def row(block,difference):
            return dict(datapath='host-vxlan-bridge',comparison='queues',workload='multi',metric='gbps',forwarding='original',
                        queues=1,affinity='original',cpu_latency_us=-1,block=block,
                        reference=4,treatment=4+difference,difference=difference,change_percent=25*difference)
        result=analysis.summarize_contrasts([row(1,1),row(2,3)])
        self.assertEqual(result[0]['difference'],2)
        self.assertEqual(result[0]['rebuilds'],2)
        with self.assertRaises(ValueError):analysis.summarize_contrasts([row(1,1),row(1,3)])

    def test_idle_pairs_do_not_cross_setups_or_samples(self):
        def row(sample,policy,value):
            return dict(datapath='host-vxlan-bridge',block=1,forwarding='bpf',queues=2,affinity='pinned',sample=sample,
                        workload='rr',reversal=False,cpu_latency_us=policy,mean_us=value)
        pairs=analysis.idle_pairs([row(1,-1,800),row(1,10,400),row(2,-1,900)])
        self.assertEqual(len(pairs),1)
        self.assertEqual(pairs[0]['difference'],-400)

class AttributionLoaderTests(unittest.TestCase):
    def test_only_complete_primary_setups_enter_analysis_and_traces_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);step=study.plan(1,1,['original'],datapaths=['host-vxlan-bridge'])[0]
            step.update(status='passed',attempts=[dict(status='passed',directory='accepted')])
            failed=dict(step,name='failed',status='failed',attempts=[dict(status='failed',directory='failed')])
            state=dict(study_type='network-attribution',smoke=False,status='failed',samples=1,plan=[step,failed])
            (root/'collection.json').write_text(json.dumps(state))
            work=root/'accepted';(work/'path-validation').mkdir(parents=True)
            (work/'path-validation/validation.json').write_text(json.dumps(dict(status='passed',mode=step['mode'])))
            entries={}
            for item in study.invocation_plan(step,1):
                trial=work/(f"sample-{item['sample']:02d}-{item['workload']}-"+('10us' if item['cpu_latency_us']==10 else 'default'))
                measurement=trial/'measurement';measurement.mkdir(parents=True)
                (measurement/'phase').mkdir()
                summary={name:dict(observed_active_seconds=20,busy_core_seconds=10) for name in ('worker-1','worker-2','hypervisor-node1','hypervisor-node2')}
                (measurement/'phase/summary.json').write_text(json.dumps(summary))
                for host in ('node1','node2'):
                    holder=trial/'cpu-latency'/host;holder.mkdir(parents=True)
                    records=[dict(kind='ready',before_us=2000000000,effective_us=10 if item['cpu_latency_us']==10 else 2000000000),
                             dict(kind='restored',effective_us=2000000000,expected_us=2000000000)]
                    (holder/'request.jsonl').write_text('\n'.join(json.dumps(r) for r in records))
                meta=dict(datapath=step['datapath'],study_type='network-attribution',mode=step['mode'],rebuild_block=1,forwarding='original',queues=1,
                          affinity='original',reversal=False,repetition=1,cpu_latency_us=item['cpu_latency_us'],
                          instrumented=False,quality='primary',status='passed',phases=[dict(directory='phase')])
                obs=[dict(domain='performance',metric=m,value=100) for m in analysis.METRICS[item['workload']]]
                entries[str(measurement)]=({'metadata':meta},obs,[])
            with patch.object(analysis.aggregate,'load_attempt',side_effect=lambda p:entries[str(p)]):
                _,rows,_,_,_=analysis.load(root,partial=True)
                self.assertEqual(len(rows),6)
                self.assertTrue(all(r['host_busy_cores']==1 for r in rows))
                analysis.report(root,root/'analysis',partial=True)
                self.assertTrue((root/'analysis/idle-pairs.csv').exists())
                self.assertTrue((root/'analysis/contrast-summary.csv').exists())
                self.assertTrue((root/'analysis/table-F.md').exists())
                self.assertTrue((root/'analysis/evidence-threads.csv').exists())
                next(iter(entries.values()))[0]['metadata']['instrumented']=True
                with self.assertRaises(ValueError):analysis.load(root,partial=True)


if __name__=='__main__':unittest.main()
