#!/usr/bin/env python3
"""Direct guest-IP bridge controls, without a Cilium or Pod datapath."""
import argparse
import base64
import concurrent.futures
import datetime
import fcntl
import json
import math
from pathlib import Path
import re
import statistics
import subprocess
import sys
import time
import traceback
import xml.etree.ElementTree as ET

if __package__ in (None, ''):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from experiments.shared.common import ROOT, GENERATED, guests, ssh_command, save_json
from experiments.controls import affinity, setup
from experiments.shared.cpu_latency import requests, close_requests
from experiments.studies import host_baseline as base
from experiments.studies.head_to_head import host_audit, restore_affinity, validate_policy

VMS = ('worker-1', 'worker-2', 'worker-3')
# Group queue settings to avoid unnecessary VM restarts. Repetitions reuse state.
CASES = (('native', 'baseline'), ('host-vxlan', 'baseline'),
         ('host-vxlan', 'optimized'), ('native', 'optimized'))
AUDIT = r'''
import json,subprocess
from pathlib import Path
def cmd(*args):return subprocess.check_output(args,text=True)
bpf=json.loads(cmd('bpftool','-j','net'))
if any(e.get(k) for e in bpf for k in ('xdp','tc','tcx','netfilter')):raise RuntimeError('Network BPF programs remain attached')
tc={d:cmd('tc','filter','show','dev','experiment',d) for d in ('ingress','egress')}
if any(v.strip() for v in tc.values()):raise RuntimeError('Experiment TC filters remain attached')
if subprocess.run(['systemctl','is-active','--quiet','kubelet']).returncode==0:raise RuntimeError('Kubelet is still active')
print(json.dumps(dict(boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),
 bpf=bpf,tc=tc,links=json.loads(cmd('ip','-j','-d','link')),addresses=json.loads(cmd('ip','-j','-4','addr')),
 channels=cmd('ethtool','-l','experiment'),qdisc=cmd('tc','-s','-j','qdisc','show','dev','experiment'),netperf=cmd('netperf','-V'))))
'''
STREAM = r'''
import concurrent.futures,json,subprocess,sys,time
from pathlib import Path
s=json.loads(sys.argv[1])
routes=json.loads(subprocess.check_output(['ip','-j','route','get',s['destination'],'from',s['source']],text=True))
if len(routes)!=1 or routes[0].get('dev')!='experiment':raise RuntimeError('Unexpected benchmark route')
argv=['netperf','-4','-H',s['destination'],'-L',s['source'],'-p',str(s['port']),'-l',str(s['duration']),'-f','m','-t','TCP_STREAM','--','-o','THROUGHPUT,THROUGHPUT_UNITS']
def run(i):
 start=time.monotonic();r=subprocess.run(argv,text=True,capture_output=True,timeout=s['duration']+45)
 return dict(stream=i,argv=argv,started=start,finished=time.monotonic(),exit_code=r.returncode,stdout=r.stdout,stderr=r.stderr)
boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip()
with concurrent.futures.ThreadPoolExecutor(max_workers=s['streams']) as pool:results=list(pool.map(run,range(s['streams'])))
if boot!=Path('/proc/sys/kernel/random/boot_id').read_text().strip():raise RuntimeError('Guest boot changed')
print(json.dumps(dict(routes=routes,boot_id=boot,streams=results)))
'''
CAPTURE = r'''
import base64,json,subprocess,sys,tempfile,time
from pathlib import Path
with tempfile.TemporaryDirectory() as d:
 p=Path(d)/'path.pcap'
 with tempfile.TemporaryFile(mode='w+') as err:
  child=subprocess.Popen(['tcpdump','-U','-n','-i',sys.argv[1],'-w',str(p),'icmp or udp port 4789'],stdout=err,stderr=err)
  try:
   time.sleep(1)
   if child.poll() is not None:raise RuntimeError('tcpdump could not start')
   print('ready',flush=True);time.sleep(5)
  finally:
   child.terminate();child.wait(timeout=10)
  err.seek(0);errors=err.read()
 r=subprocess.run(['tcpdump','-nn','-r',str(p)],text=True,capture_output=True)
 if r.returncode:raise RuntimeError(r.stderr)
 print(json.dumps(dict(pcap=base64.b64encode(p.read_bytes()).decode(),decoded=r.stdout,stderr=errors)),flush=True)
'''


