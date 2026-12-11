#!/usr/bin/env python3
"""Compare host-VXLAN and native queue, affinity, forwarding and idle-policy effects."""

# Allow grouped scripts to be invoked directly as well as with python -m.
import sys as _sys
from pathlib import Path as _Path
if __package__ in (None, ""):
    _sys.path.insert(0, str(_Path(__file__).resolve().parents[2]))
import argparse
from datetime import datetime, timezone
import fcntl
import hashlib
import json
import os
from pathlib import Path
import random
import signal
import sys

from experiments.controls import affinity as affinity
from experiments.controls import queues as queues
from experiments.studies import head_to_head as h2h
from experiments.studies.collect import run_logged, write_manifest
from experiments.shared.layout import run_root,validate_final_output

from experiments.shared.common import GENERATED, ROOT, guests, remote, save_json
from experiments.shared.cpu_latency import requests, close_requests
from experiments.studies.latency_study import environment, measured

PROFILES = {'original': 'host-vxlan-1450',
            'legacy': 'host-vxlan-routing-legacy-1450',
            'bpf': 'host-vxlan-routing-bpf-1450'}
DATAPATHS = {'host-vxlan-bridge':PROFILES,
             'native-bridge':{'original':'bridge-1450','legacy':'bridge-routing-legacy-1450','bpf':'bridge-routing-bpf-1450'}}
WORKLOADS = ('rr', 'single', 'multi')


def profile_plan(blocks, seed, profiles, design="factorial"):
    if not profiles or len(set(profiles)) != len(profiles) or any(p not in PROFILES for p in profiles):
        raise ValueError('Choose distinct supported forwarding profiles')
    if design not in ('focused','factorial','original-idle'):raise ValueError('Unknown design')
    if design == 'original-idle' and profiles != ['original']:
        raise ValueError('original-idle requires --profiles original')
    result = []
    middle = [(1, 'pinned'), (2, 'original'), (2, 'pinned')]
    random.Random(seed).shuffle(middle)
    for block in range(1, blocks+1):
        order = profiles if block % 2 else list(reversed(profiles))
        shift = (block-1) % 3
        cells = [(1, 'original'), *middle[shift:], *middle[:shift], (1, 'original')]
        for profile in order:
            if design=='original-idle':
                result.append(dict(name=f'b{block:02d}-original-idle-q1-original',
                    block=block,forwarding='original',mode=PROFILES['original'],queues=1,
                    affinity='original',policies=[-1,10],reversal=False,status='pending',attempts=[]))
                continue
            if design=='focused':
                focused={
                    'original':[(1,'original',[-1],False),(2,'original',[-1],False),
                                (2,'pinned',[-1],False),(1,'original',[-1],True)],
                    'legacy':[(2,'pinned',[-1,10],False)],
                    'bpf':[(2,'pinned',[-1,10],False),(1,'pinned',[10],False),(2,'original',[10],False)]}
                for index,(count,placement,policies,reversal) in enumerate(focused[profile]):
                    result.append(dict(name=f'b{block:02d}-{profile}-{index+1}-q{count}-{placement}',
                        block=block,forwarding=profile,mode=PROFILES[profile],queues=count,
                        affinity=placement,policies=policies,reversal=reversal,status='pending',attempts=[]))
                continue
            for index, (count, placement) in enumerate(cells):
                result.append(dict(name=f'b{block:02d}-{profile}-{index+1}-q{count}-{placement}',
                    block=block, forwarding=profile, mode=PROFILES[profile], queues=count,
                    affinity=placement, reversal=index==4, status='pending', attempts=[]))
    return result


def plan(blocks,seed,profiles,design="factorial",datapaths=None):
    paths=list(DATAPATHS) if datapaths is None else list(datapaths)
    if not paths or len(paths)!=len(set(paths)) or set(paths)-set(DATAPATHS):
        raise ValueError('Choose distinct supported datapaths')
    result=[]
    for index,step in enumerate(profile_plan(blocks,seed,profiles,design)):
        order=paths if (index+step['block'])%2 else paths[::-1]
        for path in order:
            result.append(dict(step,datapath=path,mode=DATAPATHS[path][step['forwarding']],
                               name=step['name']+'-'+path,attempts=[]))
    return result


