#!/usr/bin/env python3
"""Aggregate validated distributed samples; match contrasts inside each testbed/block."""
import argparse,json,statistics
from collections import defaultdict
from pathlib import Path
import sys
if __package__ in (None,''):sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from experiments.analysis import analyze_head_to_head as placement,analyze_attribution as isolation
from experiments.shared.common import save_json
from experiments.studies.head_to_head import AVAILABLE_ARCHITECTURES

def unique(rows,kind):
    keys=('architecture','profile','block','workload','scope','repetition') if kind=='placement' else ('datapath','forwarding','queues','affinity','cpu_latency_us','reversal','block','workload','sample')
    seen=set()
    for r in rows:
        k=tuple(r.get(x,'cross-host' if x=='scope' else None) for x in keys)
        if k in seen:raise ValueError('Duplicate scientific sample identity: '+repr(k))
        seen.add(k)
    return rows

def paired_summary(rows):
    grouped=defaultdict(list)
    identity=('family','datapath','comparison','workload','scope','metric','forwarding','queues','affinity','cpu_latency_us')
    for r in rows:grouped[tuple(r.get(k) for k in identity)].append(r)
    result=[]
    for key,items in grouped.items():
        if len({(x['testbed'],x['block']) for x in items})!=len(items):raise ValueError('Repeated matched block contrast')
        out=dict(zip(identity,key),blocks=len(items),testbeds=sorted({r['testbed'] for r in items}))
        for metric in ('difference','change_percent'):
            values=[r[metric] for r in items if r.get(metric) is not None]
            if values:
                out[metric]=statistics.mean(values)
                out[metric+'_between_block_sd']=statistics.stdev(values) if len(values)>1 else None
        result.append(out)
    return result

def aggregate(campaign,output,partial=False):
    spec=json.loads(campaign.read_text())
    if not partial:
        for name in spec['testbeds']:
            status=campaign.parent/(name+'-status.json')
            if not status.exists() or json.loads(status.read_text())['status']!='passed':raise ValueError('Testbed incomplete: '+name)
    output.mkdir(parents=True,exist_ok=False)
    observations={'placement':[],'isolation':[]};sources=[];traces=[];kernels=set()
    parent=Path(spec['parent'])
    collections=[('current',parent)]
    for name,bed in spec['testbeds'].items():
        root=Path(bed['workspace'])/'results/final/primary'
        collections += [(name,p.parent) for p in root.glob('*/collection.json')]
    for name,directory in collections:
        s=json.loads((directory/'collection.json').read_text())
        if s.get('smoke'):raise ValueError('Smoke cannot enter distributed primary evidence')
        if directory==parent:
            accepted=set(spec['completed_parent_cases']);s['plan']=[x for x in s['plan'] if x['name'] in accepted]
            # Parent is read-only; the loader already selects passed cases. Ensure no new cases appeared.
            actual=json.loads((directory/'collection.json').read_text())
            if {x['name'] for x in actual['plan'] if x['status']=='passed'}!=accepted:raise ValueError('Parent results changed after partitioning')
        elif s.get('campaign')!=spec['campaign'] or s.get('testbed')!=name:raise ValueError('Campaign/testbed identity mismatch')
        if directory!=parent and s['status']!='passed' and not partial:raise ValueError('Incomplete shard: '+str(directory))
        if s['duration']!=spec['duration']:raise ValueError('Benchmark duration differs')
        if s.get('hardware_reference'):
            ref=s['hardware_reference'];sig=tuple(sorted({(('host' if k.startswith('hypervisor-') else 'guest'),v['kernel']) for k,v in ref.items()}))
            kernels.add(sig)
        sources.append(dict(testbed=name,directory=str(directory),status=s['status'],samples=s['samples'],
                            diagnostics_only=s.get('diagnostics_only',False),source_sha256=s.get('source_sha256')))
        if s['study_type']=='vxlan-head-to-head':
            if s.get('diagnostics_only'):rows=[]
            else:_,rows=placement.load(directory,partial=True)
            kind='placement'
        elif s['study_type']=='network-attribution':
            _,rows,*_=isolation.load(directory,partial=True);kind='isolation'
        else:continue
        if any(r['block']!=spec['testbeds'][name]['block'] for r in rows):raise ValueError('Sample belongs to another assigned block')
        observations[kind].extend(dict(r,testbed=name,collection=str(directory)) for r in rows)
        for step in s['plan']:
            if step['status']!='passed':continue
            work=directory/step['attempts'][-1]['directory']
            for f in work.glob('diagnostic-*/trace/kernel-observations.json'):
                traces.extend(dict(r,testbed=name,block=step['block'],condition=step['name'],collection=str(directory),source=str(f)) for r in json.loads(f.read_text()))
    if len(kernels)>1:raise ValueError('Host/guest kernels differ across cohorts')
    blocks=[];changes=[]
    for kind,rows in observations.items():
        unique(rows,kind)
        for name in spec['testbeds']:
            selected=[r for r in rows if r['testbed']==name]
            b=(placement.block_means if kind=='placement' else isolation.block_means)(selected)
            c=(placement.contrasts if kind=='placement' else isolation.contrasts)(b)
            blocks.extend(dict(r,family=kind,testbed=name) for r in b)
            changes.extend(dict(r,family=kind,testbed=name) for r in c)
        save_json(output/(kind+'-observations.json'),rows);placement.write_csv(output/(kind+'-observations.csv'),rows)
    for label,rows in [('block-means',blocks),('matched-contrasts',changes),('contrast-summary',paired_summary(changes)),('diagnostic-traces',traces)]:
        save_json(output/(label+'.json'),rows);placement.write_csv(output/(label+'.csv'),rows)
    missing=[]
    for b in range(1,4):
        for arch in AVAILABLE_ARCHITECTURES:
            for profile in ('baseline','optimized'):
                for scope in ('cross-host','same-host'):
                    for workload in ('rr','single','multi'):
                        found=[r for r in observations['placement'] if (r['block'],r['architecture'],r['profile'],r.get('scope','cross-host'),r['workload'])==(b,arch,profile,scope,workload)]
                        if len(found)<spec['samples']:missing.append(dict(block=b,architecture=arch,profile=profile,scope=scope,workload=workload,observations=len(found)))
    save_json(output/'missing-placement.json',missing);save_json(output/'sources.json',sources)
    (output/'report.md').write_text('# Distributed study aggregation\n\n'+('INTERIM: incomplete shards are excluded at the case level.\n\n' if partial else '')+
      f"Placement observations: {len(observations['placement'])}; isolation observations: {len(observations['isolation'])}.\n\n"+
      f'Missing placement cells: {len(missing)}. See missing-placement.json and sources.json.\n\n'+
      'Block means retain testbed identity. Contrast summaries equally weight matched block contrasts; raw samples and absolute rates are not pooled across testbeds. Source snapshots and repetition counts remain attached to each collection. Kernel diagnostic intervals remain separate from primary performance and are not additive.\n')
    return output/'report.md'

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('campaign',type=Path);p.add_argument('--output',type=Path,required=True);p.add_argument('--partial',action='store_true');a=p.parse_args()
    print(aggregate(a.campaign.resolve(),a.output.resolve(),a.partial))
if __name__=='__main__':main()
