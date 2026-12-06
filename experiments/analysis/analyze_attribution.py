#!/usr/bin/env python3
"""Read-only component contrasts; never combine traces with ordinary RR estimates."""

# Allow grouped scripts to be invoked directly as well as with python -m.
import sys as _sys
from pathlib import Path as _Path
if __package__ in (None, ""):
    _sys.path.insert(0, str(_Path(__file__).resolve().parents[2]))
import argparse
from collections import defaultdict
import json
from pathlib import Path
import statistics as st

from experiments.analysis import aggregate as aggregate
from experiments.analysis.analyze_head_to_head import write_csv
from experiments.shared.common import save_json
from experiments.studies.attribution_study import invocation_plan

METRICS={'rr':('mean','p50','p90','p99','throughput'), 'single':('throughput',),'multi':('throughput',)}


def load(directory,partial=False):
    state=json.loads((directory/'collection.json').read_text())
    if state['study_type']!='network-attribution':raise ValueError('Wrong collection type')
    if state['smoke']:raise ValueError('Smoke is development evidence, not primary data')
    if state['status']!='passed' and not partial:raise ValueError('Incomplete study; use --partial explicitly')
    rows=[];traces=[];diagnostics=[];perturbation=[]
    for step in state['plan']:
        if step['status']!='passed':continue
        attempt=step['attempts'][-1]
        if attempt['status']!='passed':raise ValueError('Selected attempt failed')
        work=directory/attempt['directory']
        proof=json.loads((work/'path-validation/validation.json').read_text())
        if proof['status']!='passed' or proof['mode']!=step['mode']:raise ValueError('Missing path validation')
        for item in invocation_plan(step,state['samples']):
            trial=work/(f'sample-{item["sample"]:02d}-{item["workload"]}-'+('10us' if item['cpu_latency_us']==10 else 'default'))
            info,obs,warnings=aggregate.load_attempt(trial/'measurement');meta=info['metadata']
            expected=dict(study_type='network-attribution',mode=step['mode'],rebuild_block=step['block'],
                datapath=step['datapath'],forwarding=step['forwarding'],queues=step['queues'],affinity=step['affinity'],
                reversal=step['reversal'],repetition=item['sample'],cpu_latency_us=item['cpu_latency_us'])
            if any(meta.get(k)!=v for k,v in expected.items()) or meta.get('instrumented') or meta.get('quality')!='primary' or meta['status']!='passed':
                raise ValueError('Observation quality/identity mismatch: '+str(trial))
            if len(meta['phases'])!=1:raise ValueError('Expected isolated workload')
            holders=list((trial/'cpu-latency').glob('*/request.jsonl'))
            if len(holders)!=2:raise ValueError('Missing idle-policy proof')
            for p in holders:
                records=[json.loads(l) for l in p.read_text().splitlines()]
                ready=next(r for r in records if r['kind']=='ready');restored=next(r for r in records if r['kind']=='restored')
                from experiments.studies.head_to_head import DEFAULT_QOS
                wanted=10 if item['cpu_latency_us']==10 else DEFAULT_QOS
                if ready['before_us']!=DEFAULT_QOS or ready['effective_us']!=wanted or restored['effective_us']!=restored['expected_us']:
                    raise ValueError('Idle policy mismatch')
            row=dict(block=step['block'],datapath=step['datapath'],forwarding=step['forwarding'],queues=step['queues'],affinity=step['affinity'],
                     reversal=step['reversal'],**item,source=str(trial),warnings=sorted(warnings))
            perf={}
            for r in obs:
                if r['domain']=='performance':
                    if r['metric'] in perf:raise ValueError('Duplicate performance metric')
                    perf[r['metric']]=r['value']
            for metric in METRICS[item['workload']]:
                if metric not in perf:raise ValueError('Missing metric '+metric)
                key=('rr_ops_s' if item['workload']=='rr' else 'gbps') if metric=='throughput' else metric+'_us'
                row[key]=perf[metric]*(.001 if key=='gbps' else 1)
            phase=trial/'measurement'/meta['phases'][0]['directory']
            summary=json.loads((phase/'summary.json').read_text())
            for prefix,label in [('hypervisor-','host'),('worker-','guest')]:
                machines=[v for k,v in summary.items() if k.startswith(prefix)]
                if len(machines)==2 and all(v.get('observed_active_seconds',0)>0 for v in machines):
                    row[label+'_busy_cores']=sum(v['busy_core_seconds']/v['observed_active_seconds'] for v in machines)
            if row.get('host_busy_cores') is not None:
                rate=row.get('rr_ops_s') if item['workload']=='rr' else row.get('gbps',0)/8
                if rate and rate>0:
                    row['host_cpu_us_per_transaction_proxy' if item['workload']=='rr' else 'host_cpu_s_per_gb_proxy']=row['host_busy_cores']/rate*(1e6 if item['workload']=='rr' else 1)
            rows.append(row)
            diagnostics.append(dict(source=str(phase/'summary.json'),block=step['block'],condition=step['name'],datapath=step['datapath'],
                forwarding=step['forwarding'],queues=step['queues'],affinity=step['affinity'],reversal=step['reversal'],
                case_directory=str(work),trial_directory=str(trial),**item,summary=summary))
        for p in work.glob('diagnostic-*/trace/kernel-observations.json'):
            meta=json.loads((p.parent/'measurement/metadata.json').read_text())
            traces.extend({**r,'condition':step['name'],'block':step['block'],'policy':p.parent.parent.name,
                'datapath':step['datapath'],'workload':meta['diagnostic_workload']} for r in json.loads(p.read_text()))
        for diagnostic in work.glob('diagnostic-*'):
            means={};workload=None
            for kind in ('reference-before','trace','reference-after'):
                measurement=diagnostic/kind/'measurement'
                if not (measurement/'metadata.json').exists():continue
                info,observed,_=aggregate.load_attempt(measurement)
                wanted='diagnostic-trace' if kind=='trace' else 'diagnostic-reference'
                meta=info['metadata']
                if meta.get('quality')!=wanted:raise ValueError('Diagnostic identity mismatch')
                current=meta['diagnostic_workload']
                if workload is not None and workload!=current:raise ValueError('Mixed diagnostic workloads')
                workload=current
                metric='mean' if workload=='rr' else 'throughput'
                values=[r['value'] for r in observed if r['domain']=='performance' and r['metric']==metric]
                if len(values)!=1:raise ValueError('Missing diagnostic workload metric')
                means[kind]=values[0]*(1 if workload=='rr' else .001)
            if len(means)==3:
                reference=(means['reference-before']+means['reference-after'])/2
                perturbation.append(dict(condition=step['name'],block=step['block'],datapath=step['datapath'],policy=diagnostic.name,
                    source=str(diagnostic),workload=workload,metric='mean_us' if workload=='rr' else 'gbps',
                    reference_before=means['reference-before'],reference_after=means['reference-after'],
                    instrumented=means['trace'],change_percent=100*(means['trace']/reference-1)))
    return state,rows,traces,diagnostics,perturbation


