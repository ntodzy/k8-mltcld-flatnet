# Native and host VXLAN optimization attribution

This collection compares every queue, vhost-affinity, guest-forwarding and idle-policy intervention on both host VXLAN/bridge and matched native/bridge. It does not pool the earlier studies or claim a distributed transaction-latency decomposition. No new live results have been collected with this automation.

## Conditions and controls

The endpoint pair is worker-1 → worker-2 on different hypervisors. Both datapaths retain TAP/bridge attachment, guest/Pod MTU 1450 and physical MTU 1500. Host VXLAN adds the managed Linux tunnel; native connects the bridge to the physical LAN and has no tunnel. The native reference is the guest-MTU-1450 bridge control, distinct from the placement study's guest-MTU-1500 native/bridge. Profiles are:

| Profile flag | Host VXLAN mode | Native/bridge mode | Guest prerequisites |
|---|---|---|---|
| original | host-vxlan-1450 | bridge-1450 | Original kube-proxy, masquerading and legacy forwarding |
| legacy | host-vxlan-routing-legacy-1450 | bridge-routing-legacy-1450 | BPF service/masquerading prerequisites; legacy host forwarding |
| bpf | host-vxlan-routing-bpf-1450 | bridge-routing-bpf-1450 | Identical BPF prerequisites; BPF host forwarding |

The default `--design focused` schedule combines the required contrasts rather than repeating every possible combination:

| Profile | Queue pairs | Affinity | Idle policy | Purpose |
|---|---|---|---|---|
| original | 1 | original | default | baseline |
| original | 2 | original | default | queue effect |
| original | 2 | pinned | default | affinity and earlier high-throughput reference |
| original | 1 | original | default | fresh return control |
| legacy | 2 | pinned | default / 10 µs | prerequisite-matched forwarding and idle control |
| bpf | 2 | pinned | default / 10 µs | forwarding × idle, full package |
| bpf | 1 | pinned | 10 µs | queue removal from package |
| bpf | 2 | original | 10 µs | affinity removal from package |

Every row is repeated on both datapaths. This is **48 fresh setup groups and 900 ordinary invocations**: two datapaths × three blocks × ten conditions × five repetitions × three workloads. Benchmark time alone is 7.5 hours; setups, mandatory workload traces and adjacent references add substantial time. Queue/affinity/forwarding comparisons cross fresh setups. Only idle pairs within a setup retain unchanged boots. Workload order rotates and idle order reverses by repetition; original-profile interventions deliberately retain their baseline→queues→affinity→return order. This is not fully balanced randomization.

Table C defaults to the focused matrix above, **not** the full permutation. Use `--design factorial` for the complete queue/affinity/idle matrix: all one/two queue pairs × original/pinned vhost masks × default/10 µs idle, in all three profiles, plus default-idle fresh return controls. Across both datapaths it has 90 setup groups and 2,430 ordinary invocations (20.25 benchmark hours alone). This broader design estimates additional contexts/interactions; it is not required for the focused causal questions. Profile order alternates and intermediate queue/affinity ordering rotates in factorial mode.

Use `--datapaths host-vxlan-bridge` or `--datapaths native-bridge` for an explicit single-path run (450 focused / 1,215 factorial). By default, matching native/VXLAN setup groups run consecutively and reverse path order across conditions. Each group still rebuilds independently. Sources/configuration and datapath selection are saved for resume.

Both designs measure RR, Single Stream and Four Stream separately in each selected condition. `--profiles` further reduces the study but may remove necessary contrasts. Only legacy versus BPF isolates the requested guest forwarding setting with matched prerequisites; original versus BPF changes prerequisites too. Reversals and idle pair identities remain explicit. These controls investigate the earlier 6.43 versus 5.58 Gb/s discrepancy without assuming which setting caused it, and do not isolate service replacement or masquerading individually.

## Prepare the reservation

Run from the repository root. Reuse configured SSH keys; update endpoints through the wizard, then deploy. These commands perform live operations only when explicitly run:

```bash
python3 experiments/controls/configure.py --host node1=HOST1 --host node2=HOST2
infrastructure/deploy.sh --auto-approve apply
python3 experiments/controls/setup.py host-vxlan-1450 --reset
```

