#!/usr/bin/env python3
"""Analyze physical-host RR idle pairs; keep wake-up traces diagnostic."""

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
from experiments.analysis.analyze_head_to_head import write_csv
from experiments.shared.common import save_json

METRICS=('min_us','mean_us','max_us','p50_us','p90_us','p99_us','rr_ops_s')


def validate_idle(work,policy):
    records=list((work/'cpu-latency').glob('*/request.jsonl'))
    if len(records)!=2:raise ValueError('Missing two-host idle policy evidence')
    for path in records:
        data=[json.loads(l) for l in path.read_text().splitlines()]
        ready=next(r for r in data if r['kind']=='ready');restored=next(r for r in data if r['kind']=='restored')
        if ready['before_us']!=2000000000 or ready['effective_us']!=(10 if policy==10 else 2000000000) or restored['effective_us']!=restored['expected_us']:
            raise ValueError('Idle-policy/restoration mismatch')


def load(directory,partial=False):
    state=json.loads((directory/'collection.json').read_text())
    if state['study_type']!='physical-host-baseline' or state['smoke']:raise ValueError('Expected primary physical-host baseline')
    if state['status']!='passed' and not partial:raise ValueError('Incomplete study; use --partial')
    rows=[]
    for step in state['plan']:
        if step['status']!='passed':continue
        attempt=step['attempts'][-1]
        if attempt['status']!='passed':raise ValueError('Invalid accepted attempt')
        work=directory/attempt['directory'];meta=json.loads((work/'metadata.json').read_text())
        if meta.get('instrumented') or meta.get('quality')!='primary' or meta['status']!='passed':raise ValueError('Invalid primary quality')
        keys=('block','pair','client','server','cpu_latency_us')
        if any(meta[k]!=step[k] for k in keys):raise ValueError('Identity mismatch')
        if meta.get('benchmark')!='netperf TCP_RR' or meta.get('request_bytes')!=1 or meta.get('response_bytes')!=1:
            raise ValueError('Unexpected baseline workload')
        for edge in ('before','after'):
            audits=json.loads((work/('hosts-'+edge+'.json')).read_text())
            if set(audits)!=set(state['hosts']):raise ValueError('Missing physical-host audit')
            for host,audit in audits.items():
                expected=state['hosts'][host];reference=state['host_reference'][host]
                if audit['link']['ifname']!=expected['interface'] or audit['link']['mtu']!=1500 or audit['link'].get('master') is not None:
                    raise ValueError('Invalid physical attachment')
                if len(audit['route'])!=1 or audit['route'][0].get('dev')!=expected['interface']:
                    raise ValueError('Baseline traversed unexpected route')
                if any(audit[k]!=reference[k] for k in ('kernel','boot_id')) or audit['policy']!=state['policy_reference'][host]:
                    raise ValueError('Host environment changed')
        validate_idle(work,step['cpu_latency_us'])
        rows.append(dict(source=str(work),**{k:step[k] for k in keys},**json.loads((work/'metrics.json').read_text())))
    return state,rows


def summarize(rows):
    groups=defaultdict(list)
    for row in rows:groups[(row['block'],row['client'],row['server'],row['cpu_latency_us'])].append(row)
    blocks=[]
    for (block,client,server,policy),items in groups.items():
        result=dict(block=block,client=client,server=server,cpu_latency_us=policy,repetitions=len(items))
        for metric in METRICS:
            values=[r[metric] for r in items];result[metric]=st.mean(values)
            result[metric+'_within_block_sd']=st.stdev(values) if len(values)>1 else None
        blocks.append(result)
    grouped=defaultdict(list)
    for row in blocks:grouped[(row['client'],row['server'],row['cpu_latency_us'])].append(row)
    result=[]
    for (client,server,policy),items in grouped.items():
        row=dict(client=client,server=server,cpu_latency_us=policy,measurement_blocks=len(items),invocations=sum(r['repetitions'] for r in items))
        for metric in METRICS:
            values=[r[metric] for r in items];row[metric]=st.mean(values)
            row[metric+'_between_block_sd']=st.stdev(values) if len(values)>1 else None
        result.append(row)
    return blocks,result


