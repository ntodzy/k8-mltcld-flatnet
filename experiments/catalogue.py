"""Question-led experiment catalogue; no host or filesystem mutations."""
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parent
STUDIES={
 'host-baseline':dict(group='1. Physical reference',runner='experiments.studies.host_baseline',analyzer='experiments.analysis.analyze_host_baseline',
    flags=[],question='Direct physical-host RR and default/10us idle/wake-up pairs',guide='host-baseline.md',status='Implemented; live validation pending'),
 'placement':dict(group='2. Architecture comparison',runner='experiments.studies.head_to_head',analyzer='experiments.analysis.analyze_head_to_head',
    flags=['--architectures','cilium-macvtap','cilium-bridge','host-vxlan','native-macvtap','host-vxlan-macvtap','guest-vxlan','guest-vxlan-bridge','native-bridge'],
    question='Native, Cilium, custom guest and host VXLAN attachments under baseline/full package',guide='vxlan-head-to-head.md',
    status='Original three architectures measured across 3 blocks; native/host-macvtap extension 1 block; full-package custom guest pending'),
 'isolation':dict(group='3. Component attribution',runner='experiments.studies.attribution_study',analyzer='experiments.analysis.analyze_attribution',
    flags=[],question='Matched native/host VXLAN queue, affinity, forwarding x idle and package controls',guide='attribution-study.md',
    status='Implemented; live validation pending'),
 'paths':dict(group='4. Mechanism controls',runner='experiments.studies.latency_study',analyzer='experiments.analysis.analyze_latency',flags=[],
    question='Paired custom guest/host tunnel versus bypass; historical path x idle and separate traces',
    guide='latency-isolation.md',status='Historical measurement study; additional rerun optional'),
 'mtu':dict(group='Optional baseline refresh',runner='experiments.studies.collect',analyzer=None,
    flags=['--modes','native','direct-1450','--pod-only','--diagnostics'],
    question='Native Pod MTU 1500 vs 1450 with otherwise baseline settings',guide='direct-1450.md',
    status='Measured historically; refresh separately when required'),
 'modes':dict(group='Historical and supporting',runner='experiments.studies.collect',analyzer=None,flags=[],
    question='Original eight mode baselines: MTU, native, local VM and custom overlays',guide='collection.md',status='Measured; retained for reproducing baseline cohorts'),
 'legacy-bottleneck':dict(group='Historical and supporting',runner='experiments.studies.study',analyzer='experiments.analysis.analyze_study',flags=[],
    question='Original combined mode rerun and queue/affinity controls',guide='bottleneck-study.md',status='Superseded for new component attribution by isolation'),
 'legacy-forwarding':dict(group='Historical and supporting',runner='experiments.studies.host_latency_study',analyzer='experiments.analysis.analyze_host_latency',flags=[],
    question='Original guest-forwarding and paired idle/throughput studies',guide='host-latency-optimization.md',status='Superseded for new host-component attribution by isolation'),
}
FINAL=('host-baseline','placement','isolation')


def command(name,action,arguments):
    if name not in STUDIES:raise ValueError('Unknown study: '+name)
    item=STUDIES[name]
    if action=='analyze':
        if item['analyzer'] is None:raise ValueError('Use aggregate.py on selected successful mode attempts')
        return [sys.executable,'-m',item['analyzer'],*arguments]
    if action not in ('run','plan'):raise ValueError('Unknown action')
    # Resume must use its immutable saved architecture selection.
    flags=[] if '--resume' in arguments else item['flags']
    return [sys.executable,'-m',item['runner'],*flags,*arguments,*(['--dry-run'] if action=='plan' else [])]
