#!/usr/bin/env python3
"""Build the paper's supporting evidence, tables and editable document locally."""

# Allow grouped scripts to be invoked directly as well as with python -m.
import sys as _sys
from pathlib import Path as _Path
if __package__ in (None, ""):
    _sys.path.insert(0, str(_Path(__file__).resolve().parents[2]))
import argparse
from collections import defaultdict
import csv
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import statistics as st
import sys

from experiments.analysis import aggregate as aggregate
from experiments.analysis import analyze_head_to_head as h2h
from experiments.analysis import analyze_host_latency as host_latency
from experiments.analysis import analyze_latency as paths
from experiments.analysis import analyze_study as analyze_study
from experiments.shared.common import ROOT, save_json
from experiments.paper.export_paper import Export, STUDIES, selected_step, write_csv

BASE = ROOT/'results'/STUDIES['baseline']
PAIRED = ROOT/'results/previous/latency-isolation-20261125T144819Z'
SCREEN = ROOT/'results/previous/host-latency-20261125T181639.324738Z'
TC = ROOT/'results/previous/bpf-integration-smoke-20261125T171045.529636Z'
TC_TRACE = ROOT/'results/previous/integrated-host-bpf-trace-20261125T175202.363427Z'


def describe(values, scale=1, digits=3):
    if not values:
        return '—'
    result = f'{st.mean(values)*scale:.{digits}f}'
    if len(values)>1:
        result += f' ± {st.stdev(values)*scale:.{digits}f}'
    return result


def change(first, second):
    return 100*(second/first-1)


def cost_per_work(rows, architecture, profile, workload):
    """Keep rebuilds equally weighted after computing invocation-level ratios."""
    grouped=defaultdict(list)
    for row in rows:
        if (row['architecture'],row['profile'],row['workload'])==(architecture,profile,workload):
            rate=row['rr_ops_s'] if workload=='rr' else row['four_gbps']/8
            grouped[row['block']].append(row['host_busy_cores']/rate*(1e6 if workload=='rr' else 1))
    return [st.mean(grouped[block]) for block in sorted(grouped)]


def markdown(headers, rows):
    def cell(value):
        return str(value).replace('|', '\\|').replace('\n', ' ')
    return '\n'.join(['| '+' | '.join(headers)+' |', '| '+' | '.join('---' for _ in headers)+' |']+
                     ['| '+' | '.join(cell(v) for v in row)+' |' for row in rows])


class Tables:
    def __init__(self, output):
        self.output = output
        self.items = {}
        (output/'tables').mkdir()

    def add(self, key, title, headers, rows, note, sources):
        if key in self.items:
            raise ValueError('Duplicate table identity')
        if any(len(row)!=len(headers) for row in rows):
            raise ValueError('Table row/header mismatch: '+key)
        if any(h in ('Single Stream', 'Four Stream') for h in headers):
            note += ' Single Stream and Four Stream report Gb/s; Four Stream is aggregate throughput.'
        body = markdown(headers, rows)
        text = f'### {key}. {title}\n\n{note}\n\n{body}\n'
        self.items[key] = dict(title=title, headers=headers, rows=rows, note=note, sources=sources,
                               markdown=text)
        with (self.output/'tables'/(key+'.csv')).open('w', newline='') as stream:
            writer=csv.writer(stream); writer.writerow(headers); writer.writerows(rows)
        (self.output/'tables'/(key+'.md')).write_text(text)
        return text


class Data:
    def __init__(self):
        self.state=json.loads((BASE/'collection.json').read_text())
        self.cache={}
        self.selections=[]
        self.observations=[]

    def attempt(self, name):
        step=selected_step(self.state,name)
        return BASE/step['attempts'][-1]['directory']

    def get(self,name):
        if name not in self.cache:
            work=self.attempt(name)
            info,rows,warnings=aggregate.load_attempt(work/'measurement')
            if info['metadata'].get('profile') or info['metadata'].get('instrumented'):
                raise ValueError('Instrumented attempt in ordinary results')
            perf=[r for r in rows if r['domain']=='performance']
            self.cache[name]=(info,perf,warnings)
            self.selections.append(dict(cohort='baseline',step=name,source=str(work.relative_to(ROOT))))
            self.observations.extend(dict(r,cohort='baseline',step=name) for r in perf)
        return self.cache[name]

    def vals(self,name,test,metric):
        return [r['value'] for r in self.get(name)[1] if r['test']==test and r['metric']==metric]

    def summary(self,name):
        return [describe(self.vals(name,test,metric),scale) for test,metric,scale in
                [('TCP_RR','mean',1),('TCP_RR','p99',1),('TCP_STREAM','throughput',.001),
                 ('TCP_STREAM_MULTI','throughput',.001)]]

    def diagnostic(self,name):
        info,rows,_=self.get(name)
        work=self.attempt(name)/'measurement'
        metrics=defaultdict(list)
        for row in rows:metrics[(row['test'],row['metric'])].append(row['value'])
        phases=[(phase,json.loads((work/phase['directory']/'summary.json').read_text()),work/phase['directory'])
                for phase in info['metadata']['phases']]
        return analyze_study.diagnose(dict(phases=phases,metrics=metrics))[0]



