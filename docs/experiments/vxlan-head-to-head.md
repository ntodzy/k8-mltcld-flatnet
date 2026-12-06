# Final architecture placement and attachment study

Use this guide for **fresh final runs**. Prior measurements are archived under
`results/previous/`; the [historical impact report](../vxlan-head-to-head-impact-report.md)
records the original three-architecture collection. The newer native/host-macvtap
extension has one accepted rebuild block, not a completed final cohort.

The final default is eight architectures, each baseline and full package:

| Architecture | Baseline mode | Optimized mode |
|---|---|---|
| Native/macvtap | direct-1450 | direct-1450-bpf |
| [Native/bridge](native-bridge-1450.md) | native-bridge-1450 | native-bridge-bpf-1450 |
| Cilium VXLAN/macvtap | vxlan | vxlan-bpf |
| Cilium VXLAN/TAP bridge | vxlan-bridge | vxlan-bridge-bpf |
| Custom Linux guest VXLAN/macvtap | vm-vxlan-1450 | vm-vxlan-bpf-1450 |
| [Custom Linux guest VXLAN/bridge](vm-vxlan-bridge-1450.md) | vm-vxlan-bridge-1450 | vm-vxlan-bridge-bpf-1450 |
| Host VXLAN/TAP bridge | host-vxlan-1450 | host-vxlan-routing-bpf-1450 |
| Host VXLAN/macvtap | host-vxlan-macvtap-1450 | host-vxlan-macvtap-bpf-1450 |

The custom guest tunnel is distinct from Cilium's own overlay. The Cilium bridge
attaches TAPs to the physical LAN without a host tunnel; the host bridge attaches
TAPs to `cs740hvx`. Host macvtap attaches directly to that managed VXLAN device.
Management networking and base deployment settings remain preserved; generated
configs select experiment attachments.

## Profiles and controls

Baseline uses one experiment NIC queue, original broad vhost masks, default
physical-host CPU idle policy, normal offloads, and the existing Cilium/kube-proxy
baseline. It does **not** disable Cilium's ordinary BPF datapath. Optimized uses
two queues, the existing NUMA-aware vhost affinity policy, temporary 10 µs idle QoS
requests on both physical hosts, kube-proxy replacement, BPF masquerading, and
supported BPF guest forwarding. The Cilium variants retain tunnel routing; the
provider variant retains native routing in the guest. Actual routing status is
checked. The custom physical-host TC shortcut, frequency changes, busy polling,
NIC coalescing changes, and experimental offload changes are excluded.

Pod MTU is 1450 and physical MTU 1500 throughout. Cilium tunnel guests and their
direct bridges need transport MTU 1500; host-tunnel guests/bridge use MTU 1450.
This transport difference is intentional and is recorded. `worker-1` is the
client and `worker-2` the server, on different hypervisors. VM allocations,
physical NIC settings, versions, TCP sizes and four-stream count are held fixed.

Comparisons include native and custom guest bridge versus macvtap, matched-bridge host versus custom guest, and attachment (Cilium bridge vs macvtap), placement with
matching attachment (host VXLAN vs Cilium bridge), and complete architecture
(host VXLAN vs Cilium macvtap). This is a fixed-cluster performance study, not a
tenant isolation, migration, failure-recovery, contention or scaling evaluation.

## Development validation

From the repository root:

```bash
# Print the schedule without making changes or connecting to the hosts.
python3 experiments/studies/head_to_head.py --smoke --dry-run

# Resets/rebuilds the cluster for all sixteen cells. One block, one repetition,
# three seconds for each of RR, single-stream and four-stream throughput.
python3 experiments/studies/head_to_head.py --smoke --background
```

Every smoke collection and workload metadata is labeled `development-smoke`.
Short measurements validate execution and reporting; they are not performance
evidence and must not enter the paper's primary results.

## Primary collection

```bash
# Three blocks × sixteen cells × five repetitions × three workloads × two scopes.
python3 experiments/studies/head_to_head.py --background

# Optional shorter primary schedule: retain independent rebuilds, reduce trials.
python3 experiments/studies/head_to_head.py --samples 3 --background
```