def validate_trace_path(rows,step,machines):
    if step['datapath']=='native-bridge':
        if any(r['family'] in ('function','path_count') and r['stage'] in ('vxlan_xmit','vxlan_rcv') and r['count']>0 for r in rows):
            raise ValueError('Native diagnostic executed VXLAN callbacks')
    else:
        from experiments.tracing.forwarding_trace import validate_tunnel_execution
        validate_tunnel_execution(rows,step['mode'],machines)


def invocation_plan(step, samples):
    for sample in range(1, samples+1):
        shift = (sample+step['block']-2) % 3
        for workload in WORKLOADS[shift:]+WORKLOADS[:shift]:
            # Idle A/B is paired within the same boot; reverse order by repetition.
            policies=step.get('policies',[-1] if step['reversal'] else [-1,10])
            for policy in (policies if sample % 2 else list(reversed(policies))):
                yield dict(sample=sample, workload=workload, cpu_latency_us=policy)


def check_kernels(env, guest_kernel, host_kernel):
    for label, record in env.items():
        wanted = host_kernel if label.startswith('hypervisor-') else guest_kernel
        if wanted and record['kernel'] != wanted:
            raise ValueError(f'{label}: kernel {record["kernel"]} != required {wanted}')


def validate_profile(step, config):
    data = config['data']
    added = step['forwarding'] != 'original'
    if data.get('kube-proxy-replacement') != str(added).lower() or data.get('enable-bpf-masquerade','false') != str(added).lower():
        raise ValueError('Guest forwarding prerequisites mismatch')
    legacy = step['forwarding'] != 'bpf'
    if data.get('enable-host-legacy-routing','true') != str(legacy).lower():
        raise ValueError('Guest host-routing setting mismatch')
    # run.py additionally verifies live Native/Legacy or Native/BPF routing and CIDR.


def trace_metadata(work):
    for path in (work/'measurement').rglob('metadata.json'):
        data=json.loads(path.read_text())
        data.update(instrumented=True, quality='diagnostic-trace', study_type='network-attribution')
        save_json(path,data)


def measure_trial(trial, step, state, item, trace=False):
    trial.mkdir()
    before=environment(include_policy=True)
    check_kernels(before,state.get('guest_kernel'),state.get('host_kernel'))
    if before != state['condition_environment']:
        raise ValueError('Boot, kernel, NIC, queue or task-affinity drift within condition')
    audit=h2h.host_audit()
    h2h.validate_audit(step['mode'],'baseline',audit,before,settings=step)
    # Validate PID identities as well as the widths of the CPU masks.
    if {vm:a['vhost'] for vm,a in audit.items()} != state['condition_vhost']:
        raise ValueError('Managed vhost identity or masks changed')
    holders=requests(item['cpu_latency_us'],trial/'cpu-latency')
    try:
        h2h.validate_policy(holders,'optimized' if item['cpu_latency_us']==10 else 'baseline')
        command=h2h.command(step['mode'],item['workload'],state.get('diagnostic_duration',30) if trace or item['sample']==0 else state['duration'],trial/'measurement')
        measured(command,trial,step['mode'],trace,workload=item['workload'],
                 trace_profile='full' if item['workload']=='rr' else 'queue-scheduler',
                 trace_duration=state.get('trace_windows',{'rr':15,'single':5,'multi':5})[item['workload']])
        h2h.validate_policy(holders,'optimized' if item['cpu_latency_us']==10 else 'baseline')
    finally:
        close_requests(holders)
        if trace and (trial/'measurement').exists():
            trace_metadata(trial)
    meta=json.loads((trial/'measurement/metadata.json').read_text())
    if meta['status']!='passed': raise ValueError('Benchmark did not pass')
    meta.update(study_type='network-attribution',rebuild_block=step['block'],
        datapath=step['datapath'],forwarding=step['forwarding'],queues=step['queues'],affinity=step['affinity'],
        reversal=step['reversal'],repetition=item['sample'],cpu_latency_us=item['cpu_latency_us'],
        quality='diagnostic-trace' if trace else 'development-smoke' if state['smoke'] else 'primary',
        instrumented=trace,diagnostic_workload=item['workload'] if item['sample']==0 else None)
    save_json(trial/'measurement/metadata.json',meta)
    if trace:
        from experiments.analysis.analyze_latency import trace_rows
        from experiments.studies.latency_study import targets
        rows=trace_rows(trial,dict(mode=step['mode'],condition=step['name']))
        validate_trace_path(rows,step,targets())
        save_json(trial/'kernel-observations.json',rows)
    save_json(trial/'observation.json',dict(status='passed',instrumented=trace,**item))