def consolidated_performance(data, historical_blocks):
    """Keep collection identity and SD scope when displaying attachments together."""
    metrics=('mean_us','p99_us','single_gbps','four_gbps')
    headers=['Architecture','Profile','Collection / repetitions','Mean RR µs','P99 RR µs','Single Stream','Four Stream','RR CPU host / guest','Four Stream CPU host / guest']
    def cpu_cells(items):
        cells=[]
        for workload in ('rr','multi'):
            selected=[r for r in items if r['workload']==workload]
            if len(selected)!=1:
                cells.append('—');continue
            r=selected[0]
            cells.append(' / '.join(f"{r[k]:.3f}" if k in r else '—' for k in ('host_busy_cores','guest_busy_cores')))
        return cells
    labels={'cilium-macvtap':'Cilium VXLAN/macvtap','cilium-bridge':'Cilium VXLAN/bridge',
            'host-vxlan':'Host VXLAN/bridge','host-vxlan-macvtap':'Host VXLAN/macvtap',
            'native-macvtap':'Native/macvtap'}
    rows=[]
    for r in h2h.summarize(historical_blocks):
        if r['workload']!='rr': continue
        matched=[x for x in h2h.summarize(historical_blocks) if (x['architecture'],x['profile'])==(r['architecture'],r['profile'])]
        values=[next(x for x in matched if m in x) for m in metrics]
        rows.append([labels[r['architecture']],r['profile'],'H: 3 rebuilds × 5',
                     *[f"{x[m]:.3f} ± {x[m+'_between_boot_sd']:.3f}" for m,x in zip(metrics,values)],*cpu_cells(matched)])
    _,observations=h2h.load(ROOT/'results/previous/new-trials-20261201/primary',partial=True)
    extension=h2h.block_means(observations)
    for arch in ('native-macvtap','host-vxlan','host-vxlan-macvtap'):
        for profile in ('baseline','optimized'):
            selected=[r for r in extension if r['architecture']==arch and r['profile']==profile]
            if len(selected)!=3 or any(r['block']!=1 or r['repetitions']!=5 for r in selected):
                raise ValueError('Expected complete block-1 extension condition')
            values=[next(x for x in selected if m in x) for m in metrics]
            rows.append([labels[arch],profile,'N: 1 rebuild × 5',
                         *[f"{x[m]:.3f} ± {x[m+'_within_boot_sd']:.3f}" for m,x in zip(metrics,values)],*cpu_cells(selected)])
    for label,step in [('Native/macvtap','direct-1450-baseline'),('Native/bridge','bridge-1450-baseline')]:
        info,_,_=data.get(step)
        workloads=[]
        for workload in ('rr','multi'):
            sums={'host_busy_cores':[],'guest_busy_cores':[]}
            phases=[phase for phase in info['metadata']['phases']
                    if phase['network']=='pod' and phase['test_type']==workload and phase['status']=='passed']
            for phase in phases:
                summary=json.loads((data.attempt(step)/'measurement'/phase['directory']/'summary.json').read_text())
                for prefix,key in [('hypervisor-','host_busy_cores'),('worker-','guest_busy_cores')]:
                    machines=[v for k,v in summary.items() if k.startswith(prefix)]
                    if len(machines)==2 and all(v.get('observed_active_seconds',0)>0 for v in machines):
                        sums[key].append(sum(v['busy_core_seconds']/v['observed_active_seconds'] for v in machines))
            workloads.append(dict(workload=workload,**{k:st.mean(v) for k,v in sums.items() if len(v)==5}))
        rows.append([label,'baseline','A2: 5 invocations',*data.summary(step),*cpu_cells(workloads)])
    rows.append(['Native/bridge','optimized','Not measured','—','—','—','—','—','—'])
    note=('All rows use Pod MTU 1450 and physical MTU 1500. H [E5]: three independent rebuilds; '
          'mean ± SD of rebuild means, 15 invocations/workload. N [E8]: one completed block; '
          'mean ± within-setup invocation SD, five invocations/workload. A2 [E1]: earlier baseline '
          'collection; mean ± invocation SD, five invocations/workload. These cohorts are not pooled '
          'or fully matched across collections. Native/macvtap guest MTU is 1500; native/bridge '
          'guest MTU is 1450. Host macvtap attaches to the host VXLAN device, whereas native and '
          'Cilium macvtap attach to the physical NIC. P99 averages invocation P99s. Optimized '
          'native/bridge was not measured. T27 repeats only the N subset for the later analysis; '
          'it is not additional evidence. CPU columns report mean busy-core equivalents as host / guest, '
          'each summed across the two endpoint machines in its role. One busy core equals 100% of one logical CPU; '
          'these are not whole-machine percentages. H CPU means weight rebuild means equally; N and A2 average '
          'invocations. Each machine uses its own observed active CPU window. Host values already include guest '
          'execution and must not be added to guest values. CPU values include background and monitoring work '
          'and are not isolated VXLAN cost. CPU columns show means only; the performance columns retain their stated SDs.')
    return headers,rows,note