Audit the installed guest and physical kernels before selecting the required versions. The new `kernel_guard.py` can select an already installed Ubuntu guest kernel across subsequent worker reboots. It verifies the GRUB layout, keeps a remote recovery record and refuses conflicting/unowned settings. It neither installs a kernel nor reboots a VM. A partially applied operation retains its recovery record and local per-worker audit. It does not disable updates or guarantee that an administrator/package operation will retain the selected kernel files. Primary collection checks the requested versions and invariant fingerprint; it stops on drift rather than accepting a new reference.

```bash
# Replace VERSION with an installed guest kernel, for example 6.8.0-147-generic.
python3 experiments/controls/kernel_guard.py --pin VERSION --output results/kernel-pin-audit.json
# After the experiment session, restore normal boot selection. No automatic reboot.
python3 experiments/controls/kernel_guard.py --restore --output results/kernel-pin-restoration.json
```

Do not change the physical host kernel/boot during a collection. New hardware, versions or measurement sources require a new cohort, not a resume of the historical interrupted study.

## Preview and run

```bash
# Entirely local: no reset, SSH or output directory creation.
python3 experiments/cli.py plan isolation
python3 experiments/cli.py plan isolation --design factorial
python3 experiments/studies/attribution_study.py --profiles original --smoke --dry-run

# Live development validation: one block/repetition, 3-second ordinary tests.
python3 experiments/studies/attribution_study.py --smoke --background

# Live primary: set actual audited versions. Requires >=3 blocks/repetitions.
python3 experiments/studies/attribution_study.py \
  --guest-kernel GUEST_VERSION --host-kernel HOST_VERSION --background

# Smaller prerequisite-matched forwarding/idle study, excluding original profile.
python3 experiments/studies/attribution_study.py --profiles legacy bpf \
  --guest-kernel GUEST_VERSION --host-kernel HOST_VERSION --background
```

The default is three blocks, five repetitions and 30 seconds per workload. Smoke is never primary evidence. Choose live primary only after the smoke and restoration checks pass. The coordinator owns the shared collection lock, checks temporary overrides, saves all source hashes, validates attachment/queue/affinity and kernel invariants, and proves the physical tunnel path with excluded capture benchmarks. Idle policy holders have lease expiry and verified restoration. Affinity restores before queues replace tasks. Final cleanup restores one queue and host-vxlan-1450; inspect restoration status even after a failed measurement.

`queues.py` now verifies the actual kubelet exec/Cilium status path after worker restart in addition to Node Ready. This avoids treating a cached Ready condition as proof that the live worker returned. No result is accepted merely because orchestration started.

```bash
python3 experiments/controls/status.py --directory results/final/primary/attribution-TIMESTAMP
python3 experiments/studies/attribution_study.py --resume results/final/primary/attribution-TIMESTAMP --background
python3 experiments/analysis/analyze_attribution.py results/final/primary/attribution-TIMESTAMP \
  --output results/final/primary/attribution-TIMESTAMP/analysis
# Explicit interim analysis of passed complete setups only:
python3 experiments/analysis/analyze_attribution.py results/final/primary/attribution-TIMESTAMP \
  --partial --output results/final/primary/attribution-TIMESTAMP/analysis-interim
```

Resume preserves attempts and rebuilds the incomplete condition; sources and deployment config must match exactly. Resume uses the recorded plan/options, not new CLI selectors. Do not run another setup, guard or collector concurrently.

## Baseline diagnostics and separate tracing

Every ordinary invocation retains raw Cilium JSON/console, placement/configuration, CPU time series, per-core/task observations, Pod TCP counters and interface audits. Existing ethtool snapshots include per-queue counters and ring capabilities where supported. New active samples also record root-namespace qdisc statistics for backlog/drop evidence; those queues are not Pod TCP namespaces and missing/unsupported statistics are not zero. Sampling itself can perturb results, so retain a distinct source cohort from earlier diagnostic runs. The CPU sampling window and benchmark-rate window remain different: per-work CPU cost must retain its approximation qualification.

Add `--traces` for separate diagnostic RR observations in each non-return setup at its selected idle policies:

```bash
python3 experiments/studies/attribution_study.py --traces \
  --guest-kernel GUEST_VERSION --host-kernel HOST_VERSION --background
```

