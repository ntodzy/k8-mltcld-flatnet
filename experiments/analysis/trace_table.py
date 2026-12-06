"""Table E: per-call inclusive function means beside observed RR, never their sum."""
import csv
from pathlib import Path
from experiments.shared.common import save_json

TX_FUNCTIONS=('tcp_sendmsg','handle_tx','tun_get_user','tap_get_user','ip_forward','br_forward','vxlan_build_skb','vxlan_xmit','udp_tunnel_xmit_skb')
RX_FUNCTIONS=('vxlan_rcv','__iptunnel_pull_header','handle_rx','tun_recvmsg','tap_recvmsg','tcp_v4_rcv','tcp_rcv_established','tcp_recvmsg')
FUNCTIONS=TX_FUNCTIONS+RX_FUNCTIONS
NOTE=('Each function column is an inclusive mean duration per observed callback invocation (µs), '
      'not a stage duration for one correlated transaction. Counts and exact symbols are exported separately. '
      'A dash means no selected observations or an unavailable probe, not zero cost. '
      'The final column is the measured mean RR of that instrumented benchmark invocation; '
      'it is repeated across target rows and is not the sum of function columns. '
      'Functions nest, can process batches and include instrumentation. A bounded trace covers only part '
      'of the RR invocation. Host/guest clock domains are not subtracted. '
      'TCP receive calls may include blocked socket waiting. TX/RX panels are callback classes, not correlated forward/return transactions. '
      'This table is diagnostic evidence, excluded from primary latency estimates.')


def build(cases):
    rows=[];counts=[]
    for case in cases:
        targets=sorted({r['target'] for r in case['stages']})
        for target in targets:
            row={'Condition':case['label'],'Target':target}
            for function in FUNCTIONS:
                selected=[r for r in case['stages'] if r['target']==target and r['family']=='function' and
                          (r['stage']==function or (function=='vxlan_build_skb' and r['stage'].startswith(function)))]
                count=sum(r['count'] for r in selected)
                total=sum(r['total_us'] for r in selected if r['count'])
                row[function+' µs']=total/count if count else None
                counts.append(dict(condition=case['label'],target=target,function=function,count=count,
                                   available=bool(selected),exact_symbols=[r['stage'] for r in selected]))
            row['Measured RR aggregate µs']=case['rr_mean_us']
            rows.append(row)
    return rows,counts


def write(cases,output):
    output=Path(output);output.mkdir(parents=True,exist_ok=True)
    rows,counts=build(cases)
    save_json(output/'table-E.json',dict(note=NOTE,cases=cases,rows=rows,counts=counts))
    headers=['Condition','Target',*[f+' µs' for f in FUNCTIONS],'Measured RR aggregate µs']
    with (output/'table-E.csv').open('w',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=headers);writer.writeheader();writer.writerows(rows)
    def fmt(v):return '—' if v is None else f'{v:.3f}' if isinstance(v,(float,int)) else str(v).replace('|','\\|')
    text=['### Table E. TX and RX observations with measured RR aggregate','',NOTE,'']
    for label,functions in [('E1 Transmit and forwarding',TX_FUNCTIONS),('E2 Receive and guest delivery',RX_FUNCTIONS)]:
        panel=['Condition','Target',*[f+' µs' for f in functions],'Measured RR aggregate µs']
        text += ['#### '+label,'','| '+' | '.join(panel)+' |','| '+' | '.join('---' for _ in panel)+' |']
        text.extend('| '+' | '.join(fmt(r[h]) for h in panel)+' |' for r in rows)
        text.append('')
    waiting=[dict(Condition=case['label'],Target=r['target'],Family=r['family'],Stage=r['stage'],
                  Count=r['count'],**{'Mean µs':r.get('mean_us'),'Maximum µs':r.get('max_us'),
                  'P99 histogram upper bound µs':r.get('p99_bin_upper_us'),'Measured RR aggregate µs':case['rr_mean_us']})
             for case in cases for r in case['stages'] if r['family']!='function']
    headers=['Condition','Target','Family','Stage','Count','Mean µs','Maximum µs','P99 histogram upper bound µs','Measured RR aggregate µs']
    with (output/'table-E-waiting.csv').open('w',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=headers);writer.writeheader();writer.writerows(waiting)
    save_json(output/'table-E-waiting.json',waiting)
    text += ['#### E3 Scheduling, wake-up and handoff observations','',
             'Local-clock intervals overlap callback observations. Device queues are not exact-flow filtered. '
             'Histogram P99 is an upper bin bound, not an exact percentile; these intervals are not added to E1/E2.','',
             '| '+' | '.join(headers)+' |','| '+' | '.join('---' for _ in headers)+' |']
    text.extend('| '+' | '.join(fmt(r[h]) for h in headers)+' |' for r in waiting)
    if not rows:text.extend(['','No accepted diagnostic traces available; no durations have been inferred.'])
    (output/'table-E.md').write_text('\n'.join(text)+'\n')
    return '\n'.join(text)