def build_tables(output):
    t=Tables(output);d=Data()
    baseline_names=[('native','native-baseline'),('direct-1450','direct-1450-baseline'),
       ('bridge-1450','bridge-1450-baseline'),('vm-local','vm-local-baseline'),('vxlan','vxlan-baseline'),
       ('vm-vxlan-1450','vm-vxlan-1450-baseline'),('host-vxlan-1450','host-1450-final-baseline'),
       ('vm-vxlan','vm-vxlan-baseline'),('host-vxlan','host-vxlan-baseline')]
    t.add('T01','Experiment blocks and units of replication',
       ['Block','Question','Conditions','Replication'],[
       ['A2 native','Reduced Pod MTU without tunneling','native vs direct-1450','5 × 30 s per workload/configuration'],
       ['A2 placement','Cilium vs custom guest vs host VXLAN','Inner 1450, physical 1500; baseline settings','5 × 30 s per workload/configuration'],
       ['F paired paths','Complete tunnel-path latency cost','Same VM boots and attachments; route/uplink toggle','5 pairs per custom mode'],
       ['E queues/affinity','Backend parallelism and placement','Intervention and reversal; default idle','Typically 3/5/3 observations; see T08–T09'],
       ['B2/C forwarding/idle','Guest forwarding and host wake-up policy','4 profiles; default/10 µs','5 same-profile idle-policy pairs'],
       ['D throughput','Throughput under forwarding profiles','3 profiles; default idle, one queue','5 × 30 s per workload/profile'],
       ['H combined package','Final architecture/profile comparison','3 architectures × 2 profiles','3 rebuilds × 5 repetitions × 3 workloads'],
       ['Diagnostic traces','Executed stages and instrumentation effects','Separate instrumented cases','Not primary performance repetitions']],
       'Repeated invocations within a boot are not independent rebuilds. Keep these blocks separate.', ['E1','E2','E3','E4','E5'])
    t.add('T02','Architecture and MTU definitions',
       ['Mode','Tunnel location','VM attachment','Pod MTU','Guest MTU','Physical MTU'],[
       ['native','None','macvtap',1500,1500,1500],['direct-1450','None','macvtap',1450,1500,1500],
       ['bridge-1450','None','TAP/Linux bridge',1450,1450,1500],
       ['vxlan','Guest: Cilium/Linux VXLAN','macvtap',1450,1500,1500],
       ['vm-vxlan-1450','Guest: custom Linux VXLAN','macvtap',1450,1500,1500],
       ['host-vxlan-1450','Hypervisor: Linux VXLAN','TAP/Linux bridge',1450,1450,1500],
       ['vm-vxlan','Guest: custom Linux VXLAN','macvtap',1500,1550,1550],
       ['host-vxlan','Hypervisor: Linux VXLAN','TAP/Linux bridge',1500,1500,1550],
       ['Cilium/bridge (H)','Guest: Cilium/Linux VXLAN','TAP/Linux bridge',1450,1500,1500]],
       'All tunnel implementations use kernel VXLAN. Custom tunnels use UDP 4789/VNI 740; Cilium uses UDP 8472. '
       'The no-tunnel bridge control changes guest MTU and attachment as well as removing the host tunnel.', ['E1','E5'])
    t.add('T03','All baseline performance observations summarized by mode',
       ['Mode','Mean RR µs','P99 RR µs','Single Stream','Four Stream','n/workload'],
       [[mode,*d.summary(name),5] for mode,name in baseline_names],
       'A2: mean ± sample SD over five 30-second invocations, except vm-local uses a different same-host endpoint pair '
       'and host-network traffic. P99 is the average of invocation P99s. No pooling with final H results.', ['E1'])
    before='native-baseline';after='direct-1450-baseline'
    metrics=[('Mean RR','TCP_RR','mean',1,'µs'),('P99 RR','TCP_RR','p99',1,'µs'),
             ('Single Stream','TCP_STREAM','throughput',.001,'Gb/s'),('Four Stream','TCP_STREAM_MULTI','throughput',.001,'Gb/s')]
    t.add('T04','Native MTU contrast', ['Metric','Pod MTU 1500','Pod MTU 1450','Change %','Unit'],
       [[label,describe(d.vals(before,test,metric),scale),describe(d.vals(after,test,metric),scale),
         f'{change(st.mean(d.vals(before,test,metric)),st.mean(d.vals(after,test,metric))):+.2f}',unit]
         for label,test,metric,scale,unit in metrics],
       'Percentage changes are ratios of condition means. Native latency varies substantially; this block does not isolate '
       'a precise latency effect or prove a physical-link bottleneck.', ['E1'])
    matched=[('Cilium guest tunnel','vxlan-baseline'),('Custom guest tunnel','vm-vxlan-1450-baseline'),
             ('Custom host tunnel','host-1450-final-baseline')]
    t.add('T05','Matched MTU VXLAN placement', ['Architecture','Mean RR µs','P99 RR µs','Single Stream','Four Stream'],
       [[label,*d.summary(name)] for label,name in matched],
       'A2 baseline profiles, one queue, original vhost masks, default idle; n=5 per workload. '
       'These compare complete deployment paths, including different attachments.', ['E1'])
    ps=json.loads((PAIRED/'collection.json').read_text())
    trials,traces=paths.load(PAIRED,ps)
    differences=paths.paired_differences(trials);interactions=paths.idle_interactions(trials)
    ordinary=[r for r in trials if not r['trace'] and r['pair'] is not None]
    rows=[]
    for mode in ('vm-vxlan-1450','host-vxlan-1450'):
        extra=[r['extra_mean_us'] for r in differences if r['mode']==mode]
        rows.append([mode,len(extra),describe([r['mean_us'] for r in ordinary if r['mode']==mode and r['condition']=='bypass']),
                     describe([r['mean_us'] for r in ordinary if r['mode']==mode and r['condition']=='tunnel']),
                     describe(extra),f'{min(extra):.3f}–{max(extra):.3f}'])
    t.add('T06','Paired complete tunnel-path latency cost',
       ['Mode','Pairs','Bypass RR µs','Tunnel RR µs','Paired extra µs','Extra range µs'], rows,
       'Same boots/attachments within each custom mode; balanced order; 30 s per untraced observation. '
       'Extra is tunnel minus bypass per pair. It includes scheduling, batching and forwarding effects, not only header construction.', ['E2'])
    index={(r['mode'],r['pair'],r['condition']):r for r in ordinary}
    t.add('T07','Individual paired tunnel observations',
       ['Mode','Pair','Bypass RR µs','Tunnel RR µs','Extra RR µs','Extra invocation P99 µs'],
       [[r['mode'],r['pair'],f"{index[(r['mode'],r['pair'],'bypass')]['mean_us']:.3f}",
         f"{index[(r['mode'],r['pair'],'tunnel')]['mean_us']:.3f}",f"{r['extra_mean_us']:.3f}",
         f"{r['extra_sample_p99_us']:.3f}"] for r in differences],
       'All ten mean-latency penalties are positive. P99 differences compare invocation quantiles; they are not '
       'a percentile of per-packet paired differences.', ['E2'])
    qnames=[('Host: one queue','host-1450-baseline'),('Host: two queues','host-1450-two-queues'),
            ('Host: restored one','host-1450-restored'),('Cilium: one queue','vxlan-one-queue-control'),
            ('Cilium: two queues','vxlan-two-queue-control'),('Cilium: restored one','vxlan-restored-queue-control'),
            ('Guest: one queue','vm-vxlan-1450-one-queue-control'),('Guest: two queues','vm-vxlan-1450-two-queue-control'),
            ('Guest: restored one','vm-vxlan-1450-restored-queue-control')]
    t.add('T08','Queue intervention and reversal', ['Condition','n four-stream','Four Stream','Single Stream'],
       [[label,len(d.vals(name,'TCP_STREAM_MULTI','throughput')),
         describe(d.vals(name,'TCP_STREAM_MULTI','throughput'),.001),
         describe(d.vals(name,'TCP_STREAM','throughput'),.001)] for label,name in qnames],
       'Default idle and old forwarding profiles. Missing single-stream controls are shown as —. '
       'Queue effect is +39.6% host, +12.5% guest, approximately +1% Cilium in their respective blocks.', ['E1'])
    anames=[('Before pinning','host-1450-two-queues-repeat'),('Pinned','host-1450-pinned'),('Restored masks','host-1450-unpinned')]
    diag={name:d.diagnostic(name) for _,name in qnames+anames}
    t.add('T09','Host vhost affinity intervention at two queues',
       ['Condition','n','Four Stream','Host CPU s/GB','Sender retrans/1000 OutSegs'],
       [[label,len(d.vals(name,'TCP_STREAM_MULTI','throughput')),describe(d.vals(name,'TCP_STREAM_MULTI','throughput'),.001),
         describe(diag[name].get('estimated_host_cpu_seconds_per_GB',[])),
         describe(diag[name].get('worker-1/retrans_per_1000_outsegs',[]))] for label,name in anames],
       'Mean ± invocation SD; three/five/three observations. Host CPU cost uses both physical hosts and already includes '
       'guest execution; it is not isolated VXLAN CPU time or energy. Affinity gain ≈13.5%.', ['E1'])
    t.add('T10','Queue diagnostics and resource tradeoffs',
       ['Condition','Host CPU s/GB','Sender vhost % one CPU','Sender retrans/1000 OutSegs','Receiver active RX queues'],
       [[label,describe(diag[name].get('estimated_host_cpu_seconds_per_GB',[])),
         describe(diag[name].get('hypervisor-node1/busiest_vhost_cpu',[])),
         describe(diag[name].get('worker-1/retrans_per_1000_outsegs',[])),
         describe(diag[name].get('worker-2/rx_active_queues',[]))] for label,name in qnames],
       'Four-stream diagnostic windows. Per-invocation busiest vhost task can change identity. '
       'Retransmission ratios use Pod-namespace TCP counters; they are not physical-packet loss percentages. '
       'Active RX queues are observed traffic distribution, not just configured capacity.', ['E1'])
    ls,lrows=host_latency.load(ROOT/'results'/STUDIES['latency'])
    stats=host_latency.summarize(lrows)
    modes=['host-vxlan-routing-legacy-1450','host-vxlan-routing-bpf-1450','vm-vxlan-bpf-1450','vxlan']
    def lat(mode,policy):return next(r for r in stats if r['mode']==mode and r['policy']==policy)
    t.add('T11','Guest forwarding and paired idle-policy conditions',
       ['Profile','Default RR µs','10µs RR µs','Mean change %','Default P99 µs','10µs P99 µs'],
       [[mode,f"{lat(mode,'default')['mean_us']:.3f} ± {lat(mode,'default')['mean_us_sd']:.3f}",
         f"{lat(mode,'10us')['mean_us']:.3f} ± {lat(mode,'10us')['mean_us_sd']:.3f}",
         f"{change(lat(mode,'default')['mean_us'],lat(mode,'10us')['mean_us']):+.2f}",
         f"{lat(mode,'default')['p99_us']:.3f}",f"{lat(mode,'10us')['p99_us']:.3f}"] for mode in modes],
       'B2/C: five 30 s observations per policy/profile. Idle conditions are paired within a profile/boot; '
       'different forwarding profiles use separate setups. Both host profiles share BPF service/masquerade prerequisites. '
       'Cilium reference retains its original forwarding profile. P99 columns average invocation P99 values.', ['E3'])
    li={(r['mode'],r['pair'],r['policy']):r for r in lrows}
    t.add('T12','Individual paired idle-policy latency changes',
       ['Profile','Pair','Default RR µs','10µs RR µs','Difference µs','Change %'],
       [[mode,pair,f"{li[(mode,pair,'default')]['mean_us']:.3f}",f"{li[(mode,pair,'10us')]['mean_us']:.3f}",
         f"{li[(mode,pair,'10us')]['mean_us']-li[(mode,pair,'default')]['mean_us']:.3f}",
         f"{change(li[(mode,pair,'default')]['mean_us'],li[(mode,pair,'10us')]['mean_us']):+.2f}"]
        for mode in modes for pair in range(1,6)],
       'Pair identity is retained. Difference = constrained minus default. These observations must not be pooled '
       'with the independent three-pair screening or path×idle block.', ['E3'])
    ts,trows=host_latency.load(ROOT/'results'/STUDIES['throughput']);tstats=host_latency.summarize(trows)
    t.add('T13','Default-idle forwarding-profile throughput', ['Profile','Single Stream','Four Stream','n/workload'],
       [[mode,describe([r['throughput'] for r in trows if r['mode']==mode and r['workload']=='single'],.001),
         describe([r['throughput'] for r in trows if r['mode']==mode and r['workload']=='multi'],.001),5]
        for mode in ['host-vxlan-routing-bpf-1450','vm-vxlan-bpf-1450','vxlan']],
       'D: separate five-invocation throughput collection; one queue, broad masks and default idle. '
       'No fresh matched-prerequisite legacy throughput control. Do not combine with T11 idle-constrained RR as one configuration.', ['E4'])
    hs,hrows=h2h.load(ROOT/'results'/STUDIES['combined']);blocks=h2h.block_means(hrows);summ=h2h.summarize(blocks)
    archs=['cilium-macvtap','cilium-bridge','host-vxlan']
    def hentry(a,p,m):return next(r for r in summ if r['architecture']==a and r['profile']==p and m in r)
    hm=['mean_us','p99_us','single_gbps','four_gbps']
    attachment_headers,attachment_rows,attachment_note=consolidated_performance(d,blocks)
    t.add('T14','Consolidated attachment and native performance',attachment_headers,
          attachment_rows,attachment_note,['E1','E5','E8'])
    comparisons=[(a+' package',(a,'baseline'),(a,'optimized')) for a in archs]
    for p in ['baseline','optimized']:
        comparisons += [(p+' bridge vs macvtap',('cilium-macvtap',p),('cilium-bridge',p)),
                        (p+' host vs Cilium bridge',('cilium-bridge',p),('host-vxlan',p)),
                        (p+' host vs Cilium macvtap',('cilium-macvtap',p),('host-vxlan',p))]
    t.add('T15','Final package and architecture contrasts', ['Comparison','Mean RR %','P99 %','Single %','Four %'],
       [[label,*[f'{change(hentry(*first,m)[m],hentry(*second,m)[m]):+.2f}' for m in hm]]
        for label,first,second in comparisons],
       'Ratios of equally weighted rebuild means, not averages of per-block percentage changes. '
       'Negative latency and positive throughput changes favor the named treatment.', ['E5'])
    t.add('T16','Final host and guest CPU activity',
       ['Architecture','Profile','RR host cores','RR guest cores','Four host cores','Four guest cores'],
       [[a,p,*[f'{hentry(a,p,m)[key]:.3f}' for m,key in
               [('mean_us','host_busy_cores'),('mean_us','guest_busy_cores'),
                ('four_gbps','host_busy_cores'),('four_gbps','guest_busy_cores')]]]
        for a in archs for p in ['baseline','optimized']],
       'Each role sums its two machines during active windows and averages rebuild means. Host totals include VM execution; '
       'host and guest columns must not be added together.', ['E5'])
    t.add('T17','Final CPU cost per unit of application work',
       ['Architecture','Profile','Host CPU µs/transaction','Host CPU s/application GB'],
       [[a,p,describe(cost_per_work(hrows,a,p,'rr')),describe(cost_per_work(hrows,a,p,'multi'))] for a in archs for p in ['baseline','optimized']],
       'NEW derived summary of existing H observations: compute the ratio within each invocation, average within each '
       'rebuild, then summarize three rebuild means. RR and four-stream throughput are separate workloads. '
       'These are whole-host proxies, not exclusive networking cost or energy.', ['E5'])
    t.add('T18','Final independent rebuild means', ['Block','Architecture','Profile','Mean RR µs','Single Stream','Four Stream'],
       [[b,a,p,*[f"{next(r[m] for r in blocks if r['block']==b and r['architecture']==a and r['profile']==p and m in r):.3f}"
                 for m in ['mean_us','single_gbps','four_gbps']]]
        for b in [1,2,3] for a in archs for p in ['baseline','optimized']],
       'Each value averages five invocations in that configuration/boot. These are the independent units behind T14.', ['E5'])
    t.add('T19','Path and physical-idle interaction',
       ['Round','Default bypass µs','Default tunnel µs','10µs bypass µs','10µs tunnel µs','Penalty reduction µs'],
       [[r['pair'],*[f'{r[k]:.3f}' for k in ['default_bypass_us','default_tunnel_us','constrained_bypass_us',
           'constrained_tunnel_us','interaction_us']]] for r in interactions],
       'Separate exploratory three-round host block with unchanged VM boots/attachments/queues/masks. '
       'Penalty reduction = (default tunnel − default bypass) − (10µs tunnel − 10µs bypass). '
       'It is positive in all rounds; mean ± SD = '+describe([r['interaction_us'] for r in interactions])+' µs.', ['E2'])
    selected_traces=[r for r in traces if r['family']=='function' and r['count']>0 and
       (r['stage'].startswith('vxlan_build_skb') or r['stage'] in ['handle_tx','ip_forward','udp_tunnel_xmit_skb','vxlan_xmit'])]
    t.add('T20','Selected instrumented kernel stages', ['Mode/path','Machine','Function','Calls','Mean µs','P99 bin upper µs'],
       [[r['mode']+'/'+r['condition'],r['target'],r['stage'],r['count'],f"{r['mean_us']:.3f}",
         '—' if r['p99_bin_upper_us'] is None else f"{r['p99_bin_upper_us']:.3f}"] for r in selected_traces],
       'Diagnostic-only inclusive wall times under probes; overlapping durations cannot be added. '
       'P99 is an upper histogram-bin boundary. Full trace rows, including no-hit probes and kernel versions, are in kernel-timings-all.csv. '
       'No-hit is not proof of no work outside the probe scope.', ['E2'])
    pert=[]
    for mode,cond in [('host-vxlan-1450','bypass'),('host-vxlan-1450','tunnel'),('vm-vxlan-1450','bypass'),('vm-vxlan-1450','tunnel'),('vxlan','reference')]:
        normal=[r['mean_us'] for r in trials if r['mode']==mode and r['condition']==cond and not r['trace'] and r.get('idle_pair') is None]
        instrumented=[r['mean_us'] for r in trials if r['mode']==mode and r['condition']==cond and r['trace']]
        pert.append([mode,cond,describe(normal),describe(instrumented),f'{change(st.mean(normal),st.mean(instrumented)):+.2f}'])
    t.add('T21','Tracer perturbation', ['Mode','Path','Untraced RR µs','Instrumented-run RR µs','Change %'],pert,
       'Single diagnostic run per mode/path. About 15 s of each 30 s invocation was traced, so whole-run means dilute '
       'the tracing-window effect. Separate ordinary-run variability also contributes. These runs never enter primary means.', ['E2'])
    forwarding=[]
    lr=ROOT/'results'/STUDIES['latency']
    for s in ls['plan']:
        if s.get('kind')!='trace':continue
        work=lr/s['attempts'][-1]['directory']
        with (work/'kernel-observations.csv').open() as f:
            rows=list(csv.DictReader(f))
        for target in ['worker-1','worker-2','hypervisor-node1','hypervisor-node2']:
            for function in ['ip_forward','vxlan_xmit','br_forward']:
                found=[r for r in rows if r.get('target')==target and r.get('stage')==function]
                if found:
                    forwarding.append([s['mode'],target,function,sum(int(r['count']) for r in found)])
    t.add('T22','Forwarding-profile execution checks', ['Profile','Machine','Function','Selected calls'],forwarding,
       'Separate B2 trace windows; counts depend on workload activity and probe filters. Zero guest ip_forward hits '
       'under the BPF profile support the intended path change; host VXLAN/bridge calls remain. '
       'Do not compare raw call totals as equal-rate overhead measurements.', ['E3'])
    _,screen_rows=host_latency.load(SCREEN)
    t.add('T23','Original-profile idle screening', ['Policy','n','Mean RR µs','P99 RR µs','Host busy cores'],
       [[p,len([r for r in screen_rows if r['policy']==p]),
         describe([r['mean_us'] for r in screen_rows if r['policy']==p]),
         describe([r['p99_us'] for r in screen_rows if r['policy']==p]),
         describe([r['host_busy_cores'] for r in screen_rows if r['policy']==p])] for p in ['default','10us']],
       'Independent three-pair, 20 s screening on original host VXLAN without the BPF forwarding prerequisite change. '
       'Keep separate from the five-pair B2/C conditions.', ['E6'])
    smoke=[]
    for mode in ['host-vxlan-bpf-pass-1450','host-vxlan-bpf-1450']:
        info,rows,_=aggregate.load_attempt(TC/mode)
        vals={r['metric']:r['value'] for r in rows if r['domain']=='performance' and r['test']=='TCP_RR'}
        smoke.append([mode,1,info['metadata']['duration_seconds'],f"{vals['mean']:.3f}",f"{vals['p99']:.3f}"])
    t.add('T24','Custom hypervisor TC shortcut correctness observations',
       ['Condition','n','Duration s','Mean RR µs','P99 RR µs'],smoke,
       'Correctness-only single short runs. Both conditions do exact-flow lookup; one passes through the bridge '
       'and the other redirects TAP↔VXLAN. They do not establish a repeatable speedup. Linux VXLAN remains active.', ['E7'])
    t.add('T25','Baseline latency distribution summaries',
       ['Mode','Mean of minima µs','P50 µs','P90 µs','P99 µs','Mean of maxima µs'],
       [[mode,*[describe(d.vals(name,'TCP_RR',m)) for m in ['min','p50','p90','p99','max']]] for mode,name in baseline_names],
       'Each cell averages five invocation statistics (± their SD). Min/max are averages of invocation extrema, '
       'not global dataset extrema; quantiles are not pooled transaction quantiles.', ['E1'])
    t.add('T26','Coverage and remaining gaps', ['Question','Recorded coverage','Permitted conclusion'],[
       ['Optimized tunnel-free native','Implementation only; no live collection','No optimized ceiling estimate'],
       ['Custom guest VXLAN with full package','Queues and BPF/idle components; no matched full package','No final optimized host-vs-custom-guest ranking'],
       ['Host VXLAN over macvtap','Implemented locally; not live validated or measured','Bridge is an architecture choice, not a demonstrated necessity'],
       ['Kernel bypass','No DPDK/AF_XDP datapath','All measured tunnels use kernel VXLAN'],
       ['Idle-tuned throughput','Measured in H combined package only','Older C idle-only blocks do not measure throughput'],
       ['RR with queues/affinity','Measured in H combined package only','Older E does not isolate their latency effect'],
       ['Latency during saturation','Separate RR and throughput workloads','No concurrent-load tail-latency claim'],
       ['Energy','No power measurements','CPU-time proxies are not energy savings'],
       ['Scale and resilience','Fixed worker pair and hardware','No tenant/VM scaling, contention, migration or failure-recovery result']],
       'Later H measurements fill the combined-package gap for its three architectures. Older reports describing '
       'missing combinations remain historical; they do not negate the completed H study.', ['E1','E2','E3','E4','E5'])
    write_csv(output/'tables'/'baseline-performance-observations.csv',d.observations)
    write_csv(output/'tables'/'paired-trials-all.csv',trials)
    write_csv(output/'tables'/'paired-differences.csv',differences)
    write_csv(output/'tables'/'idle-interactions.csv',interactions)
    write_csv(output/'tables'/'kernel-timings-all.csv',traces)
    write_csv(output/'tables'/'forwarding-idle-observations.csv',lrows)
    write_csv(output/'tables'/'forwarding-throughput-observations.csv',trows)
    write_csv(output/'tables'/'combined-observations.csv',hrows)
    write_csv(output/'tables'/'combined-block-means.csv',blocks)
    save_json(output/'table-index.json',{k:{a:v for a,v in value.items() if a!='markdown'} for k,value in t.items.items()})
    save_json(output/'numeric-selection.json',d.selections)
    return t


