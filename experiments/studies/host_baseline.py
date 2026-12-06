#!/usr/bin/env python3
"""Physical hypervisor-to-hypervisor TCP_RR and paired idle/wake-up controls."""

# Allow grouped scripts to be invoked directly as well as with python -m.
import sys as _sys
from pathlib import Path as _Path
if __package__ in (None, ""):
    _sys.path.insert(0, str(_Path(__file__).resolve().parents[2]))
import argparse
from datetime import datetime, timezone
import fcntl
import hashlib
import ipaddress
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import threading

from experiments.shared.layout import run_root,validate_final_output

from experiments.shared.common import ROOT, GENERATED, remote, ssh_command, save_json
from experiments.studies.collect import write_manifest
from experiments.shared.cpu_latency import requests, close_requests
from experiments.studies.head_to_head import validate_policy, source_files
from experiments.tracing.latency_trace import TraceSession

FIELDS='MIN_LATENCY,MEAN_LATENCY,MAX_LATENCY,P50_LATENCY,P90_LATENCY,P99_LATENCY,TRANSACTION_RATE,THROUGHPUT,THROUGHPUT_UNITS'

# Each SSH-scoped lease owns only its address addition and foreground netserver.
# A deadline/EOF cleans up even if the coordinator disappears.
LEASE=r'''
import ipaddress,json,os,select,signal,subprocess,sys,tempfile,time
from pathlib import Path
s=json.loads(sys.argv[1]);added=False;child=None
addr=ipaddress.IPv4Interface(s['address']);dev=s['interface']
def cmd(*args):return subprocess.check_output(args,text=True)
def stop(*_):raise SystemExit('Lease terminated')
signal.signal(signal.SIGTERM,stop);signal.signal(signal.SIGHUP,stop)
try:
 link=json.loads(cmd('ip','-j','-d','link','show','dev',dev))[0]
 if link.get('master') is not None or link['mtu']!=s['mtu'] or not Path('/sys/class/net',dev,'device').exists():
  raise RuntimeError('Expected unbridged physical experiment NIC at requested MTU')
 if 'UP' not in link['flags']:raise RuntimeError('Experiment NIC must already be up')
 interfaces=json.loads(cmd('ip','-j','-4','addr','show'))
 owners=[x['ifname'] for x in interfaces for a in x.get('addr_info',[]) if a['local']==str(addr.ip)]
 if owners and owners!=[dev]:raise RuntimeError('Address belongs to another interface')
 if not owners:
  if not s['temporary_addresses']:raise RuntimeError('Address missing; use --temporary-addresses to add a leased experiment address')
  subprocess.run(['ip','addr','add',str(addr),'dev',dev],check=True);added=True
 with tempfile.TemporaryFile(mode='w+') as errors:
  child=subprocess.Popen(['netserver','-D','-L',str(addr.ip),'-p',str(s['port'])],stdout=errors,stderr=errors,start_new_session=True)
  deadline=time.monotonic()+10
  while True:
   if child.poll() is not None:raise RuntimeError('netserver exited; port may be in use')
   listeners=cmd('ss','-H','-ltnp','sport','=',':'+str(s['port']))
   if ('pid='+str(child.pid)+',') in listeners:break
   if time.monotonic()>deadline:raise RuntimeError('netserver did not bind the requested port')
   time.sleep(.1)
  print(json.dumps(dict(kind='ready',pid=child.pid,added_address=added,address=str(addr),kernel=os.uname().release,
                       boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),link=link,
                       netserver_version=cmd('netserver','-V').strip())),flush=True)
  select.select([sys.stdin],[],[],s['lifetime'])
finally:
 if child is not None:
  if child.poll() is None:
   os.killpg(child.pid,signal.SIGTERM)
   try:child.wait(timeout=5)
   except subprocess.TimeoutExpired:os.killpg(child.pid,signal.SIGKILL);child.wait()
 if added:subprocess.run(['ip','addr','del',str(addr),'dev',dev],check=True)
 print(json.dumps(dict(kind='restored',address_removed=added,server_stopped=True)),flush=True)
'''