def stream_metrics(raw):
    values = []
    for flow in raw['streams']:
        if flow['exit_code']:
            raise RuntimeError('TCP_STREAM failed: ' + flow['stderr'])
        for line in reversed(flow['stdout'].splitlines()):
            fields = line.strip().split(',')
            if len(fields) != 2:
                continue
            try:
                value = float(fields[0])
            except ValueError:
                continue
            if fields[1].strip() != '10^6bits/s' or not math.isfinite(value) or value <= 0:
                raise ValueError('Unexpected TCP_STREAM throughput or units: ' + line)
            values.append(value / 1000)
            break
        else:
            raise ValueError('Missing TCP_STREAM CSV')
    overlap = min(f['finished'] for f in raw['streams']) - max(f['started'] for f in raw['streams'])
    return dict(gbps=sum(values), per_stream_gbps=values, simultaneous_seconds=overlap)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--duration', type=int, default=30)
    parser.add_argument('--repetitions', type=int, default=3)
    args = parser.parse_args()
    if args.duration < 1 or args.repetitions < 1:
        parser.error('Duration and repetitions must be positive')
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=False)
    config = json.loads((ROOT / 'infrastructure/config.json').read_text())
    inventory = guests(GENERATED / 'guest_inventory.json')
    settings = {v['name']: (h, v) for h in config['hypervisors'] for v in h['vms']}
    ips = {vm: settings[vm][1]['ipv4_address'].split('/')[0] for vm in VMS}
    if inventory['worker-1']['hypervisor'] == inventory['worker-2']['hypervisor'] or inventory['worker-3']['hypervisor'] != inventory['worker-2']['hypervisor']:
        raise ValueError('Unexpected cross-host/same-host endpoint placement')
    pairs = (('cross-host', 'worker-1', 'worker-2'), ('same-host', 'worker-3', 'worker-2'))
    state = dict(status='starting', started_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                 duration=args.duration, repetitions=args.repetitions, total=24*args.repetitions,
                 guest_mtu=1450, physical_mtu=1500, endpoints=ips, cases=CASES,
                 purpose='Direct guest-IP TCP, no Cilium/Pod forwarding; exploratory single testbed', results=[])
    locks = []
    mutated = False

    def save():
        save_json(out / 'status.json', state)

    def remote(target, argv, timeout=90):
        r = subprocess.run(ssh_command(GENERATED / 'ssh_config', target, argv), text=True, capture_output=True, timeout=timeout)
        if r.returncode:
            raise RuntimeError(target + ': ' + r.stderr + r.stdout)
        return r.stdout

    def fabric(name, work):
        work.mkdir(parents=True, exist_ok=True)
        inv = setup.hypervisor_inventory(config, 'bridge-1450' if name == 'native' else 'host-vxlan-1450', GENERATED / 'ssh_config', '10.75.0.0/24')
        save_json(work / 'inventory.json', inv)
        for play in ('experiment-underlay', 'direct-bridge' if name == 'native' else 'host-vxlan'):
            argv = ['ansible-playbook', '-i', str(work / 'inventory.json'), str(ROOT / 'infrastructure/ansible/playbooks' / (play + '.yml'))]
            with (work / (play + '.log')).open('w') as log:
                r = subprocess.run(argv, stdout=log, stderr=subprocess.STDOUT, timeout=240)
            if r.returncode:
                raise RuntimeError('Fabric setup failed: ' + str(work / (play + '.log')))

    def queues(count, work):
        work.mkdir(parents=True, exist_ok=True)
        restore_affinity(work, VMS)
        agent = (ROOT / 'experiments/controls/queue_agent.py').read_text()
        for vm in VMS:
            h, v = settings[vm]
            result = json.loads(remote('cs740-' + h['name'] + '-jump', ['sudo', '-n', 'python3', '-c', agent, vm, v['mac_address'], str(count)], timeout=180))
            save_json(work / (vm + '.json'), result)
            deadline = time.monotonic() + 300
            while True:
                try:
                    text = remote(vm, ['sudo', '-n', 'ethtool', '-l', 'experiment'], timeout=25)
                    current = re.search(r'Combined:\s*(\d+)', text.split('Current hardware settings:')[-1])
                    if current is None:
                        raise RuntimeError('Missing combined channel count')
                    if int(current[1]) != count:
                        remote(vm, ['sudo', '-n', 'ethtool', '-L', 'experiment', 'combined', str(count)])
                    break
                except (RuntimeError, subprocess.TimeoutExpired):
                    if time.monotonic() > deadline:
                        raise
                    time.sleep(3)

    def audit(work, name, profile):
        data = {vm: json.loads(remote(vm, ['sudo', '-n', 'python3', '-c', AUDIT])) for vm in VMS}
        host = host_audit(VMS)
        save_json(work / 'guests.json', data)
        save_json(work / 'hypervisors.json', host)
        for vm in VMS:
            links = {x['ifname']: x for x in host[vm]['links']}
            phy = links[settings[vm][0]['network']['source']]
            if phy['mtu'] != 1500 or links['cs740br']['mtu'] != 1450:
                raise ValueError('Unexpected physical/bridge MTU')
            attached = phy.get('master') in ('cs740br', links['cs740br']['ifindex'])
            if attached != (name == 'native'):
                raise ValueError('Physical bridge membership does not match selected fabric')
            if name == 'host-vxlan' and links['cs740hvx'].get('master') not in ('cs740br', links['cs740br']['ifindex']):
                raise ValueError('VXLAN is not a bridge port')
            xml = ET.fromstring(host[vm]['xml'])
            interface = next(x for x in xml.findall('./devices/interface') if x.find('mac').get('address') == settings[vm][1]['mac_address'])
            if interface.get('type') != 'bridge' or interface.find('source').get('bridge') != 'cs740br':
                raise ValueError('VM experiment NIC is not on managed bridge')
            expected = 2 if profile == 'optimized' else 1
            channels = re.search(r'Combined:\s*(\d+)', data[vm]['channels'].split('Current hardware settings:')[-1])
            if channels is None or int(channels[1]) != expected:
                raise ValueError('Live guest queue count differs from profile')
            guest_link = next(x for x in data[vm]['links'] if x['ifname'] == 'experiment')
            if guest_link['mtu'] != 1450:
                raise ValueError('Guest MTU differs from matched design')
            masks = list(host[vm]['vhost'].values())
            if not masks or any((len(m) != 1 if profile == 'optimized' else len(m) <= 1) for m in masks):
                raise ValueError('Vhost placement differs from profile')
        return data

    def path_check(work, name, scope, client, server):
        remote(client, ['ping', '-n', '-I', 'experiment', '-M', 'do', '-s', '1422', '-c', '3', '-W', '3', ips[server]])
        captures = []
        try:
            for h in config['hypervisors']:
                p = subprocess.Popen(ssh_command(GENERATED / 'ssh_config', 'cs740-' + h['name'] + '-jump', ['sudo', '-n', 'python3', '-u', '-c', CAPTURE, h['network']['source']]), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
                captures.append((h['name'], p))
                if p.stdout.readline().strip() != 'ready':
                    raise RuntimeError('Physical path capture failed to start')
            remote(client, ['ping', '-n', '-I', 'experiment', '-M', 'do', '-s', '1422', '-c', '5', '-i', '0.2', '-W', '3', ips[server]])
            evidence = []
            for label, p in captures:
                stdout, stderr = p.communicate(timeout=20)
                if p.returncode:
                    raise RuntimeError('Capture failed: ' + stderr)
                record = json.loads(stdout)
                (work / (scope + '-' + label + '.pcap')).write_bytes(base64.b64decode(record.pop('pcap')))
                save_json(work / (scope + '-' + label + '-capture.json'), record)
                matched = [line for line in record['decoded'].splitlines() if ips[client] in line and ips[server] in line and 'ICMP echo' in line]
                if scope == 'same-host' and matched:
                    raise RuntimeError('Same-host benchmark probe appeared on physical NIC')
                if scope == 'cross-host' and not matched:
                    raise RuntimeError('Cross-host probe missing from physical capture')
                if scope == 'cross-host' and name == 'host-vxlan' and 'VXLAN' not in record['decoded']:
                    raise RuntimeError('Cross-host tunnel probe missing VXLAN decoding')
                evidence.append(dict(host=label, matching_packets=len(matched)))
            save_json(work / (scope + '-path-proof.json'), evidence)
        finally:
            for _, p in captures:
                if p.poll() is None:
                    p.terminate()
                    p.communicate(timeout=15)

    save()
    try:
        lockpaths = [GENERATED / 'collection.lock', ROOT / 'results/final/orchestration/distributed-20261205/workspaces/current/infrastructure/generated/collection.lock']
        for path in lockpaths:
            if not path.parent.exists():
                continue
            f = path.open('a'); locks.append(f)
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        for name in ('path-control.json', 'forwarding-control.json'):
            if (GENERATED / name).exists():
                raise RuntimeError('Unrestored override: ' + name)
        # Reject an active Cilium/Kubernetes deployment before changing anything.
        initial = {vm: json.loads(remote(vm, ['sudo', '-n', 'python3', '-c', AUDIT])) for vm in VMS}
        save_json(out / 'initial-guests.json', initial)
        save_json(out / 'initial-hypervisors.json', host_audit(VMS))
        for vm in VMS:
            for path in ('netperf', 'netserver'):
                remote(vm, ['which', path])
        state['status'] = 'running'; save()
        mutated = True
        for index, (name, profile) in enumerate(CASES):
            work = out / f'{index+1:02d}-{name}-{profile}'; work.mkdir()
            state['phase'] = work.name + ': setup'; save(); print(state['phase'], flush=True)
            queues(2 if profile == 'optimized' else 1, work / 'queues')
            fabric(name, work / 'fabric')
            if profile == 'optimized':
                affinity.configure('pin', work / 'affinity.json', VMS)
            before = audit(work, name, profile)
            for scope, client, server in pairs:
                path_check(work, name, scope, client, server)
            leases = []; holders = []
            try:
                holders = requests(10 if profile == 'optimized' else -1, work / 'cpu-latency', lifetime=3600)
                validate_policy(holders, profile)
                lease = base.Lease('worker-2', dict(address=settings['worker-2'][1]['ipv4_address'], interface='experiment', mtu=1450, port=12877, temporary_addresses=False, lifetime=3600), work / 'netserver')
                leases.append(lease)
                if not lease.ready.wait(30) or lease.error or not any(r['kind'] == 'ready' for r in lease.records):
                    raise RuntimeError('Benchmark netserver failed to start')
                for scope, client, server in pairs:
                    for rep in range(1, args.repetitions+1):
                        for workload, streams in (('RR', 1), ('Single', 1), ('Four', 4)):
                            tag = f'{scope}-r{rep:02d}-{workload}'
                            state['phase'] = work.name + ': ' + tag; save(); print(state['phase'], flush=True)
                            if any(x.process.poll() is not None for x in holders) or lease.process.poll() is not None:
                                raise RuntimeError('Policy/server lease ended unexpectedly')
                            spec = dict(source=ips[client], destination=ips[server], interface='experiment', duration=args.duration, port=12877, streams=streams, fields=base.FIELDS)
                            raw = json.loads(remote(client, ['sudo', '-n', 'python3', '-c', base.RUN if workload == 'RR' else STREAM, json.dumps(spec)], timeout=args.duration+90))
                            save_json(work / (tag + '-raw.json'), raw)
                            if workload == 'RR':
                                if raw['exit_code']:
                                    raise RuntimeError(raw['stderr'])
                                metrics = base.parse_output(raw['stdout'])
                            else:
                                metrics = stream_metrics(raw)
                                if metrics['simultaneous_seconds'] < args.duration * .95:
                                    raise RuntimeError('Insufficient simultaneous stream duration')
                            state['results'].append(dict(architecture=name, profile=profile, scope=scope, client=client, server=server, repetition=rep, workload=workload, **metrics)); save()
                            print(metrics, flush=True)
                after = work / 'after'; after.mkdir()
                latest = audit(after, name, profile)
                if any(latest[v]['boot_id'] != before[v]['boot_id'] for v in VMS):
                    raise RuntimeError('Guest rebooted within case')
                validate_policy(holders, profile)
            finally:
                errors = []
                for lease in leases:
                    try: lease.stop()
                    except Exception as exc: errors.append(str(exc))
                try: close_requests(holders)
                except Exception as exc: errors.append(str(exc))
                if errors:
                    raise RuntimeError('; '.join(errors))
        state['status'] = 'passed'
    except BaseException as exc:
        state.update(status='failed', error=str(exc)); traceback.print_exc()
    finally:
        if mutated:
            try:
                state['phase'] = 'restoring original bare-VM host VXLAN / one queue'; save()
                queues(1, out / 'restoration-queues')
                fabric('host-vxlan', out / 'restoration-fabric')
                restored = out / 'restoration-audit'; restored.mkdir()
                audit(restored, 'host-vxlan', 'baseline')
                state['restoration'] = 'passed'
            except BaseException as exc:
                state.update(status='failed', restoration='failed', restoration_error=str(exc)); traceback.print_exc()
        state['finished_utc'] = datetime.datetime.now(datetime.timezone.utc).isoformat()
        save()
        rows = []
        for name, profile in CASES:
            for scope, _, _ in pairs:
                samples = [r for r in state['results'] if (r['architecture'], r['profile'], r['scope']) == (name, profile, scope)]
                row = dict(architecture=name, profile=profile, scope=scope)
                for workload, key, label in (('RR', 'mean_us', 'mean_rr_us'), ('RR', 'p99_us', 'p99_rr_us'), ('Single', 'gbps', 'single_gbps'), ('Four', 'gbps', 'four_gbps')):
                    values = [r[key] for r in samples if r['workload'] == workload]
                    if values:
                        row[label] = statistics.mean(values)
                        row[label+'_n'] = len(values)
                        row[label+'_sd'] = statistics.stdev(values) if len(values)>1 else None
                rows.append(row)
        save_json(out / 'summary.json', rows)
        for lock in locks: lock.close()
        print('FINAL', state['status'], state.get('error', ''), flush=True)
    return 0 if state['status'] == 'passed' else 1


if __name__ == '__main__':
    raise SystemExit(main())
