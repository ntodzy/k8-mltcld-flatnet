"""Offline publication of measured diagnostics beside intervention effects."""
import json
from pathlib import Path
from experiments.analysis.analyze_head_to_head import write_csv
from experiments.analysis.final_tables import emit,ISOLATION_NOTE
from experiments.shared.common import save_json

EVIDENCE_MAP=[
    ['Queues','Guest ethtool channels; live VirtIO/vhost XML; attachment audit',
     'Per-core and vhost-thread activity; exposed NIC/queue counters; softirq/softnet; Pod TCP counters',
     'Queue capacity changed; evidence can test backend concentration and transport tradeoffs',
     'Driver counters may be absent. More queues alone does not prove balanced work, less queueing or less reordering.'],
    ['Vhost affinity','Managed task identities and actual affinity masks; restoration records',
     'Thread CPU activity; sampled CPU placement/changes; available scheduler waits; separate wake-up/off-CPU traces',
     'Pinning was applied; evidence can test execution concentration and scheduling changes',
     'Sampled CPU changes are not a complete migration count; cache/NUMA effects are not separately isolated.'],
    ['Idle policy','Requested/effective/default policy and verified restoration',
     'Idle-state usage/residency in holder records; separate task runnable/off-CPU and available KVM observations',
     'Eligible idle policy changed; evidence can test whether scheduling delays accompany RR changes',
     'Holder windows differ from benchmark windows. Runnable delay is not pure hardware C-state exit latency.'],
    ['Guest forwarding','Saved Cilium configuration, live routing/service/masquerade status and kube-proxy presence',
     'CPU/softirq/TCP observations; BPF-hook snapshots; separate TX/RX path/function observations',
     'Prerequisite-matched legacy/BPF contrast isolates the supported forwarding setting',
     'Hook presence and probe counts do not establish lower total kernel work, context-switch reductions or exclusive BPF cost.'],
]
NOTE=('Configuration proof establishes the requested intervention; diagnostic observations support a mechanism only when '
      'the corresponding measured change is present. Unsupported or absent evidence is unavailable, not zero. '
      'These diagnostics do not strengthen bundled comparisons into single-setting effects. '+ISOLATION_NOTE)


