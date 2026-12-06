#!/usr/bin/env python3
"""Set experiment NIC queue counts without editing Terraform or management NICs."""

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
import re
import subprocess
import time
import xml.etree.ElementTree as ET

from experiments.shared.common import GENERATED, ROOT, guests, remote, save_json


def configure(vms, queues=None, restore=False, output=None):
    hosts = guests(GENERATED / 'guest_inventory.json')
    source = json.loads((ROOT / 'infrastructure/config.json').read_text())
    settings = {vm['name']: vm for host in source['hypervisors'] for vm in host['vms']}
    config = GENERATED / 'ssh_config'
    agent = Path(__file__).with_name('queue_agent.py').read_text()
    records = []
    for vm in vms:
        if vm not in hosts or hosts[vm]['cs740_role'] != 'worker':
            raise ValueError('Queue experiments accept worker VMs only')
        print(f'{vm}: configuring experiment NIC queues ({"restore" if restore else queues})', flush=True)
        records.append(json.loads(remote(config, 'cs740-' + hosts[vm]['hypervisor'] + '-jump',
                       ['sudo', '-n', 'python3', '-c', agent, vm, settings[vm]['mac_address'],
                        'restore' if restore else str(queues)])))
        interface = next(entry for entry in ET.fromstring(records[-1]['after_xml']).findall('./devices/interface')
                         if entry.find('mac').get('address', '').lower() == settings[vm]['mac_address'].lower())
        driver = interface.find('driver')
        expected = int(driver.get('queues', '1')) if driver is not None else 1
        deadline = time.monotonic() + 300
        while True:
            try:
                channels = remote(config, vm, ['sudo', '-n', 'ethtool', '-l', 'experiment'])
                records[-1]['guest_channels'] = channels
                current = channels.split('Current hardware settings:')[-1]
                match = re.search(r'Combined:\s*(\d+)', current)
                if match is None:
                    raise RuntimeError(f'{vm} did not report a combined queue count')
                if int(match[1]) != expected:
                    remote(config, vm, ['sudo', '-n', 'ethtool', '-L', 'experiment', 'combined', str(expected)])
                    channels = remote(config, vm, ['sudo', '-n', 'ethtool', '-l', 'experiment'])
                    records[-1]['guest_channels'] = channels
                    match = re.search(r'Combined:\s*(\d+)', channels.split('Current hardware settings:')[-1])
                    if match is None or int(match[1]) != expected:
                        raise RuntimeError(f'{vm} queue count did not converge to {expected}')
                break
            except (OSError, subprocess.CalledProcessError):
                if time.monotonic() >= deadline:
                    raise RuntimeError(f'{vm} did not return with usable queue settings')
                time.sleep(3)
    controller = next(name for name, host in hosts.items() if host['cs740_role'] == 'controller')
    remote(config, controller, ['sudo', '-n', 'kubectl', '--kubeconfig=/etc/kubernetes/admin.conf',
                                'wait', '--for=condition=Ready', 'nodes', *vms, '--timeout=300s'])
    # A Ready node object can briefly survive a worker restart. Verify the live
    # kubelet exec path and Cilium agent, not only the cached Node condition.
    for vm in vms:
        deadline = time.monotonic() + 300
        while True:
            try:
                pods = json.loads(remote(config, controller, ['sudo', '-n', 'kubectl',
                    '--kubeconfig=/etc/kubernetes/admin.conf', '-n', 'kube-system', 'get',
                    'pods', '-l', 'k8s-app=cilium', '--field-selector', 'spec.nodeName='+vm, '-o', 'json']))
                if len(pods['items']) != 1:
                    raise ValueError('Expected one live Cilium agent')
                remote(config, controller, ['sudo', '-n', 'kubectl',
                    '--kubeconfig=/etc/kubernetes/admin.conf', '-n', 'kube-system', 'exec',
                    pods['items'][0]['metadata']['name'], '--', 'cilium-dbg', 'status', '--brief'])
                break
            except (OSError, ValueError, subprocess.CalledProcessError):
                if time.monotonic() >= deadline:
                    raise RuntimeError(vm+' kubelet/Cilium exec path did not become ready')
                time.sleep(3)
    if output:
        save_json(output, records)
    return records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--vms', nargs='+', default=['worker-1', 'worker-2'])
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--queues', type=int, choices=(1, 2))
    group.add_argument('--restore', action='store_true')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    output = args.output or ROOT / 'results/final/manual' / f'queues-{stamp}.json'
    output.parent.mkdir(parents=True,exist_ok=True)
    if output.exists():
        raise ValueError('Output already exists')
    with (GENERATED / 'collection.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        configure(args.vms, args.queues, args.restore, output)
    print(f'Queue audit saved: {output}')


if __name__ == '__main__':
    main()