These are 30-second RR runs with a bounded 15-second tracer armed when benchmark netperf activity is observed. Adjacent untraced 30-second diagnostic references bracket each trace. They are excluded from primary performance and saved under `diagnostic-default/` and `diagnostic-10us/` where that policy is selected. The reused tracer records selected inclusive function durations, device queue handoff times, receive handoff/deferred times, scheduler runnable/wake-up and off-CPU intervals, and KVM wake-up observations where available. It tracks managed vhost/vCPU tasks and benchmark process names. Device queue observations are not exact-flow filtered, and task/process scope is not individual request identity.

The analyzer exports original invocation metrics, per-setup/block means, matched per-block contrasts, equally weighted rebuild contrast summaries, within-boot idle pairs, complete diagnostic summaries, kernel observations and trace-versus-reference perturbation comparisons. P99 remains an average of invocation P99s; it is not a pooled transaction quantile. It rejects smoke and excludes failed/incomplete setups, path-validation measurements, diagnostic references and instrumented RR from primary estimates.

These traces locate processing and waiting within individual machine clock domains. Nested callback times overlap and may cover batches; do not sum them into transaction latency or subtract host/guest timestamps without clock validation. Probe-count changes do not establish context-switch savings. A per-packet cross-VM critical-path timeline, exact CPU-per-completed-transaction accounting, loaded-latency testing, queue-depth sweeps, jumbo frames and DPDK remain separate future work.

## Physical host reference

Run the separate [hypervisor-to-hypervisor baseline](host-baseline.md) before or after this study to measure direct experiment-NIC RR and paired idle/wake-up behavior without VMs or tunnels in the path. It uses the same collection lock and must not run concurrently. Keep its measurement blocks and netperf invocation cohort separate; do not subtract its latency as an exact virtualization cost.

The analyzer also writes `table-E.md`, `table-E.csv` and `table-E.json`: per-machine, per-function inclusive callback means with the instrumented RR aggregate as the last column. It does not sum nested durations; see [Table E definitions](../final-report-tables.md).


## Interpreting native controls

The analyzer retains `datapath` in all observations, block means, idle pairs, contrasts, diagnostics and C/D tables. Native and VXLAN samples never enter the same mean or optimization contrast. Both paths have the same selected queues, vhost policy, idle policy and guest prerequisites; only matched legacy/BPF isolates forwarding itself.

`datapath-gaps.csv/.json` reports VXLAN minus native at each matched block/condition/workload. `optimization-interactions.csv/.json` and `table-D-interactions.md/.csv/.json` compare **ΔVXLAN − Δnative**, where each change is treatment minus its own reference. For example, native RR 100→80 µs and VXLAN 1000→500 µs gives changes −20 and −500 µs, with an extra VXLAN change of −480 µs. This motivates a tunnel-dependent effect, without proving one VXLAN function caused it. It is a contrast across fresh complete-path setups, not a within-boot tunnel toggle, pure encapsulation CPU cost, or additive latency budget. Inspect per-block variation and trace evidence before making a mechanism claim.

Native diagnostic traces reject observed VXLAN transmit/receive callbacks; path captures separately verify unencapsulated Pod traffic. Host VXLAN traces retain positive tunnel-execution validation. All diagnostic observations remain excluded from ordinary performance means.


## Evidence accompanying every optimization

The generated report now includes Table F, separating configuration proof, diagnostic observations and interpretation limits for queues, vhost affinity, idle policy and guest forwarding. Numerical CSV/JSON exports publish machine/thread activity, exact Pod TCP/NIC/softirq/softnet counters, configuration-artifact availability and effective idle policy/restoration. Sources and full condition identities are retained; per-core values, raw qdiscs and state residency remain linked rather than inferred. Disabled scheduler waits and unsupported observations are unavailable, not zero.