After a supported starting mode has been set up, no manual reset between cases is required: the coordinator calls `setup.py MODE --reset`
for every cell, sets and verifies queues, rediscovers vhost tasks, applies
affinity, and validates the packet path before collecting primary observations.
It requires a starting mode from the table and restores that architecture's
**baseline**, rather than preserving an arbitrary pre-existing optimized state.
Defaults are three independent rebuild blocks and five 30-second repetitions
of each workload in each scope: **1,440 ordinary invocations in 48 rebuilt cases**.
Worker-1 → worker-2 crosses physical hosts; worker-3 → worker-2 stays between
separate VMs on host 2. Both are batched within the same configuration. Scope
order reverses by repetition/block, and workload order rotates. The saved seeded
configuration order rotates across blocks; three blocks do not fully balance
all sixteen configuration positions. Benchmark time alone is twelve hours; rebuilds,
validation, diagnostics and retries add substantial time. There is no guaranteed
reservation-duration fit.

Use `--scopes cross-host` for 720 invocations, or `--architectures NAME ...` to
select explicit architectures. All participating workers get matching queue and
affinity settings; this does not make the architecture networking CPU budgets
identical. Cross-host and same-host CPU summaries monitor their actual endpoints.

Each invocation gets identical diagnostics on both endpoint guests and their
hypervisor(s), plus an idle-policy holder (including a no-op default holder).
Boot, kernel, queue, affinity, interface, coalescing and offload snapshots guard
against drift within a configuration. Idle QoS is held only around the workload
invocation and verified on both application and restoration; it is not a CPU
frequency setting or a latency guarantee. Host/guest CPU utilization is observed;
power consumption is not measured.

Each cell also has a **separate excluded validation benchmark**: bounded physical
egress captures on both hypervisors prove benchmark Pod TCP inside the expected
VXLAN port, absence of nested UDP encapsulation, no observed IP fragmentation,
and full-size inner traffic. A DF ping tests the outer transport MTU. Guest
tunnel devices and host bridge membership establish placement. Egress captures
can contain GSO super-packets, so captured lengths are not exact wire lengths.
The custom host TC program and intrusive kernel tracing are not needed here.
Capture filters select inner IPv4 TCP between the two workers' live Pod CIDRs
before applying the 2,000-packet limit; node/control-plane traffic must not fill
that cap during pod startup. The parser then requires the exact benchmark Pod
IP pair. These offsets assume the untagged inner Ethernet/IPv4 VXLAN used here.

## Status, failures, and resume

The start command prints its result directory. Use that exact directory:

```bash
python3 experiments/controls/status.py --directory results/final/primary/vxlan-head-to-head-TIMESTAMP
python3 experiments/controls/status.py --directory results/final/primary/vxlan-head-to-head-TIMESTAMP --watch --interval 300

# New attempt for an unfinished cell; passed cells are retained.
python3 experiments/studies/head_to_head.py --resume results/final/primary/vxlan-head-to-head-TIMESTAMP --background
```

Each cell is an atomic attempt. A failure retries that entire cell, including a
fresh reset; partial workloads from the failed attempt are retained but excluded.
Primary resume rejects deployment/source changes; a bug fix requires a new
primary collection, so passed observations cannot silently mix implementations.
For development smoke only, a deliberate bug-fix resume is available:

```bash
python3 experiments/studies/head_to_head.py --resume results/final/primary/vxlan-head-to-head-TIMESTAMP \
  --accept-smoke-source-change --background
```

This retains earlier source snapshots and attempt identities, records a new
source revision, retries the failed cell, and keeps the entire output labeled
development-only. The override is rejected for primary data. Source
copies, hashes, the Git snapshot, settings, setup logs and retry history are saved.
Only one collection may own the shared lock. SIGTERM/SIGINT trigger cleanup;
hard kills cannot guarantee immediate affinity restoration, although idle leases
expire automatically. Do not start competing setup/collection commands.

Affinity is restored before queues replace vhost tasks. The workflow attempts
baseline architecture restoration on success, failure, or interruption and records
its verification separately. A restoration failure makes the collection failed;
inspect `collection.json` and the restoration directory before further work.

## Report and master chart