def write(directory,output,diagnostics):
    directory,output=Path(directory),Path(output)
    machines=[];threads=[];counters=[];proof=[];policies=[]
    seen_cases=set();seen_trials=set()
    for item in diagnostics:
        context={k:item.get(k) for k in ('datapath','block','condition','forwarding','queues','affinity','reversal','sample','workload','cpu_latency_us')}
        source=Path(item['source'])
        for target,summary in item['summary'].items():
            identity=dict(context,target=target,source=str(source))
            active=summary.get('observed_active_seconds')
            cores={k:v for k,v in summary.get('per_core',{}).items() if k!='cpu' and v.get('busy_percent') is not None}
            hottest=max(cores,key=lambda k:cores[k]['busy_percent']) if cores else None
            warning='; '.join(summary.get('warnings',[]))
            machines.append(dict(identity,observed_active_seconds=active,
                busy_core_equivalents=summary['busy_core_seconds']/active if active and active>0 and 'busy_core_seconds' in summary else None,
                hottest_logical_cpu=hottest,hottest_cpu_busy_percent=cores[hottest]['busy_percent'] if hottest else None,
                softnet_dropped=summary.get('softnet_delta',{}).get('dropped'),
                softnet_time_squeeze=summary.get('softnet_delta',{}).get('time_squeeze'),warnings=warning,
                raw_samples=str(source.parent/target/'samples.jsonl')))
            scheduler_disabled='scheduler statistics are disabled' in warning.lower()
            for task in summary.get('threads',[]):
                threads.append(dict(identity,**{k:task.get(k) for k in ('pid','tid','starttime','comm','domain','pod_uid','cpu_percent_one_core','observed_cpus','sampled_cpu_changes')},
                    scheduler_wait_ms=None if scheduler_disabled else task.get('scheduler_wait_ms'),
                    scheduler_wait_status='unavailable: scheduler statistics disabled' if scheduler_disabled else 'reported' if task.get('scheduler_wait_ms') is not None else 'unavailable'))
            for uid,pod in summary.get('pod_tcp',{}).items():
                for family in ('snmp_delta','netstat_delta'):
                    for metric,value in pod.get(family,{}).items():
                        counters.append(dict(identity,family='pod_'+family,entity=uid,metric=metric,value=value,
                            observed_seconds=pod.get('observed_seconds'),host_network=pod.get('host_network')))
            for interface,values in summary.get('nic_counter_delta',{}).items():
                for metric,value in values.items():
                    counters.append(dict(identity,family='NIC whole-invocation delta',entity=interface,metric=metric,value=value))
            for family in ('softirq_delta','softnet_delta'):
                for metric,value in summary.get(family,{}).items():
                    counters.append(dict(identity,family=family,entity=target,metric=metric,value=value))
        case=Path(item['case_directory']) if item.get('case_directory') else None
        if case and str(case) not in seen_cases:
            seen_cases.add(str(case))
            for artifact in ('environment.json','attachment-audit.json','queues.json','affinity.json','profile-status.json',
                             'daemonsets.json','path-validation/measurement/cilium-config.json','path-validation/validation.json',
                             'affinity-restoration.json','queues-restoration.json'):
                path=case/artifact
                proof.append(dict(**{k:context[k] for k in ('datapath','block','condition','forwarding','queues','affinity','reversal')},
                                  artifact=artifact,available=path.is_file(),source=str(path),
                                  note='affinity.json is not expected when original masks are retained' if artifact=='affinity.json' else ''))
        trial=Path(item['trial_directory']) if item.get('trial_directory') else None
        if trial and str(trial) not in seen_trials:
            seen_trials.add(str(trial))
            for path in (trial/'cpu-latency').glob('*/request.jsonl'):
                records=[json.loads(line) for line in path.read_text().splitlines()]
                ready=next((r for r in records if r['kind']=='ready'),{})
                restored=next((r for r in records if r['kind']=='restored'),{})
                policies.append(dict(context,target=path.parent.name,requested_us=ready.get('requested_us'),
                    effective_us=ready.get('effective_us'),before_us=ready.get('before_us'),
                    restored_us=restored.get('effective_us'),expected_restored_us=restored.get('expected_us'),
                    idle_states_before=len(ready.get('idle',{})),idle_states_after=len(restored.get('idle',{})),source=str(path),
                    idle_state_scope='Per-CPU usage/residency retained in source; holder window includes benchmark setup/cleanup'))
    for name,rows in [('evidence-machines',machines),('evidence-threads',threads),('evidence-counters',counters),('evidence-configuration',proof),('evidence-idle-policy',policies)]:
        save_json(output/(name+'.json'),rows)
        write_csv(output/(name+'.csv'),rows)
    text=emit(output,'table-F','Table F. Evidence supporting each optimization',
        ['Optimization','Configuration proof','Diagnostic observations','Supported inference','Interpretation limit'],EVIDENCE_MAP,NOTE)
    text+='''

Numerical evidence accompanies this map:

- [Machine activity and sampling windows](evidence-machines.csv): per-invocation busy-core equivalents, hottest sampled logical CPU, softnet indicators and warnings.
- [Thread activity and sampled placement](evidence-threads.csv): PID/TID/start identity, VM/Pod identity where available, CPU activity, sampled CPU changes and available scheduler wait.
- [Pod TCP, NIC and softirq/softnet counters](evidence-counters.csv): exact counter names, target and entity retained. NIC deltas cover the whole invocation; Pod counters use their observed active window. Counters are exported once per target/entity, never duplicated per core.
- [Configuration/cleanup artifact availability](evidence-configuration.csv): paths to live audits, Cilium state, queues, affinity, path validation and restoration. File presence is not an additional independent validation.
- [Effective idle policy and restoration](evidence-idle-policy.csv): holder observations and links to per-CPU idle-state usage/residency. Zero available states means no state observations, not zero idle time.

Every numerical row retains its native/VXLAN datapath, rebuild block, condition, workload, repetition, machine and source as applicable. JSON copies preserve structured values. Raw samples retain qdisc observations where tc succeeds; BPF-hook snapshots and instrumented function/wait observations remain with Table E. Diagnostic traces are excluded from ordinary performance rows. Empty exports mean no accepted observations were supplied; no evidence values are inferred.
'''
    (output/'table-F.md').write_text(text)
    return text
