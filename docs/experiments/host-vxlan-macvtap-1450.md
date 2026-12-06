# Host VXLAN with macvtap attachment

This optional experiment attaches each VM's virtio experiment NIC through
macvtap **to the host VXLAN device `cs740hvx`**, rather than to the physical NIC.
There is no experiment Linux bridge. The path is:

```text
Pod → native Cilium in VM → virtio → macvtap → host Linux VXLAN → physical NIC
```

The baseline mode is `host-vxlan-macvtap-1450`; the separate
[BPF guest profile](host-vxlan-macvtap-bpf-1450.md) is
`host-vxlan-macvtap-bpf-1450`. Both use Pod/guest/macvtap/tunnel MTU 1450,
physical MTU 1500, VNI 740 and UDP 4789. Baseline retains kube-proxy and the
original Cilium forwarding profile. Neither mode is in the default eight or
the default six head-to-head cells. Base deployment config and keys are preserved.

**Implemented and checked locally; live libvirt/kernel correctness and
performance remain unverified.** No CloudLab measurements exist for these modes.
Successful local tests do not prove that the deployed libvirt and kernel will
accept macvtap stacked over VXLAN or that the path will perform better.

## Setup and standalone benchmark

Run from the repository root. Existing deployment/generated SSH files are
required. Preview performs no SSH or file changes:

```bash
python3 experiments/controls/setup.py host-vxlan-macvtap-1450 --reset --dry-run
python3 experiments/controls/run.py host-vxlan-macvtap-1450 \
  --client worker-1 --server worker-2 --pod-only --diagnostics --dry-run
```

When CloudLab is available, reset removes workloads/cluster state and reboots
guests while retaining disks and keys:

```bash
python3 experiments/controls/setup.py host-vxlan-macvtap-1450 --reset
python3 experiments/controls/run.py host-vxlan-macvtap-1450 \
  --client worker-1 --server worker-2 --pod-only --diagnostics \
  --samples 5 --duration 30 --streams 4

# Restore the established bridge-based host architecture.
python3 experiments/controls/setup.py host-vxlan-1450 --reset
```

The runner requires cross-host Pod-only traffic, native guest routing, the
matching service/forwarding prerequisites, a non-masqueraded Pod routing CIDR,
no guest tunnel, and both host VXLAN receivers to show activity. Live XML/link
audits require the experiment MAC's macvtap parent to be `cs740hvx`, correct
MTUs and bridge mode, expected VTEPs/flood entries, and no `cs740br`. Attaching
macvtap directly to the physical NIC is rejected as a tunnel bypass.

## Matched bridge versus macvtap collection

Use the coordinator for the baseline/optimized comparison with separate
physical packet-capture path validation, rather than accepting standalone
benchmark success as a complete path proof:

```bash
# Local schedule preview: no remote actions.
python3 experiments/studies/head_to_head.py \
  --architectures host-vxlan host-vxlan-macvtap --dry-run

# LIVE development validation first; never paper evidence.
python3 experiments/studies/head_to_head.py \
  --architectures host-vxlan host-vxlan-macvtap --smoke --background

# LIVE primary collection after smoke/path/restoration checks pass.
python3 experiments/studies/head_to_head.py \
  --architectures host-vxlan host-vxlan-macvtap --background
```

Each architecture gets baseline and optimized profiles: three independent
rebuild blocks × four cells × five repetitions × three workloads = 180 ordinary
30-second invocations. Optimized adds BPF guest services/forwarding, two queues,
NUMA-aware vhost pinning and temporary 10µs physical-host idle QoS. Baseline
normalizes one queue, broad original vhost masks and default idle policy.
Setup/run of the BPF alias alone does not apply the full package.

The new `host attachment: macvtap vs bridge` contrast compares the two host
architectures within the same profile and rebuild block. Their guest routing,
inner/physical MTUs and tuning are matched. This tests the attachment path while
keeping encapsulation on the host. Add `cilium-macvtap` to the selection for a
new six-cell study comparing Cilium guest VXLAN against both host attachments.
This is still a complete architecture comparison; networking CPU budgets are
not equalized by pinning vhost tasks.

```bash
python3 experiments/studies/head_to_head.py --resume results/vxlan-head-to-head-TIMESTAMP --background
python3 experiments/analysis/analyze_head_to_head.py results/vxlan-head-to-head-TIMESTAMP \
  --output results/vxlan-head-to-head-TIMESTAMP/analysis
```

Saved architecture selections cannot change on resume. Do not add these cases
to the completed November study or pool future results with its rebuilds.
The coordinator uses the existing shared collection lock and restores the
starting architecture's baseline; affinity is restored before queues replace
vhost task IDs. The custom host TC shortcut is not used.

## Device lifetime and restoration

The host tunnel is prepared before VM reconciliation and finalized afterward.
An active macvtap parent is preserved rather than deleted underneath running
VMs. Switching to bridge attachment defers enslaving the tunnel until the old
macvtap children detach; switching to macvtap detaches the tunnel from the
bridge and removes only the empty old bridge after VM reconciliation.
Non-host modes remove the retained tunnel after VMs have switched away.

Libvirt direct interfaces omit the unsupported MTU XML element. Setup reconciles
the live macvtap MTU by managed VM/MAC and the VXLAN parent, then configures the
guest separately. Underlay NIC names and VTEPs come from generated inventory.
If the underlay endpoint changes while macvtap children remain, setup refuses
to replace their parent: first restore a normal bridge-based mode through
`setup.py host-vxlan-1450 --reset`, then change underlay settings and reapply.

Never start competing collectors/setup commands. Restore any temporary
path/forwarding override before changing modes. Inspect a failed collection's
restoration record before proceeding with another measurement.