def diagnostic_plan(step):
    if step['reversal']:return
    for policy in step.get('policies',[-1,10]):
        for workload in WORKLOADS:
            yield dict(sample=0,workload=workload,cpu_latency_us=policy)


def run_diagnostic_groups(work,step,state):
    for item in diagnostic_plan(step):
        policy=item['cpu_latency_us'];workload=item['workload']
        prefix=work/('diagnostic-'+workload+'-'+('10us' if policy==10 else 'default'))
        prefix.mkdir()
        measure_trial(prefix/'reference-before',step,state,item)
        measure_trial(prefix/'trace',step,state,item,trace=True)
        measure_trial(prefix/'reference-after',step,state,item)
        for label in ('reference-before','reference-after'):
            path=prefix/label/'measurement/metadata.json';meta=json.loads(path.read_text())
            meta['quality']='diagnostic-reference';save_json(path,meta)


def execute_case(work, step, state, directory):
    # Every group is a fresh setup; only the idle pairs within it retain a boot.
    h2h.restore_affinity(work)
    run_logged([sys.executable,str(ROOT/'experiments/controls/setup.py'),step['mode'],'--reset'],work/'setup.log')
    queues.configure(['worker-1','worker-2'],queues=step['queues'],output=work/'queues.json')
    try:
        if step['affinity']=='pinned': affinity.configure('pin',work/'affinity.json')
        env=environment(include_policy=True); audit=h2h.host_audit()
        save_json(work/'environment.json',env);save_json(work/'attachment-audit.json',audit)
        check_kernels(env,state.get('guest_kernel'),state.get('host_kernel'))
        h2h.validate_audit(step['mode'],'baseline',audit,env,settings=step)
        fingerprint=h2h.hardware_fingerprint(env,audit)
        if fingerprint != state.setdefault('hardware_reference',fingerprint):
            raise ValueError('Physical host boot/policy/kernel or guest resources/kernel changed')
        state['condition_environment']=env
        state['condition_vhost']={vm:a['vhost'] for vm,a in audit.items()}
        from experiments.datapaths.head_to_head_path import validate_path
        validate_path(work/'path-validation',step['mode'],state['smoke'])
        config=json.loads((work/'path-validation/measurement/cilium-config.json').read_text())
        validate_profile(step,config)
        from experiments.controls.run import KUBECTL
        inventory=guests(GENERATED/'guest_inventory.json')
        controller=next(name for name,h in inventory.items() if h['cs740_role']=='controller')
        daemonsets=json.loads(remote(GENERATED/'ssh_config',controller,KUBECTL+['-n','kube-system','get','daemonsets','-o','json']))
        statuses={}
        for vm in ('worker-1','worker-2'):
            pods=json.loads(remote(GENERATED/'ssh_config',controller,KUBECTL+['-n','kube-system','get','pods','-l','k8s-app=cilium','--field-selector','spec.nodeName='+vm,'-o','json']))
            if len(pods['items'])!=1:raise ValueError('No unique live Cilium agent: '+vm)
            statuses[vm]=json.loads(remote(GENERATED/'ssh_config',controller,KUBECTL+['-n','kube-system','exec',pods['items'][0]['metadata']['name'],'--','cilium-dbg','status','--output','json']))
        save_json(work/'profile-status.json',statuses);save_json(work/'daemonsets.json',daemonsets)
        h2h.validate_services(config['data'],any(d['metadata']['name']=='kube-proxy' for d in daemonsets['items']),
                             'baseline' if step['forwarding']=='original' else 'optimized',statuses)
        for item in invocation_plan(step,state['samples']):
            name=f'sample-{item["sample"]:02d}-{item["workload"]}-'+('10us' if item['cpu_latency_us']==10 else 'default')
            state['phase']=step['name']+'-'+name;write_manifest(directory,state)
            measure_trial(work/name,step,state,item)
        run_diagnostic_groups(work,step,state)
    finally:
        h2h.restore_affinity(work)
        queues.configure(['worker-1','worker-2'],queues=1,output=work/'queues-restoration.json')


