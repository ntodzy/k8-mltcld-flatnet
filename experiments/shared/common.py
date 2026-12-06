"""Shared paths and existing SSH access for the experiment scripts."""
import json
from pathlib import Path
import shlex
import subprocess

ROOT = Path(__file__).resolve().parents[2]
GENERATED = ROOT / 'infrastructure/generated'
BPF_MODES = {
    'host-vxlan-bpf-pass-1450': 'host-vxlan-1450',
    'host-vxlan-bpf-1450': 'host-vxlan-1450',
    'vm-vxlan-bpf-legacy-1450': 'vm-vxlan-1450',
    'vm-vxlan-bpf-1450': 'vm-vxlan-1450',
    'vm-vxlan-bridge-bpf-1450': 'vm-vxlan-1450',
    'host-vxlan-routing-legacy-1450': 'host-vxlan-1450',
    'host-vxlan-routing-bpf-1450': 'host-vxlan-1450',
}
HOST_BPF_MODES = ('host-vxlan-bpf-pass-1450', 'host-vxlan-bpf-1450')
VM_BPF_MODES = tuple(m for m in BPF_MODES if m.startswith('vm-'))
CILIUM_VARIANTS = {'vxlan-bridge': 'vxlan', 'vxlan-bpf': 'vxlan', 'vxlan-bridge-bpf': 'vxlan'}
CILIUM_TUNNEL_MODES = ('vxlan',) + tuple(CILIUM_VARIANTS)
NATIVE_VARIANTS = {'direct-1450-bpf': 'direct-1450',
                   'native-bridge-1450': 'direct-1450', 'native-bridge-bpf-1450': 'direct-1450',
                   'bridge-routing-legacy-1450':'bridge-1450','bridge-routing-bpf-1450':'bridge-1450'}
NATIVE_BPF_MODES = ('direct-1450-bpf','native-bridge-bpf-1450','bridge-routing-legacy-1450','bridge-routing-bpf-1450')
VM_BRIDGE_VARIANTS = {'vm-vxlan-bridge-1450':'vm-vxlan-1450',
                      'vm-vxlan-bridge-bpf-1450':'vm-vxlan-1450'}
HOST_MACVTAP_VARIANTS = {'host-vxlan-macvtap-1450': 'host-vxlan-1450',
                         'host-vxlan-macvtap-bpf-1450': 'host-vxlan-1450'}
HOST_MACVTAP_MODES = tuple(HOST_MACVTAP_VARIANTS)
DIRECT_BRIDGE_MODES = ('bridge-1450', 'vxlan-bridge', 'vxlan-bridge-bpf',
                       'native-bridge-1450','native-bridge-bpf-1450','bridge-routing-legacy-1450','bridge-routing-bpf-1450',*VM_BRIDGE_VARIANTS)
GUEST_ROUTING_MODES = VM_BPF_MODES + ('host-vxlan-routing-legacy-1450', 'host-vxlan-routing-bpf-1450',
                                     'vxlan-bpf', 'vxlan-bridge-bpf', 'host-vxlan-macvtap-bpf-1450') + NATIVE_BPF_MODES
VM_VXLAN_MODES = ('vm-vxlan', 'vm-vxlan-1450', 'vm-vxlan-bridge-1450') + VM_BPF_MODES
HOST_VXLAN_MODES = ('host-vxlan', 'host-vxlan-1450') + tuple(m for m,b in BPF_MODES.items() if b == 'host-vxlan-1450') + HOST_MACVTAP_MODES


def base_mode(mode):
    return VM_BRIDGE_VARIANTS.get(mode, HOST_MACVTAP_VARIANTS.get(mode, NATIVE_VARIANTS.get(mode, CILIUM_VARIANTS.get(mode, BPF_MODES.get(mode, mode)))))


def forwarding_profile(mode):
    return ('bpf-legacy' if mode in ('vm-vxlan-bpf-legacy-1450', 'host-vxlan-routing-legacy-1450','bridge-routing-legacy-1450') else
            'bpf' if mode in ('vm-vxlan-bpf-1450', 'host-vxlan-routing-bpf-1450',
                             'vxlan-bpf', 'vxlan-bridge-bpf', 'direct-1450-bpf', 'native-bridge-bpf-1450',
                             'vm-vxlan-bridge-bpf-1450', 'bridge-routing-bpf-1450', 'host-vxlan-macvtap-bpf-1450') else 'baseline')
# Inner IP MTU, guest transport NIC MTU, physical MTU, Cilium MTU override.
# A guest doing encapsulation needs 50 extra bytes on its transport NIC.
MTU_PROFILES = {
    'vxlan': (1450, 1500, 1500, 0),
    'native': (1500, 1500, 1500, 0),
    'vm-local': (1500, 1500, 1500, 0),
    'direct-1450': (1450, 1500, 1500, 1450),
    'vm-vxlan': (1500, 1550, 1550, 1500),
    'host-vxlan': (1500, 1500, 1550, 1500),
    'vm-vxlan-1450': (1450, 1500, 1500, 1450),
    'host-vxlan-1450': (1450, 1450, 1500, 1450),
    'bridge-1450': (1450, 1450, 1500, 1450),
}
CONTROL_MODES = ('bridge-1450',)
MTU_PROFILES.update({mode: MTU_PROFILES[base] for mode, base in BPF_MODES.items()})
MTU_PROFILES.update({mode: MTU_PROFILES[base] for mode, base in CILIUM_VARIANTS.items()})
MTU_PROFILES.update({mode: MTU_PROFILES[base] for mode, base in NATIVE_VARIANTS.items()})
MTU_PROFILES.update({mode: MTU_PROFILES[base] for mode, base in VM_BRIDGE_VARIANTS.items()})
MTU_PROFILES.update({mode: MTU_PROFILES[base] for mode, base in HOST_MACVTAP_VARIANTS.items()})
ALL_MODES = tuple(MTU_PROFILES)
MODES = tuple(mode for mode in ALL_MODES if mode not in CONTROL_MODES and mode not in BPF_MODES
              and mode not in CILIUM_VARIANTS and mode not in NATIVE_VARIANTS and mode not in HOST_MACVTAP_MODES
              and mode not in VM_BRIDGE_VARIANTS)


def mtu_profile(mode):
    return dict(zip(('inner_mtu', 'guest_mtu', 'physical_mtu', 'cilium_mtu'), MTU_PROFILES[mode]))


def guests(path):
    return json.loads(Path(path).read_text())['all']['children']['virtual_machines']['hosts']


def ssh_command(ssh_config, host, argv):
    return ['ssh', '-F', str(Path(ssh_config).resolve()), '-o', 'BatchMode=yes',
            '-o', 'ConnectTimeout=15', host, shlex.join([str(arg) for arg in argv])]


def remote(ssh_config, host, argv):
    result = subprocess.run(ssh_command(ssh_config, host, argv), check=True,
                            text=True, stdout=subprocess.PIPE)
    return result.stdout


def save_json(path, data):
    Path(path).write_text(json.dumps(data, indent=2) + '\n')