def block_means(rows):
    groups=defaultdict(list)
    keys=('datapath','block','forwarding','queues','affinity','cpu_latency_us','reversal','workload')
    for row in rows:groups[tuple(row[k] for k in keys)].append(row)
    result=[]
    for identity,items in groups.items():
        row=dict(zip(keys,identity));row['repetitions']=len(items)
        for metric in ('mean_us','p50_us','p90_us','p99_us','rr_ops_s','gbps','host_busy_cores','guest_busy_cores','host_cpu_us_per_transaction_proxy','host_cpu_s_per_gb_proxy'):
            values=[r[metric] for r in items if metric in r]
            if values:
                row[metric]=st.mean(values);row[metric+'_within_setup_sd']=st.stdev(values) if len(values)>1 else None
        result.append(row)
    return result


def contrasts(blocks):
    output=[]
    for before in blocks:
        for after in blocks:
            if before['datapath']!=after['datapath'] or before['block']!=after['block'] or before['workload']!=after['workload']:continue
            changed=[k for k in ('forwarding','queues','affinity','cpu_latency_us','reversal') if before[k]!=after[k]]
            label=None
            if changed==['queues'] and before['queues']==1:label='queues: two vs one'
            if changed==['affinity'] and before['affinity']=='original':label='affinity: pinned vs original'
            if changed==['cpu_latency_us'] and before['cpu_latency_us']==-1:label='idle: 10us vs default'
            if changed==['forwarding'] and before['forwarding']=='legacy' and after['forwarding']=='bpf':label='forwarding: BPF vs prerequisite-matched legacy'
            if changed==['reversal'] and not before['reversal']:label='return-to-baseline vs initial'
            if (not before['reversal'] and not after['reversal'] and
                (before['forwarding'],before['queues'],before['affinity'],before['cpu_latency_us'])==('original',1,'original',-1) and
                (after['forwarding'],after['queues'],after['affinity'],after['cpu_latency_us'])==('bpf',2,'pinned',10)):
                label='combined package vs original baseline'
            if not label:continue
            for metric in ('mean_us','p99_us','rr_ops_s','gbps','host_busy_cores','guest_busy_cores','host_cpu_us_per_transaction_proxy','host_cpu_s_per_gb_proxy'):
                if metric in before and metric in after:
                    first,last=before[metric],after[metric]
                    output.append(dict(datapath=before['datapath'],comparison=label,block=before['block'],workload=before['workload'],metric=metric,
                        forwarding=before['forwarding'],queues=before['queues'],affinity=before['affinity'],
                        cpu_latency_us=before['cpu_latency_us'],reference=first,treatment=last,difference=last-first,
                        change_percent=100*(last/first-1) if first else None))
    return output