RUN=r'''
import json,os,subprocess,sys,time
from pathlib import Path
s=json.loads(sys.argv[1])
def snapshot():
 return dict(monotonic=time.monotonic(),stat=Path('/proc/stat').read_text(),clock_ticks=os.sysconf('SC_CLK_TCK'),
             boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),kernel=os.uname().release,
             interrupts=Path('/proc/interrupts').read_text(),softnet=Path('/proc/net/softnet_stat').read_text())
routes=json.loads(subprocess.check_output(['ip','-j','route','get',s['destination'],'from',s['source']],text=True))
if len(routes)!=1 or routes[0].get('dev')!=s['interface']:raise RuntimeError('Benchmark route is not the physical experiment NIC')
before=snapshot()
command=['netperf','-4','-H',s['destination'],'-L',s['source'],'-p',str(s['port']),'-l',str(s['duration']),
         '-t','TCP_RR','--','-R','1','-r','1,1','-o',s['fields']]
p=subprocess.run(command,text=True,capture_output=True,timeout=s['duration']+45)
print(json.dumps(dict(command=command,route=routes,before=before,after=snapshot(),exit_code=p.returncode,
                     stdout=p.stdout,stderr=p.stderr,netperf_version=subprocess.check_output(['netperf','-V'],text=True).strip())))
'''


AUDIT=r'''
import json,os,subprocess,sys
from pathlib import Path
s=json.loads(sys.argv[1])
def cmd(*args):return subprocess.check_output(args,text=True)
def read(path):
 p=Path(path);return p.read_text().strip() if p.exists() else None
link=json.loads(cmd('ip','-j','-d','link','show','dev',s['interface']))[0]
route=json.loads(cmd('ip','-j','route','get',s['destination'],'from',s['ip']))
if len(route)!=1 or route[0].get('dev')!=s['interface'] or link['mtu']!=1500 or link.get('master') is not None:
 raise RuntimeError('Baseline path or MTU changed')
policy={name:read(path) for name,path in dict(cpuidle_governor='/sys/devices/system/cpu/cpuidle/current_governor_ro',
 frequency_governor='/sys/devices/system/cpu/cpu0/cpufreq/scaling_governor',halt_poll_ns='/sys/module/kvm/parameters/halt_poll_ns').items()}
for flag in ('-k','-c'):policy[flag]=cmd('ethtool',flag,s['interface'])
print(json.dumps(dict(kernel=os.uname().release,boot_id=read('/proc/sys/kernel/random/boot_id'),policy=policy,link=link,route=route,
 stat=read('/proc/stat'),interrupts=read('/proc/interrupts'),softnet=read('/proc/net/softnet_stat'),
 nic_counters=cmd('ip','-j','-s','link','show','dev',s['interface']),
 qdiscs=cmd('tc','-s','-j','qdisc','show','dev',s['interface']))))
'''


def audit_hosts(state):
    hosts=state['hosts'];output={}
    for name,h in hosts.items():
        peer=next(v for k,v in hosts.items() if k!=name)
        spec=dict(h,destination=peer['ip'])
        value=json.loads(remote(GENERATED/'ssh_config',h['target'],['sudo','-n','python3','-c',AUDIT,json.dumps(spec)]))
        reference=state['host_reference'][name]
        if any(value[k]!=reference[k] for k in ('boot_id','kernel')):raise ValueError('Host baseline kernel/boot drift')
        if value['policy']!=state.setdefault('policy_reference',{}).setdefault(name,value['policy']):raise ValueError('Host NIC/CPU policy changed')
        output[name]=value
    return output


class Lease:
    def __init__(self,target,spec,directory):
        self.directory=directory;directory.mkdir(parents=True)
        self.records=[];self.ready=threading.Event();self.error=None
        self.stderr=(directory/'stderr.log').open('w')
        self.process=subprocess.Popen(ssh_command(GENERATED/'ssh_config',target,['sudo','-n','python3','-u','-c',LEASE,json.dumps(spec)]),
            stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=self.stderr,text=True)
        def read():
            try:
                with (directory/'lease.jsonl').open('w') as log:
                    for line in self.process.stdout:
                        record=json.loads(line);self.records.append(record);log.write(line);log.flush()
                        if record['kind']=='ready':self.ready.set()
            except Exception as exc:self.error=str(exc)
            finally:self.ready.set()
        self.reader=threading.Thread(target=read,daemon=True);self.reader.start()
    def stop(self):
        try:
            if self.process.poll() is None:
                self.process.stdin.write('stop\n');self.process.stdin.flush();self.process.wait(timeout=30)
        finally:
            if self.process.poll() is None:self.process.kill();self.process.wait()
            self.reader.join(timeout=10);self.stderr.close();self.process.stdin.close();self.process.stdout.close()
        if self.error or not any(r['kind']=='restored' for r in self.records):raise RuntimeError('Unverified host baseline lease cleanup: '+str(self.directory))


