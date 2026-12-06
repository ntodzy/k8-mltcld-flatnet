import importlib
import json
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from experiments.catalogue import STUDIES, command
from experiments.studies import attribution_study as attribution_study
from experiments.analysis.analyze_attribution import block_means, contrasts
from experiments.shared.common import ROOT


class OrganizationTests(unittest.TestCase):
    def test_final_imports_resolve_without_compatibility_layer(self):
        self.assertFalse((ROOT/'experiments/_entrypoint.py').exists())
        self.assertFalse((ROOT/'experiments/_modules.json').exists())
        self.assertEqual(importlib.import_module('experiments.shared.common').ROOT,ROOT)

    def test_remote_agent_sources_are_standalone_implementations(self):
        from experiments.tracing import diagnostics as diagnostics; from experiments.controls import queues as queues; from experiments.controls import affinity as affinity
        for module,name in [(diagnostics,'diagnostic_agent.py'),(queues,'queue_agent.py'),(affinity,'affinity_agent.py')]:
            source=Path(module.__file__).with_name(name).read_text()
            self.assertNotIn('from _entrypoint import expose',source)
            compile(source,name,'exec')

    def test_source_snapshot_includes_canonical_implementations_and_mapping(self):
        from experiments.studies import head_to_head as head_to_head
        sources={str(p.relative_to(ROOT)) for p in head_to_head.source_files()}
        for name in ('experiments/studies/attribution_study.py',
                     'experiments/controls/queue_agent.py','experiments/tracing/latency_trace.py'):
            self.assertIn(name,sources)

    def test_launcher_passes_options_and_keeps_resume_architectures_immutable(self):
        argv=command('placement','run',['--background'])
        self.assertIn('host-vxlan-macvtap',argv)
        self.assertIn('native-macvtap',argv)
        self.assertEqual(argv[-1],'--background')
        self.assertNotIn('--architectures',command('placement','run',['--resume','saved']))
        self.assertEqual(command('isolation','plan',[])[-1],'--dry-run')
        self.assertEqual(command('host-baseline','analyze',['saved','--output','analysis'])[2],'experiments.analysis.analyze_host_baseline')
        with self.assertRaises(ValueError):command('unknown','run',[])

    def test_focused_plan_preserves_required_contrasts_with_450_invocations(self):
        schedule=attribution_study.plan(3,1,list(attribution_study.PROFILES),'focused',datapaths=['host-vxlan-bridge'])
        self.assertEqual(len(schedule),24)
        self.assertEqual(sum(len(list(attribution_study.invocation_plan(s,5))) for s in schedule),450)
        rows=[]
        for step in schedule:
            for item in attribution_study.invocation_plan(step,5):
                rows.append(dict(datapath=step['datapath'],block=step['block'],forwarding=step['forwarding'],queues=step['queues'],
                    affinity=step['affinity'],reversal=step['reversal'],**item,mean_us=100,gbps=4))
        comparisons={r['comparison'] for r in contrasts(block_means(rows))}
        for name in ('queues: two vs one','affinity: pinned vs original','idle: 10us vs default',
                     'forwarding: BPF vs prerequisite-matched legacy','combined package vs original baseline',
                     'return-to-baseline vs initial'):
            self.assertIn(name,comparisons)
        self.assertFalse(any(r['forwarding']=='original' and r['cpu_latency_us']==10 for r in rows))
        self.assertTrue(any(r['forwarding']=='legacy' and r['cpu_latency_us']==10 for r in rows))

    def test_factorial_design_remains_available(self):
        schedule=attribution_study.plan(3,1,list(attribution_study.PROFILES),'factorial',datapaths=['host-vxlan-bridge'])
        self.assertEqual(sum(len(list(attribution_study.invocation_plan(s,5))) for s in schedule),1215)


if __name__=='__main__':unittest.main()