def summarize_contrasts(changes):
    keys=('datapath','comparison','workload','metric','forwarding','queues','affinity','cpu_latency_us')
    grouped=defaultdict(list)
    for row in changes:grouped[tuple(row[k] for k in keys)].append(row)
    result=[]
    for key,items in grouped.items():
        if len({r['block'] for r in items})!=len(items):raise ValueError('Duplicate rebuild contrast')
        record=dict(zip(keys,key));record['rebuilds']=len(items)
        for metric in ('reference','treatment','difference','change_percent'):
            values=[r[metric] for r in items if r[metric] is not None]
            if values:
                record[metric]=st.mean(values)
                record[metric+'_between_rebuild_sd']=st.stdev(values) if len(values)>1 else None
        result.append(record)
    return result


def idle_pairs(rows):
    groups=defaultdict(dict)
    keys=('datapath','block','forwarding','queues','affinity','sample','workload')
    for row in rows:
        if not row['reversal']:groups[tuple(row[k] for k in keys)][row['cpu_latency_us']]=row
    result=[]
    for key,pair in groups.items():
        if set(pair)!={-1,10}:continue
        for metric in ('mean_us','p99_us','rr_ops_s','gbps'):
            if metric in pair[-1] and metric in pair[10]:
                a,b=pair[-1][metric],pair[10][metric]
                result.append(dict(zip(keys,key),metric=metric,reference=a,treatment=b,difference=b-a,
                                   change_percent=100*(b/a-1) if a else None))
    return result


def datapath_comparisons(blocks,changes):
    """Match paths within block/context; never subtract unrelated or traced means."""
    gaps=[];interactions=[]
    settings=('block','forwarding','queues','affinity','cpu_latency_us','reversal','workload')
    native={tuple(r[k] for k in settings):r for r in blocks if r['datapath']=='native-bridge'}
    for host in blocks:
        if host['datapath']!='host-vxlan-bridge':continue
        identity=tuple(host[k] for k in settings);base=native.get(identity)
        if base is None:continue
        for metric in ('mean_us','p99_us','rr_ops_s','gbps','host_busy_cores','guest_busy_cores',
                       'host_cpu_us_per_transaction_proxy','host_cpu_s_per_gb_proxy'):
            if metric in base and metric in host:
                gaps.append(dict(zip(settings,identity),metric=metric,native=base[metric],vxlan=host[metric],
                                 vxlan_minus_native=host[metric]-base[metric]))
    keys=('comparison','block','workload','metric','forwarding','queues','affinity','cpu_latency_us')
    native={tuple(r[k] for k in keys):r for r in changes if r['datapath']=='native-bridge'}
    for host in changes:
        if host['datapath']!='host-vxlan-bridge':continue
        identity=tuple(host[k] for k in keys);base=native.get(identity)
        if base is None:continue
        interactions.append(dict(zip(keys,identity),native_change=base['difference'],vxlan_change=host['difference'],
                                 extra_vxlan_change=host['difference']-base['difference']))
    return gaps,interactions