def copy_support(output):
    exporter=Export(output)
    dest=output/'supporting-evidence'
    sources=[]
    for label,source,role in [('paired-paths',PAIRED,'paired performance plus separate diagnostics'),
          ('original-idle-screening',SCREEN,'independent screening'),('tc-shortcut-smoke',TC,'correctness only'),
          ('tc-shortcut-trace',TC_TRACE,'diagnostic only')]:
        exporter.copy(source,dest/label)
        sources.append(dict(source=str(source.relative_to(ROOT)),copy=str((dest/label).relative_to(output)),role=role))
    state=json.loads((BASE/'collection.json').read_text())
    for name in ['bridge-1450-baseline','vm-local-baseline','vm-vxlan-baseline','host-vxlan-baseline']:
        step=selected_step(state,name);source=BASE/step['attempts'][-1]['directory']
        exporter.copy(source,dest/'additional-baselines'/source.name)
        sources.append(dict(source=str(source.relative_to(ROOT)),copy=str((dest/'additional-baselines'/source.name).relative_to(output)),role='baseline performance',step=step))
    lr=ROOT/'results'/STUDIES['latency'];state=json.loads((lr/'collection.json').read_text())
    exporter.copy(lr/'collection.json',dest/'forwarding-traces'/'original-collection.json')
    for step in state['plan']:
        if step.get('kind')=='trace':
            if step['status']!='passed' or step['attempts'][-1]['status']!='passed':raise ValueError('Trace failed')
            source=lr/step['attempts'][-1]['directory']
            exporter.copy(source,dest/'forwarding-traces'/source.name)
            sources.append(dict(source=str(source.relative_to(ROOT)),copy=str((dest/'forwarding-traces'/source.name).relative_to(output)),role='diagnostic only',step=step))
    exporter.copy(BASE/'analysis/evidence.json',dest/'baseline-diagnostic-evidence.json')
    exporter.copy(BASE/'collection.json',dest/'additional-baselines'/'original-collection.json')
    for label,source in [('native-mtu',ROOT/'results/previous/paper-evidence-20261201/01-native-mtu/analysis/native-mtu.png'),
          ('baseline-modes',BASE/'analysis/mode-overview.png'),('paired-tunnel-cost',PAIRED/'analysis/paired-difference.png'),
          ('affinity',BASE/'analysis/affinity-overview.png'),
          ('combined',ROOT/'results'/STUDIES['combined']/'analysis-primary/head-to-head.png')]:
        exporter.copy(source,output/'figures'/(label+'.png'))
    exporter.copy(Path(__file__).resolve(),output/'provenance/build_paper.py')
    exporter.copy(ROOT/'experiments/paper/paper_document.py',output/'provenance/paper_document.py')
    save_json(output/'supporting-selection.json',sources)
    save_json(output/'supporting-files.json',exporter.files)
    return exporter