See [Table F and measurement scopes](../final-report-tables.md#f-configuration-proof-and-diagnostic-evidence-for-each-optimization). These supporting observations complement D's single-setting effects and E's separate instrumentation. They do not turn bundled prerequisites into independent effects or establish a mechanism without corresponding measured diagnostic evidence. No fresh numerical evidence is claimed before live collection.


## Mandatory RR and throughput diagnostics

Every non-return condition in the isolation suite now includes separate **RR, Single Stream and Four Stream** diagnostic groups automatically. No extra trace flag or opt-in selects bulk tracing. `--traces` remains accepted by the shared planning commands, but isolation always enables these diagnostics. Return-to-baseline controls remain ordinary measurements. Every group runs untraced reference → instrumented benchmark → untraced reference under the same configuration and idle policy, using the same workload throughout. All three diagnostic invocations are excluded from primary means.

Primary diagnostic benchmarks last 30 seconds. RR retains its 15-second full function/queue/scheduler trace. Single/Four Stream use a **5-second queue/scheduler profile**, omitting function-duration entry/return probes. A lightweight managed VXLAN transmit-entry count checks the host path; native path validation remains separate. The lighter profile reduces instrumentation work but can still perturb throughput, so the report quantifies instrumented goodput against the two references. Hardware/driver support and trace effects require live smoke verification. Development smoke uses 10-second diagnostic benchmarks, a 3-second RR trace and 2-second bulk traces.

The tracer arms from the client sampler for the actual workload (`rr`, `single` or `multi`). Table E4 and table-E-throughput.md/.csv/.json retain workload, target, observation count, mean/max/histogram bounds, both reference goodputs and instrumented goodput. RR panels retain their measured RR aggregate; bulk observations never receive an RR latency label. Raw kernel observations and perturbation exports also retain workload identity.

Software transmit handoff is measured between net_dev_queue and net_dev_start_xmit for the matching skb/device. It includes intervening processing and is not direct VirtIO virtqueue or hardware NIC queue residence. Scheduler wake-up/off-CPU intervals are separate observations. Device events are not exact-flow filtered; intervals can overlap and cannot be summed. These are bulk-load diagnostics, not a simultaneous RR-under-load experiment. Direct VirtIO/hardware residence timing remains unimplemented.

**Cost:** focused isolation keeps 900 ordinary runs and adds 486 diagnostic invocations: 4 h 03 min of diagnostic benchmark time, or **11 h 33 min total benchmark time**, before 48 setup groups/validation/retries. This is 2 h 42 min more than the earlier RR-only diagnostics. Factorial keeps 2,430 ordinary runs and adds 1,296 diagnostics (10 h 48 min); total benchmark time is 31 h 03 min before 90 setups. Offline plans print both ordinary and diagnostic counts/durations. One explicitly selected datapath halves these default counts.

## Original one-queue idle-policy follow-up

`--design original-idle --profiles original` selects only the missing idle-policy contrast: one VirtIO queue, original vhost affinity and original guest forwarding, with default and 10 µs host idle policy paired within the same setup. It covers both native bridge and host VXLAN bridge by default. Each workload retains separate primary measurements and mandatory RR, single-stream and four-stream diagnostic groups at both idle policies. This is a new collection; it does not append to the completed distributed campaign or pool its samples with that campaign as if they were the same setup.

```bash
# Offline plan: three blocks, three repetitions and 30 seconds per benchmark.
python3 experiments/studies/attribution_study.py --design original-idle --profiles original \
  --blocks 3 --samples 3 --duration 30 --dry-run

# Live: verify the kernel versions and reservation first. Reset/reconfiguration is performed.
python3 experiments/studies/attribution_study.py --design original-idle --profiles original \
  --blocks 3 --samples 3 --duration 30 --guest-kernel GUEST_VERSION \
  --host-kernel HOST_VERSION --output results/final/primary/original-idle-followup --background

python3 experiments/analysis/analyze_attribution.py results/final/primary/original-idle-followup \
  --output results/final/primary/original-idle-followup/analysis
```

Across three blocks and both paths, the plan contains six setup groups, 108 ordinary invocations and 108 separate diagnostic invocations (36 trace groups, each with before/trace/after benchmarks). At 30 seconds each this is 108 minutes of benchmark execution before setup, collection and cleanup. It preserves sample-level policy order reversal and per-policy residency/restoration records. `--datapaths` can select a single path. The existing block partition options can distribute setup groups, but orchestration and aggregation across separate machines must be configured explicitly; this flag alone does not distribute work.