def parse_output(text):
    for line in reversed(text.splitlines()):
        fields=line.strip().split(',')
        if len(fields)!=9:continue
        try:values=[float(v) for v in fields[:7]]
        except ValueError:continue
        if any(not __import__('math').isfinite(v) or v<0 for v in values):raise ValueError('Invalid netperf metric')
        if values[6]<=0:raise ValueError('No transactions completed')
        return dict(zip(('min_us','mean_us','max_us','p50_us','p90_us','p99_us','rr_ops_s'),values))
    raise ValueError('Missing netperf latency/transaction CSV; retain raw output')


def endpoints():
    config=json.loads((ROOT/'infrastructure/config.json').read_text())
    generated=json.loads((GENERATED/'experiment_hypervisors.json').read_text())
    hosts=generated['all']['children']['hypervisors']['hosts'];prefix=generated['all']['vars']['experiment_underlay_prefix']
    if len(config['hypervisors'])!=2:raise ValueError('Baseline requires the configured two-hypervisor topology')
    result={}
    for h in config['hypervisors']:
        item=hosts[h['name']];dev=h['network']['source']
        if item['vxlan_underlay_interface']!=dev:raise ValueError('Generated physical interface is stale')
        address=ipaddress.IPv4Interface(item['vxlan_underlay_ipv4']+'/'+str(prefix))
        result[h['name']]=dict(target='cs740-'+h['name']+'-jump',interface=dev,address=str(address),ip=str(address.ip))
    values=list(result.values())
    if values[0]['ip']==values[1]['ip'] or values[0]['target']==values[1]['target']:raise ValueError('Endpoints must be distinct')
    return result


def plan(blocks,samples,names):
    result=[]
    for block in range(1,blocks+1):
        directions=[names,names[::-1]] if block%2 else [names[::-1],names]
        for client,server in directions:
            for pair in range(1,samples+1):
                for policy in ((-1,10) if pair%2 else (10,-1)):
                    result.append(dict(name=f'b{block:02d}-{client}-to-{server}-pair{pair:02d}-'+('10us' if policy==10 else 'default'),
                        block=block,pair=pair,client=client,server=server,cpu_latency_us=policy,status='pending',attempts=[]))
    return result


def trial(work,item,state,trace=False):
    from experiments.analysis.analyze_latency import trace_rows
    hosts=state['hosts'];machines={'hypervisor-'+name:(h['target'],True,h['interface']) for name,h in hosts.items()}
    sessions={};holders=[]
    save_json(work/'hosts-before.json',audit_hosts(state))
    try:
        holders=requests(item['cpu_latency_us'],work/'cpu-latency',machines=machines)
        validate_policy(holders,'optimized' if item['cpu_latency_us']==10 else 'baseline')
        if trace:
            for name,h in hosts.items():
                sessions[name]=TraceSession(h['target'],dict(domain=None,tunnel=h['interface'],devices=[h['interface']],duration=15,host_baseline=True),work/'traces'/name)
            for name,session in sessions.items():
                session.ready.wait(100)
                if not any(r['kind']=='ready' for r in session.records):raise RuntimeError('Tracer did not attach: '+name)
            for session in sessions.values():session.start()
        client,server=hosts[item['client']],hosts[item['server']]
        specification=dict(source=client['ip'],destination=server['ip'],interface=client['interface'],port=state['port'],duration=30 if trace or item['block']==0 else state['duration'],fields=FIELDS)
        result=json.loads(remote(GENERATED/'ssh_config',client['target'],['sudo','-n','python3','-c',RUN,json.dumps(specification)]))
        save_json(work/'raw.json',result);(work/'console.log').write_text(result['stdout']+'\n'+result['stderr'])
        if result['exit_code']!=0:raise RuntimeError('netperf failed; inspect raw.json')
        for edge in ('before','after'):
            expected=state['host_reference'][item['client']]
            if result[edge]['boot_id']!=expected['boot_id'] or result[edge]['kernel']!=expected['kernel']:raise RuntimeError('Host boot/kernel changed')
        validate_policy(holders,'optimized' if item['cpu_latency_us']==10 else 'baseline')
        metrics=parse_output(result['stdout']);save_json(work/'metrics.json',metrics)
    finally:
        failures=[]
        for session in sessions.values():
            try:session.stop()
            except Exception as exc:failures.append(str(exc))
        try:close_requests(holders)
        except Exception as exc:failures.append(str(exc))
        if failures:raise RuntimeError('; '.join(failures))
    save_json(work/'hosts-after.json',audit_hosts(state))
    if trace:
        for session in sessions.values():
            final=next((r for r in session.records if r['kind']=='result'),None)
            if session.error or final is None or final['exit_code']!=0:raise RuntimeError('Trace failed')
        save_json(work/'kernel-observations.json',trace_rows(work,dict(mode='physical-host',condition=str(item['cpu_latency_us']))))
    save_json(work/'metadata.json',dict(status='passed',instrumented=trace,quality='diagnostic-trace' if trace else 'development-smoke' if state['smoke'] else 'primary',
        benchmark='netperf TCP_RR',request_bytes=1,response_bytes=1,**{k:v for k,v in item.items() if k not in ('status','attempts')}))