def cilium_case(work,label):
    """Read only a separately marked diagnostic RR invocation, never primary rows."""
    import json
    from experiments.analysis import aggregate as aggregate
    info,observations,_=aggregate.load_attempt(Path(work)/'measurement')
    meta=info['metadata']
    if not meta.get('instrumented') or meta.get('quality')!='diagnostic-trace' or meta['status']!='passed':
        raise ValueError('Table E requires an accepted instrumented diagnostic')
    means=[r['value'] for r in observations if r['domain']=='performance' and r['test']=='TCP_RR' and r['metric']=='mean']
    if len(means)!=1:raise ValueError('Table E requires one RR aggregate')
    return dict(label=label,stages=json.loads((Path(work)/'kernel-observations.json').read_text()),
                rr_mean_us=means[0],source=str(work))


def write_bulk(traces,perturbation,output):
    """E4 keeps saturation diagnostics and their goodput separate from RR totals."""
    from experiments.analysis.final_tables import emit
    rows=[]
    for record in traces:
        if record.get('workload') not in ('single','multi'):continue
        rate=next((p for p in perturbation if all(p.get(k)==record.get(k) for k in ('condition','block','datapath','policy','workload'))),None)
        if rate is None:raise ValueError('Bulk trace has no matched reference/trace goodput observations')
        rows.append([record['datapath'],record['condition'],record['block'],record['workload'],record['target'],
                     record['family'],record['stage'],record['count'],record.get('mean_us'),record.get('max_us'),
                     record.get('p99_bin_upper_us'),rate['reference_before'],rate['instrumented'],rate['reference_after'],rate['change_percent']])
    return emit(Path(output),'table-E-throughput','Table E4. Single/Four Stream queue and scheduling diagnostics',
        ['Datapath','Condition','Block','Workload','Target','Observation family','Stage','Count','Mean µs','Maximum µs',
         'P99 histogram upper bound µs','Reference before Gb/s','Instrumented Gb/s','Reference after Gb/s','Goodput change %'],rows,
        'Separate 30-second Single/Four Stream invocations with a bounded 5-second queue/scheduler trace. '
        'No full function-duration probes are attached in bulk traces; a lightweight VXLAN entry count validates host tunnel execution where available. '
        'Software transmit handoff is net_dev_queue → net_dev_start_xmit on the matched skb/device; it includes intervening processing. '
        'It is not VirtIO virtqueue or hardware NIC queue residence. Device observations are not exact-flow filtered. '
        'Count-only path observations have no timing value. Goodput is the whole instrumented invocation and repeats across its trace observations. '
        'Its change is relative to the mean of the two untraced references, and includes ordinary variation. '
        'No RR latency is collected concurrently with this bulk workload. Diagnostic data never enter primary goodput means.')
