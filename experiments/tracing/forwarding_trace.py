#!/usr/bin/env python3
"""Separate, instrumented forwarding-path validation for optional BPF experiments."""

# Allow grouped scripts to be invoked directly as well as with python -m.
import sys as _sys
from pathlib import Path as _Path
if __package__ in (None, ""):
    _sys.path.insert(0, str(_Path(__file__).resolve().parents[2]))
import argparse
from datetime import datetime, timezone
import fcntl
import json
from pathlib import Path
import sys

from experiments.shared.common import BPF_MODES, GENERATED, ROOT, save_json


def validate_tunnel_execution(rows, mode, machines):
    expected={label for label,(_,domain,_) in machines.items()
              if (domain is not None)==mode.startswith('host-')}
    observed={r['target'] for r in rows if r['family'] in ('function','path_count')
              and r['stage']=='vxlan_xmit' and r['count']>0}
    if not expected or not expected.issubset(observed):
        raise ValueError('VXLAN transmit was not observed at both expected tunnel endpoints: '+str(sorted(expected-observed)))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=tuple(BPF_MODES)+('host-vxlan-1450','vm-vxlan-1450'))
    parser.add_argument('--output',type=Path)
    parser.add_argument('--dry-run',action='store_true')
    args=parser.parse_args()
    # Reuse the previously validated four-machine tracer, including its fixed
    # worker-1 -> worker-2 diagnostic arming path. Do not silently trace others.
    output=(args.output or ROOT/'results/final/manual'/('forwarding-trace-'+args.mode+'-'+
            datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ'))).resolve()
    command=[sys.executable,str(ROOT/'experiments/controls/run.py'),args.mode,'--client','worker-1',
             '--server','worker-2','--pod-only','--diagnostics','--test-type','rr',
             '--duration','30','--samples','1','--output',str(output/'measurement')]
    if args.dry_run:
        print(json.dumps({'command':command,'instrumented':True,'tracing_seconds':15,
                          'benchmark_seconds':30,'output':str(output)},indent=2));return
    with (GENERATED/'collection.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        active=json.loads((GENERATED/'active-experiment.json').read_text())
        if active['mode']!=args.mode:raise ValueError('Prepare the matching experiment first')
        if any((GENERATED/name).exists() for name in ('path-control.json','forwarding-control.json')):
            raise ValueError('Restore existing path/forwarding controls first')
        output.mkdir(parents=True,exist_ok=False)
        metadata={'mode':args.mode,'instrumented':True,'status':'running',
                  'benchmark_seconds':30,'tracing_seconds':15,'command':command,
                  'purpose':'Executed stages and counts; exclude from untraced latency estimates'}
        save_json(output/'trace-metadata.json',metadata)
        try:
            from experiments.studies.latency_study import measured, targets
            from experiments.analysis.analyze_latency import trace_rows, write_csv
            measured(command,output,args.mode,True)
            rows=trace_rows(output,{'mode':args.mode,'condition':'instrumented'})
            save_json(output/'kernel-observations.json',rows)
            write_csv(output/'kernel-observations.csv',rows)
            validate_tunnel_execution(rows,args.mode,targets())
            # Keep instrumentation visible even when a measurement is aggregated.
            for path in (output/'measurement').rglob('metadata.json'):
                item=json.loads(path.read_text());item['instrumented']=True
                item['instrumentation']='bounded-forwarding-trace';save_json(path,item)
            metadata['status']='passed'
        except BaseException as error:
            metadata.update(status='failed',error=str(error));raise
        finally:save_json(output/'trace-metadata.json',metadata)
    print('Instrumented forwarding observations: '+str(output))


if __name__=='__main__':main()