def execute(directory,state):
    leases=[];state.update(status='running',pid=os.getpid(),phase='physical-host-preflight');state.pop('error',None);write_manifest(directory,state)
    try:
        for name,h in state['hosts'].items():
            if state['install_netperf']:
                remote(GENERATED/'ssh_config',h['target'],['sudo','-n','env','DEBIAN_FRONTEND=noninteractive','apt-get','update'])
                remote(GENERATED/'ssh_config',h['target'],['sudo','-n','env','DEBIAN_FRONTEND=noninteractive','apt-get','install','-y','netperf'])
            lease=Lease(h['target'],dict(address=h['address'],interface=h['interface'],mtu=1500,port=state['port'],temporary_addresses=state['temporary_addresses'],lifetime=state['lease_seconds']),directory/('lease-'+name+'-'+stamp()))
            leases.append(lease);lease.ready.wait(45)
            ready=next((r for r in lease.records if r['kind']=='ready'),None)
            if ready is None:raise RuntimeError('Physical host lease not ready: '+name)
            reference={k:ready[k] for k in ('kernel','boot_id')}
            if state['host_kernel'] and ready['kernel']!=state['host_kernel']:raise RuntimeError('Wrong physical host kernel')
            if reference!=state.setdefault('host_reference',{}).setdefault(name,reference):raise RuntimeError('Host changed across attempts')
        if len({r['boot_id'] for r in state['host_reference'].values()})!=2:
            raise ValueError('Physical baseline endpoints resolve to the same host')
        for step in state['plan']:
            if step['status']=='passed':continue
            if any(l.process.poll() is not None for l in leases):raise RuntimeError('Server/address lease expired')
            work=directory/(step['name']+f'-attempt-{len(step["attempts"])+1}');work.mkdir()
            attempt=dict(directory=work.name,status='running');step['attempts'].append(attempt);step['status']='running';state['phase']=step['name'];write_manifest(directory,state)
            try:
                trial(work,step,state);attempt['status']=step['status']='passed'
            except BaseException as exc:
                attempt.update(status='failed',error=str(exc));step['status']='failed';raise
            finally:write_manifest(directory,state)
        if state['traces']:
            state['phase']='separate-wakeup-traces';write_manifest(directory,state)
            names=list(state['hosts'])
            for client,server in (names,names[::-1]):
                for policy in (-1,10):
                    group=directory/f'diagnostic-{client}-{policy}-{stamp()}';group.mkdir()
                    item=dict(client=client,server=server,cpu_latency_us=policy,block=0,pair=0,name='diagnostic')
                    for label in ('reference-before','trace','reference-after'):
                        work=group/label;work.mkdir();trial(work,item,state,trace=label=='trace')
                        if label!='trace':
                            path=work/'metadata.json';meta=json.loads(path.read_text());meta['quality']='diagnostic-reference';save_json(path,meta)
        state.update(status='passed',phase='complete')
    except BaseException as exc:state.update(status='failed',error=str(exc),phase='failed')
    finally:
        errors=[]
        for lease in reversed(leases):
            try:lease.stop()
            except BaseException as exc:errors.append(str(exc))
        state['restoration']=dict(status='failed' if errors else 'passed',errors=errors)
        if errors:state['status']='failed'
        write_manifest(directory,state)
    if state['status']!='passed':raise RuntimeError(state.get('error') or str(state['restoration']))