def execute(directory,state):
    state.update(status='running',pid=os.getpid(),phase='preflight');state.pop('error',None)
    write_manifest(directory,state)
    try:
        for step in state['plan']:
            if step['status']=='passed':continue
            work=directory/(step['name']+f'-attempt-{len(step["attempts"])+1}');work.mkdir()
            attempt=dict(directory=work.name,status='running',started_utc=now())
            step['attempts'].append(attempt);step['status']='running';state['phase']=step['name']
            write_manifest(directory,state)
            try:
                execute_case(work,step,state,directory)
                attempt['status']=step['status']='passed'
            except BaseException as exc:
                attempt.update(status='failed',error=str(exc));step['status']='failed';raise
            finally:
                attempt['finished_utc']=now();write_manifest(directory,state)
        state['status']='passed'
    except BaseException as exc:
        state.update(status='failed',error=str(exc))
    finally:
        outcome=state['status'];state.update(status='running',phase='restoring-baseline',measurement_status=outcome)
        write_manifest(directory,state)
        work=directory/('restoration-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ'));work.mkdir()
        try:
            h2h.restore_affinity(work)
            queues.configure(['worker-1','worker-2'],queues=1,output=work/'queues.json')
            run_logged([sys.executable,str(ROOT/'experiments/controls/setup.py'),state['restore_mode'],'--reset'],work/'setup.log')
            state.update(status=outcome,restoration=dict(status='passed',directory=work.name))
        except BaseException as exc:
            state.update(status='failed',restoration=dict(status='failed',error=str(exc)))
        state.update(phase='complete' if state['status']=='passed' else 'failed',finished_utc=now())
        write_manifest(directory,state)
    if state['status']!='passed':raise RuntimeError(state.get('error') or str(state['restoration']))


def now():return datetime.now(timezone.utc).isoformat()