```bash
python3 experiments/analysis/analyze_head_to_head.py results/final/primary/vxlan-head-to-head-TIMESTAMP \
  --output results/final/primary/vxlan-head-to-head-TIMESTAMP/analysis
```

Install `experiments/requirements-analysis.txt` in your analysis environment for
SVG/PNG charts, or add `--no-plots` for tables/CSV/JSON only. Output directories
must be new. `--partial` labels an incomplete report explicitly and includes
only fully passed cells. Smoke reports carry a prominent development warning.

The master table groups baseline/optimized mean RR latency, P99, single-stream
and four-stream throughput. Figures show rebuild means and between-rebuild SD.
Raw observations and within-boot SD remain available, but repetitions are first
averaged within each rebuild; independent rebuild means receive equal weight.
P99 is an average of invocation P99 values, not a pooled transaction percentile.
Contrasts retain block identity and report absolute/percentage changes for
profile, attachment and placement comparisons. CPU busy-core observations for
guests and hosts retain workload identity in CSV/JSON. Physical-host CPU totals
already include VM execution; guest and host CPU values must not be added
together as independent costs.

Optimized-versus-baseline measures a package, not each setting's independent
effect. Equal attachment types reduce confounding but do not make all forwarding
steps identical. Conclusions must remain scoped to this hardware and workload.
RR and throughput are separate workloads in the same configuration; this study
does not measure request latency during concurrent throughput saturation.

## Same-host controls and TX/RX trace tables

Same-host cases require a separate excluded warm-up and bulk validation:
physical egress capture must contain no matching plain/encapsulated Pod TCP,
and physical hardware TX bytes must stay below 1% of estimated benchmark bytes.
The latter includes background traffic. Attachment audits cover both endpoints.
Failing these checks rejects the case; placement alone is not off-link proof.

The analyzer exports **B1 cross-host** (`table-B.*`) and **B2 same-host**
(`table-B2.*`) independently, with scopes retained in raw rows and contrasts.
Same-host CPU sums one physical host / two guests, cross-host sums two / two.
Host VXLAN may switch locally without encapsulation; guest overlays can still
tunnel. Thus local results describe complete architectures, not isolated VXLAN
cost. This is distinct from two Pods in the same Kubernetes VM.

```bash
python3 experiments/cli.py plan placement --traces
python3 experiments/cli.py run placement --smoke --traces --background
# After smoke and restoration pass:
python3 experiments/cli.py run placement --traces --background
```

`--traces` adds separate 30-second RR diagnostics with a bounded 15-second trace
and adjacent untraced references, separately for each scope. Guest and hypervisor
tracers include TX, decapsulation, vhost `handle_rx`, supported backend receive
calls and TCP receive callbacks. On the colocated host both VMs' managed tasks
are tracked. Unsupported symbols and zero-hit probes are explicit.

Table E has E1 TX, E2 RX and E3 scheduler/wake-up/handoff panels. Each final
column is observed instrumented RR, never a sum of overlapping callbacks.
No per-request cross-machine critical-path timeline is claimed. See
[all final tables and interpretation limits](../final-report-tables.md).

All new receive/same-host paths require live smoke verification. Source refactoring
and archived layout are intentional breaks from prototype compatibility; do not
resume a previous primary collection with these sources.

### Reduced diagnostic coverage and independent diagnostic collection

`--trace-blocks 1 --trace-scopes cross-host` restricts separate diagnostics while
primary measurements retain their selected blocks and scopes. Add
`--diagnostics-only --traces` for a collection containing path validation and
trace/reference runs, with no ordinary performance samples. These diagnostic
collections cannot supply primary throughput or latency estimates.

The December 5 remaining-run schedule prioritizes optimization isolation
(three repetitions, 30 seconds, mandatory separate diagnostics), then remaining
block-1 cross-host placement diagnostics, then remaining placement primary cases
(three repetitions, 30 seconds, both scopes, without duplicated tracing).
Completed five-repetition placement cases retain their original identities and
sample counts. Repetitions share a configuration/boot; independent blocks and
configuration changes still rebuild. The running old case finishes before the
coordinator verifies cleanup and creates new source snapshots and continuation
manifests. No additional smoke/pilot collection is scheduled.
