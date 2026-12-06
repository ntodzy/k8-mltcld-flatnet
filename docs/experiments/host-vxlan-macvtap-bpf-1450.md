# Host VXLAN over macvtap with BPF guest forwarding

This optional profile retains host VXLAN and direct/macvtap attachment to
`cs740hvx`, with no experiment Linux bridge. It changes guest services/forwarding
to kube-proxy replacement, BPF masquerading and `bpf.hostLegacyRouting=false`.
Guest/Pod/macvtap/tunnel MTU is1450 and physical MTU1500. It is locally prepared,
not live-validated or measured, and remains outside the default mode suite.

From the repository root, using existing SSH/deployment settings:

```bash
# Offline preview.
python3 experiments/controls/setup.py host-vxlan-macvtap-bpf-1450 --reset --dry-run

# LIVE commands for later use: reset removes workloads/state and reboots guests.
python3 experiments/controls/setup.py host-vxlan-macvtap-bpf-1450 --reset
python3 experiments/controls/run.py host-vxlan-macvtap-bpf-1450 \
  --client worker-1 --server worker-2 --pod-only --diagnostics \
  --samples 5 --duration 30 --streams 4

# Restore the original guest profile on the same attachment architecture.
python3 experiments/controls/setup.py host-vxlan-macvtap-1450 --reset

# Or restore the established host bridge attachment and original guest profile.
python3 experiments/controls/setup.py host-vxlan-1450 --reset
```

These standalone commands do not add queues, affinity or idle QoS. Use the
[matched comparison coordinator](host-vxlan-macvtap-1450.md) for the full package,
fresh baseline, separate physical captures, rebuild identities and restoration.
The runner requires live Native/BPF routing and the matching service settings
on both workers. Reset is required to switch prerequisites; no `--reuse-base`
relabeling is supported. No raw TC program is attached to Pod or host devices.
