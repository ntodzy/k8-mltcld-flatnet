# Optimized native routing at Pod MTU 1450

This optional control uses native Cilium Pod-IP routing, virtio/macvtap
attachment, Pod MTU 1450, and guest/physical MTU 1500. There is no guest or
hypervisor VXLAN. It is excluded from the default eight modes and from the
head-to-head runner's default six cells.

**Prepared locally; not yet validated or measured on CloudLab.** No optimized
native performance values are available. The earlier `direct-1450` baseline
is an observed reference, not an established optimized performance ceiling.

## Reset, setup and standalone run

Run from the repository root when CloudLab access and the existing deployment
are available. Reset removes workloads and cluster state and reboots guests;
VM disks and SSH keys are preserved.

```bash
# Local preview only: no SSH or configuration writes.
python3 experiments/controls/setup.py direct-1450-bpf --reset --dry-run

# Live commands for later execution.
python3 experiments/controls/setup.py direct-1450-bpf --reset
python3 experiments/controls/run.py direct-1450-bpf --client worker-1 --server worker-2 \
  --pod-only --diagnostics --samples 5 --duration 30 --streams 4

# Restore the original guest forwarding/services configuration.
python3 experiments/controls/setup.py direct-1450 --reset
```

The mode alias enables kube-proxy replacement, BPF masquerading and
`bpf.hostLegacyRouting=false`. The native routing CIDR covers both endpoint
Pod CIDRs, excluding their traffic from source NAT. The runner requires live
Native/BPF status on both endpoint agents and no kube-proxy DaemonSet.
Setup/run alone do **not** apply queues, affinity or CPU idle QoS. Use the
coordinator below for the full package.

## Full baseline/optimized comparison

```bash
# Offline schedule inspection, using existing local deployment/generated files.
python3 experiments/studies/head_to_head.py --architectures native-macvtap --dry-run

# LIVE: first establish the baseline to restore when collection ends.
python3 experiments/controls/setup.py direct-1450 --reset

# LIVE development check: one rebuild block, one repetition, three seconds.
# Its output is development-only and must not enter primary results.
python3 experiments/studies/head_to_head.py --architectures native-macvtap --smoke --background

# LIVE primary collection: run after smoke and restoration pass.
python3 experiments/studies/head_to_head.py --architectures native-macvtap --background
```

Primary defaults give three independent rebuild blocks, two profiles, five
30-second repetitions and three workloads (RR, single and four-stream TCP):
90 ordinary invocations. Every cell resets/rebuilds the cluster. Baseline uses
one queue, broad original vhost masks, default physical-host idle policy and
the original Cilium/kube-proxy profile. Optimized uses two queues, NUMA-aware
vhost pinning, 10 µs CPU latency QoS on both hypervisors during each invocation,
and the BPF services/forwarding profile. Normal offloads remain enabled.

Separate bounded physical-egress captures require original benchmark Pod IPs
in unencapsulated TCP on both hosts, full-size traffic and no observed
fragmentation or benchmark VXLAN on ports 8472/4789. Host/guest interface
audits reject VXLAN/Geneve devices, and a DF ping checks the 1500-byte transport.
These capture benchmarks are excluded from primary measurements. GSO capture
lengths are not exact wire lengths. These checks require live CloudLab access.

The shared collection lock, source/deployment hashes, immutable attempt
history, diagnostics and affinity/queue/idle restoration follow the existing
[head-to-head workflow](vxlan-head-to-head.md). The coordinator restores the
starting architecture's baseline; it does not preserve an arbitrary optimized
starting state. Resume retains the saved architecture selection:

```bash
python3 experiments/studies/head_to_head.py --resume results/vxlan-head-to-head-TIMESTAMP --background
python3 experiments/analysis/analyze_head_to_head.py results/vxlan-head-to-head-TIMESTAMP \
  --output results/vxlan-head-to-head-TIMESTAMP/analysis
```

For a fresh matched comparison with optimized Cilium VXLAN, collect both
architectures in the **same new study**:

```bash
python3 experiments/studies/head_to_head.py \
  --architectures native-macvtap cilium-macvtap --background
```

This uses four cells per rebuild and 180 primary invocations. To include every
existing architecture plus native, explicitly select
`--architectures native-macvtap cilium-macvtap cilium-bridge host-vxlan`
(eight cells, 360 primary invocations). The analyzer uses the recorded selection,
averages within boots before comparing rebuilds and reports each architecture
against the same-block native reference. Comparisons to host VXLAN remain
whole-architecture comparisons because its bridge attachment differs.

Do not append native observations to the completed November 27–28 study or
pool its historical cells with a later collection as matched rebuilds. Any
expected latency or throughput benefit remains a hypothesis until measured.