def report(directory,output,partial=False):
    state,rows,traces,diagnostics,perturbation=load(directory,partial)
    if not rows:raise ValueError('No complete primary conditions available')
    blocks=block_means(rows);changes=contrasts(blocks)
    gaps,interactions=datapath_comparisons(blocks,changes)
    output.mkdir(parents=True,exist_ok=False)
    for name,data in [('observations',rows),('block-means',blocks),('contrasts',changes),('kernel-observations',traces),('trace-perturbation',perturbation),('contrast-summary',summarize_contrasts(changes)),('idle-pairs',idle_pairs(rows)),('datapath-gaps',gaps),('optimization-interactions',interactions)]:
        save_json(output/(name+'.json'),data)
        write_csv(output/(name+'.csv'),[{k:v for k,v in r.items() if k!='warnings'} for r in data])
    save_json(output/'diagnostics-index.json',diagnostics)
    # Idle pairs remain distinguishable by sample and setup in observations.csv.
    text=['# Native and host VXLAN component attribution','', 'INTERIM — incomplete collection' if partial else 'Completed primary collection','',
        'Datapaths remain separate throughout. Compare only matched contexts. Queue/affinity/forwarding contrasts cross fresh setups; idle conditions pair within each setup. '
        'Within-setup repetitions are not independent rebuilds. Original versus BPF also changes prerequisites; the forwarding-only control is legacy versus BPF. '
        'Reversals are separate conditions. Traces, diagnostic references and validation runs are excluded from ordinary results.','',
        '| Datapath | Block | Guest profile | Queues | Affinity | Idle µs | Return control | Workload | Mean RR µs | P99 µs | Gb/s | Host busy cores |',
        '|---|---|---|---|---|---|---|---|---|---|---|---|']
    for r in blocks:
        text.append('| '+' | '.join(str(r.get(k,'—')) for k in ('datapath','block','forwarding','queues','affinity','cpu_latency_us','reversal','workload','mean_us','p99_us','gbps','host_busy_cores'))+' |')
    text+=['','## Controlled differences','', '| Datapath | Contrast | Block | Workload | Metric | Reference | Treatment | Difference | Change % |','|---|---|---|---|---|---|---|---|']
    for r in changes:text.append('| '+' | '.join(str(r.get(k,'—')) for k in ('datapath','comparison','block','workload','metric','reference','treatment','difference','change_percent'))+' |')
    text+=['','## Interpretation limits','',
        'Raw per-workload summary records are preserved in diagnostics-index.json, including CPU/task and TCP observations where supported. '
        'Missing/unsupported scheduler or queue statistics are not zeros. CPU is whole-machine activity, not exclusive encapsulation time. CPU-per-work proxies combine interior CPU windows with whole-invocation rates and are approximate, not aligned per-transaction measurements. '
        'Function timings are inclusive, instrumented and potentially batched; scheduler/queue events are local-clock observations. '
        'Do not add them into transaction latency, subtract timestamps between hosts/guests, or infer context-switch reductions from probe counts. '
        'trace-perturbation.csv compares instrumented RR latency or bulk goodput with adjacent untraced references of the same workload; ordinary variability can also contribute. contrast-summary.csv weights rebuild contrasts equally and averages per-block percentage changes (not a ratio of grand means); idle-pairs.csv preserves within-boot repetition pairs. No per-transaction distributed critical-path attribution is claimed.','']
    from experiments.analysis.final_tables import conditions,effects,emit,isolation_details
    text.extend(['',conditions(output,blocks),'',effects(output,summarize_contrasts(changes))])
    text.extend(['',emit(output,'table-D-interactions','Table D2. Optimization change with and without host VXLAN',
        ['Contrast','Isolation status','Setup comparison','Block','Workload','Metric','Reference context (guest/queues/affinity/idle)','Native change','VXLAN change','VXLAN change − native change'],
        [[r['comparison'],isolation_details(r['comparison'])[0],isolation_details(r['comparison'])[3],r['block'],r['workload'],r['metric'],'/'.join(str(r[k]) for k in ('forwarding','queues','affinity','cpu_latency_us')),r['native_change'],r['vxlan_change'],r['extra_vxlan_change']] for r in interactions],
        'Matched block and tuning context across separate native/host-VXLAN setups. Changes are treatment minus reference in the named metric units. '
        'The final column compares changes; it is not isolated VXLAN callback overhead or a within-boot tunnel toggle.')])
    from experiments.analysis.trace_table import cilium_case, write as write_table_e
    cases=[]
    for step in state['plan']:
        if step['status']!='passed':continue
        work=directory/step['attempts'][-1]['directory']
        for trace in work.glob('diagnostic-*/trace'):
            if (trace/'kernel-observations.json').exists():
                meta=json.loads((trace/'measurement/metadata.json').read_text())
                if meta['diagnostic_workload']=='rr':
                    cases.append(cilium_case(trace,f"block {step['block']} {step['name']} {trace.parent.name}"))
    text.extend(['',write_table_e(cases,output)])
    from experiments.analysis.trace_table import write_bulk
    text.extend(['',write_bulk(traces,perturbation,output)])
    from experiments.analysis.optimization_evidence import write as write_evidence
    text.extend(['',write_evidence(directory,output,diagnostics)])
    (output/'report.md').write_text('\n'.join(text))
    print(output/'report.md')


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('directory',type=Path)
    p.add_argument('--output',type=Path,required=True);p.add_argument('--partial',action='store_true')
    a=p.parse_args();report(a.directory.resolve(),a.output.resolve(),a.partial)


if __name__=='__main__':main()