def pairs(rows):
    grouped=defaultdict(dict)
    for row in rows:grouped[(row['block'],row['client'],row['server'],row['pair'])][row['cpu_latency_us']]=row
    output=[]
    for (block,client,server,pair),items in grouped.items():
        if set(items)!={-1,10}:continue
        for metric in ('mean_us','p99_us','rr_ops_s'):
            a,b=items[-1][metric],items[10][metric]
            output.append(dict(block=block,client=client,server=server,pair=pair,metric=metric,
                               reference=a,treatment=b,difference=b-a,change_percent=100*(b/a-1) if a else None))
    return output


def report(directory,output,partial=False):
    state,rows=load(directory,partial)
    if not rows:raise ValueError('No accepted primary observations')
    blocks,summary=summarize(rows);output.mkdir(parents=True,exist_ok=False)
    for name,data in [('observations',rows),('block-means',blocks),('summary',summary),('idle-pairs',pairs(rows))]:
        save_json(output/(name+'.json'),data);write_csv(output/(name+'.csv'),data)
    traces=[];perturbation=[]
    for group in directory.glob('diagnostic-*'):
        trace=group/'trace';p=trace/'kernel-observations.json'
        if not p.exists():continue
        traces.extend({**r,'source':str(p)} for r in json.loads(p.read_text()))
        values={}
        for label in ('reference-before','trace','reference-after'):
            folder=group/label
            meta=json.loads((folder/'metadata.json').read_text())
            if meta['quality']!=('diagnostic-trace' if label=='trace' else 'diagnostic-reference'):raise ValueError('Diagnostic identity mismatch')
            values[label]=json.loads((folder/'metrics.json').read_text())['mean_us']
        reference=(values['reference-before']+values['reference-after'])/2
        perturbation.append(dict(source=str(group),reference_before_us=values['reference-before'],reference_after_us=values['reference-after'],
            instrumented_us=values['trace'],change_percent=100*(values['trace']/reference-1)))
    for name,data in [('kernel-observations',traces),('trace-perturbation',perturbation)]:
        save_json(output/(name+'.json'),data);write_csv(output/(name+'.csv'),data)
    text=['# Physical hypervisor baseline','', 'INTERIM' if partial else 'Completed primary measurements','',
      'Direct experiment-NIC TCP_RR, one-byte request and response. Separate cohort from Cilium/VM results. '
      'Blocks are repeated measurement periods on unchanged physical boots, not independent host rebuilds. '
      'P99 is the average of invocation P99s. CPU idle-state usage before/after is retained in each policy holder record. '
      'Ordinary RR is not a hardware wake-up latency measurement; scheduler/device traces are separate and instrumented.','',
      '| Client | Server | Idle µs | Blocks | Mean RR µs | P99 µs | RR ops/s |', '|---|---|---|---|---|---|---|']
    for r in summary:text.append('| '+' | '.join(str(r[k]) for k in ('client','server','cpu_latency_us','measurement_blocks','mean_us','p99_us','rr_ops_s'))+' |')
    text+=['','Idle -1 means default. Traces describe local-clock netperf/netserver runnable delays and physical-interface queue handoffs; '
           'they do not measure pure C-state exit latency or justify subtracting this RR from VM RR as a precise virtualization cost. '
           'Host background/VM activity is not shut down automatically. Power and one-way wire latency are not measured.','']
    from experiments.analysis.final_tables import physical
    text.extend(['',physical(output,summary)])
    from experiments.analysis.trace_table import write as write_table_e
    cases=[]
    for group in directory.glob('diagnostic-*'):
        trace=group/'trace'
        if not (trace/'kernel-observations.json').exists():continue
        meta=json.loads((trace/'metadata.json').read_text())
        if not meta.get('instrumented') or meta.get('quality')!='diagnostic-trace':raise ValueError('Invalid diagnostic Table E source')
        cases.append(dict(label=group.name,stages=json.loads((trace/'kernel-observations.json').read_text()),
                     rr_mean_us=json.loads((trace/'metrics.json').read_text())['mean_us'],source=str(trace)))
    text.extend(['',write_table_e(cases,output)])
    (output/'report.md').write_text('\n'.join(text));print(output/'report.md')


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('directory',type=Path);p.add_argument('--output',type=Path,required=True);p.add_argument('--partial',action='store_true')
    a=p.parse_args();report(a.directory.resolve(),a.output.resolve(),a.partial)


if __name__=='__main__':main()