def stamp():return datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--blocks',type=int,default=3);p.add_argument('--samples',type=int,default=5);p.add_argument('--duration',type=int,default=30)
    p.add_argument('--host-kernel');p.add_argument('--address',action='append',default=[],metavar='NODE=CIDR');p.add_argument('--port',type=int,default=12874);p.add_argument('--lease-seconds',type=int,default=14400)
    p.add_argument('--temporary-addresses',action='store_true');p.add_argument('--install-netperf',action='store_true');p.add_argument('--traces',action='store_true')
    p.add_argument('--dry-run',action='store_true');p.add_argument('--smoke',action='store_true');p.add_argument('--background',action='store_true')
    p.add_argument('--output',type=Path);p.add_argument('--resume',type=Path)
    args=p.parse_args()
    if args.smoke:args.blocks,args.samples,args.duration=1,1,3
    elif args.blocks<3 or args.samples<3 or not 15<=args.duration<=120:p.error('Use >=3 blocks/repetitions, duration 15–120s, or --smoke')
    if not 1024<=args.port<=65535 or not 60<=args.lease_seconds<=43200:p.error('Invalid port or lease lifetime')
    if args.resume and args.output:p.error('Choose output or resume')
    hashes={str(f.relative_to(ROOT)):hashlib.sha256(f.read_bytes()).hexdigest() for f in source_files()}
    digest=hashlib.sha256((ROOT/'infrastructure/config.json').read_bytes()+(GENERATED/'experiment_hypervisors.json').read_bytes()).hexdigest()
    if args.resume:
        directory=args.resume.resolve();state=json.loads((directory/'collection.json').read_text())
        if state['study_type']!='physical-host-baseline' or state['source_sha256']!=hashes or state['config_sha256']!=digest or state['status']!='failed':raise ValueError('Resume requires unchanged stopped failed collection')
    else:
        directory=(args.output or run_root(args.smoke)/('host-baseline-'+stamp())).resolve();hosts=endpoints()
        for value in args.address:
            name,sep,address=value.partition('=')
            if not sep or name not in hosts:raise ValueError('Address override must be NODE=CIDR for a configured host')
            ip=ipaddress.IPv4Interface(address)
            hosts[name].update(address=str(ip),ip=str(ip.ip))
        if len({h['ip'] for h in hosts.values()})!=2:raise ValueError('Experiment addresses must differ')
        state=dict(kind='extended-study',study_type='physical-host-baseline',status='pending',phase='pending',hosts=hosts,
            plan=plan(args.blocks,args.samples,list(hosts)),duration=args.duration,smoke=args.smoke,traces=args.traces,
            port=args.port,lease_seconds=args.lease_seconds,host_kernel=args.host_kernel,temporary_addresses=args.temporary_addresses,
            install_netperf=args.install_netperf,source_sha256=hashes,config_sha256=digest)
    print('Study:',directory,flush=True)
    if args.dry_run:print(json.dumps(state,indent=2));return
    if not args.resume and not args.smoke and not args.host_kernel:p.error('Primary requires audited --host-kernel')
    validate_final_output(directory,state['smoke'])
    with (GENERATED/'collection.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if any((GENERATED/n).exists() for n in ('path-control.json','forwarding-control.json')):raise ValueError('Restore temporary controls first')
        if not args.resume:
            directory.mkdir(parents=True,exist_ok=False)
            for name in hashes:
                dest=directory/'source'/name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes((ROOT/name).read_bytes())
        write_manifest(directory,state)
        if args.background:
            state['status']='starting';write_manifest(directory,state);sys.stdout.flush();pid=os.fork()
            if pid:(directory/'pid').write_text(str(pid)+'\n');print('Started PID',pid);return
            os.setsid()
            with (directory/'collection.log').open('a') as log,open(os.devnull) as null:
                os.dup2(log.fileno(),1);os.dup2(log.fileno(),2);os.dup2(null.fileno(),0)
                signal.signal(signal.SIGTERM,lambda *_:sys.exit('Host baseline terminated'));execute(directory,state)
        else:execute(directory,state)


if __name__=='__main__':main()