def rebase(text,source_parent,dest_parent,figure_map):
    def replace(match):
        target=match.group(2)
        if '://' in target or target.startswith('#'):return match.group(0)
        path,sep,fragment=target.partition('#')
        original=(source_parent/path).resolve()
        mapped=figure_map.get(original,original)
        return match.group(1)+'('+os.path.relpath(mapped,dest_parent)+(sep+fragment if sep else '')+')'
    return re.sub(r'(!?\[[^\]]*\])\(([^)]+)\)',replace,text)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=ROOT/'results/previous/paper-evidence-20261201/paper-draft')
    parser.add_argument('--manuscript',type=Path,default=ROOT/'docs/paper-draft.md')
    args=parser.parse_args();output=args.output.resolve();source=args.manuscript.resolve()
    if output.exists():raise ValueError('Output must be new; preserve earlier drafts')
    if not output.is_relative_to(ROOT/'results'):raise ValueError('Keep copied evidence in ignored results/')
    text=source.read_text()
    output.mkdir(parents=True)
    save_json(output/'build.json',dict(status='building',created_utc=datetime.now(timezone.utc).isoformat(),no_remote_operations=True))
    print('Building tables from original measurements',flush=True)
    tables=build_tables(output)
    print('Copying supporting raw evidence and verifying SHA-256',flush=True)
    exporter=copy_support(output)
    for key,item in tables.items.items():
        marker=r'<!-- table '+key+r' begin -->.*?<!-- table '+key+r' end -->'
        replacement='<!-- table '+key+' begin -->\n\n'+item['markdown']+'\n<!-- table '+key+' end -->'
        text=re.sub(marker,lambda _:replacement,text,flags=re.S)
    if re.search(r'<!-- table T\d+ begin -->\s*<!-- table T\d+ end -->',text):raise ValueError('Unfilled table')
    source.write_text(text)
    figure_map={}
    for name in ['native-mtu','baseline-modes','paired-tunnel-cost','affinity','combined']:
        # The manuscript's figure links point to this generated artifact folder.
        figure_map[(source.parent/('../results/previous/paper-evidence-20261201/paper-draft/figures/'+name+'.png')).resolve()]=output/'figures'/(name+'.png')
    portable=rebase(text,source.parent,output,figure_map)
    (output/'paper-draft.md').write_text(portable)
    appendix=['# Data appendix for the VXLAN placement paper','',
       'All numbers derive from saved measurements. Original cohorts, pair identities and rebuilds remain separate. '
       'SD describes the stated replication unit. Instrumented diagnostics and correctness smokes are labeled explicitly.','']
    for key,item in tables.items.items():
        appendix.extend([item['markdown'],'Sources: '+', '.join(item['sources'])+'. '+
                         '[CSV](tables/'+key+'.csv) · [Table](tables/'+key+'.md)',''])
    appendix.extend(['## Source map','',
       'E1: monitored baseline/queue study; E2: paired path and diagnostic study; '
       'E3: forwarding/idle study; E4: default-idle forwarding throughput; '
       'E5: final three-rebuild study; E6: original idle screening; E7: TC correctness smoke/trace. '
       'See the manuscript references, numeric-selection.json and supporting-selection.json for exact paths.', '',
       'Raw observations and full kernel timing records are in tables/*.csv. '
       'A missing cell is unmeasured, not zero. Never add inclusive kernel timings or host+guest CPU totals.'])
    (output/'data-appendix.md').write_text('\n'.join(appendix)+'\n')
    from experiments.paper.paper_document import write_docx
    write_docx(output/'paper-draft.md',output/'paper-draft.docx')
    write_docx(output/'data-appendix.md',output/'data-appendix.docx')
    save_json(output/'build.json',dict(status='passed',created_utc=datetime.now(timezone.utc).isoformat(),
       no_remote_operations=True,tables=len(tables.items),copied_files=len(exporter.files),
       copied_bytes=sum(f['bytes'] for f in exporter.files),verification='Every supporting copy SHA-256 matched its source',
       manuscript=str(source.relative_to(ROOT)),replication='Invocation and rebuild identities retained; no studies pooled'))
    (output/'README.md').write_text('# Draft paper and supporting data\n\n'
       '[Paper prose](paper-draft.md) · [Editable Word draft](paper-draft.docx)\n\n'
       '[Complete data appendix](data-appendix.md) · [Editable Word appendix](data-appendix.docx)\n\n'
       'The draft follows native MTU, VXLAN placement and architecture optimization, followed by discussion and limitations. '
       'The appendix contains all 26 tables, including diagnostic and correctness results that do not belong in primary means.\n\n'
       'Table CSV/Markdown and sample-level exports: tables/. Additional raw data: supporting-evidence/. '
       'Original selections: numeric-selection.json and supporting-selection.json. '
       'Copied-file hashes: supporting-files.json. Earlier main evidence remains in the parent folder. '
       'No live experiments were performed.\n')
    print('Completed: '+str(output),flush=True)


if __name__=='__main__':main()
