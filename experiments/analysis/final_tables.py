"""Small offline exporters for the final paper's physical and intervention tables."""
from collections import defaultdict
import csv
import statistics
from experiments.shared.common import save_json


def emit(output,name,title,headers,rows,note):
    def fmt(value):
        if value is None:return '—'
        if isinstance(value,float):return f'{value:.3f}'
        return str(value).replace('|','\\|')
    text='### '+title+'\n\n'+note+'\n\n'
    text+='| '+' | '.join(headers)+' |\n| '+' | '.join('---' for _ in headers)+' |\n'
    text+='\n'.join('| '+' | '.join(fmt(v) for v in row)+' |' for row in rows)+'\n'
    (output/(name+'.md')).write_text(text)
    with (output/(name+'.csv')).open('w',newline='') as stream:
        writer=csv.writer(stream);writer.writerow(headers);writer.writerows(rows)
    save_json(output/(name+'.json'),dict(note=note,headers=headers,rows=rows))
    return text


def physical(output,summary):
    headers=['Client','Server','Idle µs','Measurement blocks','Mean RR µs','P99 RR µs','RR transactions/s']
    rows=[[r[k] for k in ('client','server','cpu_latency_us','measurement_blocks','mean_us','p99_us','rr_ops_s')] for r in summary]
    return emit(output,'table-A','Table A. Physical-host RR and idle-policy reference',headers,rows,
                'Idle -1 means default. Equal-weight measurement-block means on unchanged host boots. '
                'P99 averages invocation P99s. SD and individual values remain in summary.csv / observations.csv. '
                'These periods are not independent host rebuilds or a precise hardware wake-up measurement.')


ISOLATION_NOTE=(
    '**Isolation boundary:** Queue count, vhost affinity and idle policy are single-setting contrasts '
    'within their recorded contexts. Guest forwarding is isolated only by prerequisite-matched legacy versus BPF. '
    '**Kube-proxy replacement and BPF masquerading are not individually isolated**; '
    'original versus full package changes several settings. '
    '**Only idle-policy pairs retain the same VM boots**; queue, affinity and forwarding comparisons use fresh setups. '
    'Native and VXLAN are analyzed separately. Focused results cover selected contexts; '
    'factorial results additionally cover every queue/affinity/idle combination. '
    'A conditional effect is not a universal independent benefit, and percentage gains must not be added.'
)


def isolation_details(comparison):
    details={
        'queues: two vs one':('Single-setting; conditional','1 → 2 queue pairs','Forwarding, affinity policy, idle policy','Fresh setups'),
        'affinity: pinned vs original':('Single-setting; conditional','Original → pinned vhost affinity','Queues, forwarding, idle policy','Fresh setups'),
        'idle: 10us vs default':('Single-setting; paired','Default → 10 µs idle policy','Same VM boots, queues, affinity, forwarding','Same boots within setup'),
        'forwarding: BPF vs prerequisite-matched legacy':('Prerequisite-matched single-setting','Legacy → BPF guest forwarding','Service/masquerade prerequisites, queues, affinity, idle policy','Fresh setups'),
        'return-to-baseline vs initial':('Drift/reversal control','Fresh repeat of baseline','Requested baseline settings','Fresh setups'),
        'combined package vs original baseline':('Bundled; not individually isolated','Queues, affinity, idle, service/masquerade prerequisites and forwarding','Datapath, endpoints, MTUs and VM resource allocation','Fresh setups'),
    }
    return details.get(comparison,('Unspecified','See reference/treatment context','Not specified','Not specified'))


def effect_evidence(comparison):
    proof='evidence-configuration.csv: '
    diagnostics='evidence-machines.csv / evidence-threads.csv / evidence-counters.csv: '
    if comparison.startswith('queues:'):
        return proof+'guest channels and live VirtIO/vhost queue audit',diagnostics+'per-core/vhost activity, exposed queue counters, Pod TCP and softnet'
    if comparison.startswith('affinity:'):
        return proof+'managed task masks and restoration',diagnostics+'thread CPU, sampled CPU placement/changes, available scheduler wait; separate Table E waits'
    if comparison.startswith('idle:'):
        return 'evidence-idle-policy.csv: requested/effective/restored policy; source idle-state records','Idle-state usage/residency in holder sources; separate Table E runnable/off-CPU/KVM observations'
    if comparison.startswith('forwarding:'):
        return proof+'Cilium routing/service/masquerade state and kube-proxy presence',diagnostics+'CPU/softirq/Pod TCP; separate Table E hooks and TX/RX path observations'
    return proof+'configuration, path and restoration audits',diagnostics+'all available context-matched observations; Table E instrumented evidence'


def conditions(output,blocks):
    keys=('datapath','forwarding','queues','affinity','cpu_latency_us','reversal')
    groups=defaultdict(list)
    for r in blocks:groups[tuple(r[k] for k in keys)].append(r)
    headers=['Datapath','Guest profile','Queues','Affinity','Idle µs','Return control','Rebuilds RR/Single/Four',
             'Mean RR µs','P99 RR µs','Single Stream Gb/s','Four Stream Gb/s','RR CPU host/guest','Four Stream CPU host/guest']
    rows=[]
    for identity,items in groups.items():
        def avg(workload,metric):
            values=[r[metric] for r in items if r['workload']==workload and metric in r]
            if not values:return None
            mean=statistics.mean(values)
            return f'{mean:.3f}'+(f' ± {statistics.stdev(values):.3f}' if len(values)>1 else '')
        def cpu(workload):return (avg(workload,'host_busy_cores') or '—')+' / '+(avg(workload,'guest_busy_cores') or '—')
        count='/'.join(str(len({r['block'] for r in items if r['workload']==w})) for w in ('rr','single','multi'))
        rows.append([*identity,count,avg('rr','mean_us'),avg('rr','p99_us'),avg('single','gbps'),avg('multi','gbps'),cpu('rr'),cpu('multi')])
    return emit(output,'table-C','Table C. Native and host VXLAN component configurations',headers,rows,
                ISOLATION_NOTE+'\n\nEqual-weight rebuild means ± between-rebuild SD; each setup first averages its repetitions. '
                'Idle -1 means default. CPU is busy-core equivalents across two hosts / two guests; host already includes guest execution. '
                'Return controls stay separate. No mean of transaction percentiles is presented as a pooled percentile.')


def effects(output,changes):
    headers=['Datapath','Contrast','Isolation status','Changed setting(s)','Held fixed','Setup comparison','Workload','Metric','Reference context (guest/queues/affinity/idle)','Configuration evidence','Diagnostic evidence','Rebuilds','Reference','Treatment','Difference','Change %']
    rows=[[r['datapath'],r['comparison'],*isolation_details(r['comparison']),r['workload'],r['metric'],
           '/'.join(str(r[k]) for k in ('forwarding','queues','affinity','cpu_latency_us')),*effect_evidence(r['comparison']),r['rebuilds'],
           r.get('reference'),r.get('treatment'),r.get('difference'),r.get('change_percent')] for r in changes]
    return emit(output,'table-D','Table D. Matched optimization effects',headers,rows,
                ISOLATION_NOTE+'\n\nAverages matched rebuild contrasts, retaining the reference context. Difference = treatment − reference. '
                'Percentage is the mean of per-block percentage changes. Idle pairs retain boots; other effects cross fresh setups. '
                'RR and throughput are separate invocations. CPU-per-work metrics labelled proxy use approximate window alignment.')