def provenance():
    return {str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in h2h.source_files()}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--block-ids',type=int,nargs='+')
    p.add_argument('--testbed');p.add_argument('--campaign')
    p.add_argument('--blocks',type=int,default=3);p.add_argument('--samples',type=int,default=5)
    p.add_argument('--duration',type=int,default=30);p.add_argument('--seed',type=int,default=20261204)
    p.add_argument('--profiles',nargs='+',choices=tuple(PROFILES),default=list(PROFILES))
    p.add_argument('--datapaths',nargs='+',choices=tuple(DATAPATHS),default=list(DATAPATHS))
    p.add_argument('--design',choices=('focused','factorial','original-idle'),default='focused')
    p.add_argument('--traces',action='store_true',default=True,help='Always included: separate RR/Single/Four Stream diagnostics; no opt-in required')
    p.add_argument('--guest-kernel');p.add_argument('--host-kernel')
    p.add_argument('--smoke',action='store_true');p.add_argument('--dry-run',action='store_true')
    p.add_argument('--background',action='store_true');p.add_argument('--output',type=Path);p.add_argument('--resume',type=Path)
    args=p.parse_args()
    if args.smoke:args.blocks,args.samples,args.duration=1,1,3
    elif args.blocks<3 or args.samples<3 or not 15<=args.duration<=120:p.error('Use >=3 blocks/repetitions and 15–120s, or --smoke')
    if args.resume and args.output:p.error('--resume and --output are exclusive')
    hashes=provenance();digest=hashlib.sha256((ROOT/'infrastructure/config.json').read_bytes()).hexdigest()
    if args.resume:
        directory=args.resume.resolve();state=json.loads((directory/'collection.json').read_text())
        if state['study_type']!='network-attribution' or state['source_sha256']!=hashes or state['config_sha256']!=digest:
            raise ValueError('Source/configuration changed; start a separate collection')
        if state['status'] not in ('failed','pending'):raise ValueError('Resume only a stopped failed/pending collection')
    else:
        directory=(args.output or run_root(args.smoke)/('attribution-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ'))).resolve()
        state=dict(kind='extended-study',study_type='network-attribution',status='pending',phase='pending',
            plan=__import__('experiments.shared.partition',fromlist=['select_blocks']).select_blocks(plan(args.blocks,args.seed,args.profiles,args.design,args.datapaths),args.block_ids),testbed=args.testbed,campaign=args.campaign,block_ids=args.block_ids,datapaths=args.datapaths,design=args.design,samples=args.samples,duration=args.duration,
            smoke=args.smoke,traces=True,trace_workloads=list(WORKLOADS),
            diagnostic_duration=10 if args.smoke else 30,trace_windows={'rr':3,'single':2,'multi':2} if args.smoke else {'rr':15,'single':5,'multi':5},guest_kernel=args.guest_kernel,host_kernel=args.host_kernel,
            source_sha256=hashes,config_sha256=digest,created_utc=now(),restore_mode='host-vxlan-1450')
    print('Study:',directory,flush=True)
    if args.dry_run:
        count=sum(len(list(invocation_plan(s,state['samples']))) for s in state['plan'])
        diagnostic_groups=sum(len(list(diagnostic_plan(s))) for s in state['plan'])
        print(json.dumps(dict(state,ordinary_invocations=count,diagnostic_invocations=diagnostic_groups*3,
                             diagnostic_benchmark_seconds=diagnostic_groups*state['diagnostic_duration']*3),indent=2));return
    if not args.resume and not args.smoke and not (args.guest_kernel and args.host_kernel):
        p.error('Primary collection requires explicit --guest-kernel and --host-kernel after reservation audit')
    validate_final_output(directory,state['smoke'])
    with (GENERATED/'collection.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if any((GENERATED/n).exists() for n in ('path-control.json','forwarding-control.json')):raise ValueError('Restore temporary overrides first')
        from experiments.controls.run import select_pair
        select_pair(guests(GENERATED/'guest_inventory.json'),'host-vxlan-1450','worker-1','worker-2')
        if not args.resume:
            directory.mkdir(parents=True,exist_ok=False)
            for name in hashes:
                dest=directory/'source'/name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes((ROOT/name).read_bytes())
        write_manifest(directory,state)
        if args.background:
            state.update(status='starting');write_manifest(directory,state);sys.stdout.flush()
            pid=os.fork()
            if pid:
                (directory/'pid').write_text(str(pid)+'\n');print('Started PID',pid);return
            os.setsid()
            with (directory/'collection.log').open('a') as log,open(os.devnull) as null:
                os.dup2(log.fileno(),1);os.dup2(log.fileno(),2);os.dup2(null.fileno(),0)
                signal.signal(signal.SIGTERM,lambda *_:sys.exit('Study terminated'))
                execute(directory,state)
        else:execute(directory,state)


if __name__=='__main__':main()
