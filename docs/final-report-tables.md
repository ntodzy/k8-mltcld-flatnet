# Final-run tables and measurement definitions

All dashes below mean pending or unsupported measurement, never zero. These are templates for a fresh cohort, not historical results. **Optimization evidence appears directly in Table D and the numerical Table F layouts below**, alongside its configuration proof and interpretation limits. The collectors retain original Cilium JSON/console output, per-invocation diagnostics, source/configuration fingerprints, accepted attempts, failures and restoration evidence. Previous evidence is in `results/previous/`; final primary and smoke collections use separate roots under `results/final/`.

## A. Physical-host latency and idle-policy reference

Direct experiment-NIC TCP_RR, one-byte request and response, no VM or overlay in the selected path. Three repeated measurement periods on unchanged host boots, both directions, five default/10 µs pairs per direction: 60 ordinary invocations. This is an application RR reference, not one-way wire latency or a direct hardware wake-up measurement.

| Direction | Host idle policy | Periods | Mean RR µs | P99 RR µs | RR transactions/s |
|---|---|---|---|---|---|
| Host 1 → Host 2 | Default | 3 | — | — | — |
| Host 1 → Host 2 | 10 µs constraint | 3 | — | — | — |
| Host 2 → Host 1 | Default | 3 | — | — | — |
| Host 2 → Host 1 | 10 µs constraint | 3 | — | — | — |

The analyzer exports `table-A.md/.csv/.json`, full percentiles and period variability in `summary.csv`, and each matched idle difference in `idle-pairs.csv`. Wake-up diagnostics appear in E3. Background VMs remain present; subtracting A from VM RR does not isolate virtualization cost precisely.

## B1. Cross-host architecture and full-package comparison

Worker-1 → worker-2 on different physical hosts. Each architecture/profile receives three independent setup/rebuild blocks and five repetitions of RR, Single Stream and Four Stream per rebuild. Same inner/Pod MTU 1450 and physical MTU 1500. Mean ± SD refers to equally weighted rebuild means; P99 averages invocation P99s. CPU is summed busy-core equivalents across **two physical hosts / two endpoint guests**. Host already includes guest execution; never add host and guest values.

| Architecture | Profile | Mean RR µs | P99 RR µs | Single Stream Gb/s | Four Stream Gb/s | RR CPU host/guest | Four Stream CPU host/guest |
|---|---|---|---|---|---|---|---|
| Native/macvtap | Baseline | — | — | — | — | — | — |
| Native/macvtap | Full package | — | — | — | — | — | — |
| Native/bridge | Baseline | — | — | — | — | — | — |
| Native/bridge | Full package | — | — | — | — | — | — |
| Cilium VXLAN/macvtap | Baseline | — | — | — | — | — | — |
| Cilium VXLAN/macvtap | Full package | — | — | — | — | — | — |
| Cilium VXLAN/bridge | Baseline | — | — | — | — | — | — |
| Cilium VXLAN/bridge | Full package | — | — | — | — | — | — |
| Custom guest VXLAN/macvtap | Baseline | — | — | — | — | — | — |
| Custom guest VXLAN/macvtap | Full package | — | — | — | — | — | — |
| Custom guest VXLAN/bridge | Baseline | — | — | — | — | — | — |
| Custom guest VXLAN/bridge | Full package | — | — | — | — | — | — |
| Host VXLAN/bridge | Baseline | — | — | — | — | — | — |
| Host VXLAN/bridge | Full package | — | — | — | — | — | — |
| Host VXLAN/macvtap | Baseline | — | — | — | — | — | — |
| Host VXLAN/macvtap | Full package | — | — | — | — | — | — |

**Package comparison, not individual optimization isolation.** Full package: supported guest BPF forwarding/service/masquerading prerequisites, two VirtIO queue pairs, managed vhost affinity and scoped 10 µs physical-host idle policy. Baseline retains kube-proxy and ordinary Cilium BPF/offloads, one queue, original vhost masks and default idle. The custom hypervisor TC shortcut is excluded. A package comparison does not isolate each optimization.

The custom guest tunnel is a Linux VXLAN device, distinct from Cilium's overlay. Guest encapsulation needs transport MTU 1500; host-tunnel guests use 1450. Compare host/custom guest with both host attachments; equal attachment labels and tuning do not ensure identical CPU budgets or forwarding paths. Native/bridge and custom guest VXLAN/bridge are included in both profiles. Their guest/bridge MTU is 1500, matching native/custom-guest macvtap transport; Pod MTU stays 1450. The earlier `bridge-1450` control used guest MTU 1450 and remains separate.

## B2. Cross-VM same-host architecture control

The **same sixteen rows and metric columns as B1**, measured worker-3 → worker-2: distinct Kubernetes VMs on one physical host. CPU sums **one physical host / two endpoint guests**. Three rebuilds, five repetitions per workload. B1 and B2 execute sequentially within each configuration; order reverses by repetition/block. They remain separate estimates.

| Architecture / profile | Mean RR µs | P99 RR µs | Single Stream Gb/s | Four Stream Gb/s | RR CPU host/guest | Four Stream CPU host/guest |
|---|---|---|---|---|---|---|
| Native/macvtap — baseline / full package, separate rows | — | — | — | — | — | — |
| Native/bridge — baseline / full package, separate rows | — | — | — | — | — | — |
| Cilium VXLAN/macvtap — baseline / full package, separate rows | — | — | — | — | — | — |
| Cilium VXLAN/bridge — baseline / full package, separate rows | — | — | — | — | — | — |
| Custom guest VXLAN/macvtap — baseline / full package, separate rows | — | — | — | — | — | — |
| Custom guest VXLAN/bridge — baseline / full package, separate rows | — | — | — | — | — | — |
| Host VXLAN/bridge — baseline / full package, separate rows | — | — | — | — | — | — |
| Host VXLAN/macvtap — baseline / full package, separate rows | — | — | — | — | — | — |

An excluded warm-up/capture control must establish that Pod traffic stays off the physical link, using matching plain/encapsulated TCP capture plus physical hardware TX-byte counters. Merely colocating VMs is insufficient. Host VXLAN may switch locally without encapsulating; a guest overlay may still encapsulate. B2 answers how the complete local architecture behaves, not the isolated cost of a VXLAN device. It is also distinct from same-Kubernetes-node Pod traffic.

Exports: `table-B.md/.csv/.json` for B1; `table-B2.md/.csv/.json` for B2. Raw observations, block means, SD and contrasts retain scope and rebuild identity. Ordinary placement total: **1,440** invocations in 48 rebuilt cases, with no extra setups for B2. `--scopes cross-host` omits B2 and reduces this to 720.

## C. Component configurations: motivate each host optimization

> **Read C as configurations, D as controlled effects.** A single-setting contrast estimates an effect **in its stated context**. Only idle-policy pairs retain the same VM boots. Queue, affinity and forwarding contrasts use fresh setups, with repeated blocks and return controls addressing setup variability.
>
> **Not individually isolated:** kube-proxy replacement and BPF masquerading change together as forwarding prerequisites. The complete package changes several settings. Neither comparison establishes an independent benefit for each bundled setting.

Each condition is collected separately on **host VXLAN/bridge and matched native/bridge**, across physical hosts. Both use guest/Pod MTU 1450 and physical MTU 1500; native has no tunnel. This native control differs from the guest-MTU-1500 native/bridge placement rows in B. Each condition row below is repeated for both datapaths; the export includes an explicit Datapath column. Each row has RR mean/P99, Single Stream/Four Stream, RR CPU host/guest and Four Stream CPU host/guest, plus rebuild counts. The collector batches only the default/10 µs idle pair within an unchanged setup; queue, affinity and forwarding contrasts use fresh setups. Do not merge C with B's separate cohort.

| Guest profile | Queues | Vhost affinity | Host idle | Mean RR µs | P99 µs | Single Stream Gb/s | Four Stream Gb/s |
|---|---|---|---|---|---|---|---|
| Original | 1 | Original | Default | — | — | — | — |
| Original | 2 | Original | Default | — | — | — | — |
| Original | 2 | Pinned | Default | — | — | — | — |
| Original return control | 1 | Original | Default | — | — | — | — |
| Prerequisite-matched legacy | 2 | Pinned | Default | — | — | — | — |
| Prerequisite-matched legacy | 2 | Pinned | 10 µs | — | — | — | — |
| BPF | 2 | Pinned | Default | — | — | — | — |
| BPF: full package | 2 | Pinned | 10 µs | — | — | — | — |
| BPF: remove second queue | 1 | Pinned | 10 µs | — | — | — | — |
| BPF: remove affinity | 2 | Original | 10 µs | — | — | — | — |

The legacy and BPF profiles have identical service/masquerading prerequisites. Their contrast isolates supported guest forwarding; original versus BPF changes prerequisites as well. Service replacement and masquerading are not individually isolated. Two datapaths × three blocks × ten conditions × five repetitions × three workloads = **900** ordinary runs, in 48 setup groups. `--design factorial` enables a separate 2,430-run matrix across both datapaths; do not pool designs.

### Optional full queue × vhost × idle permutation

The default focused C above is **not** the full permutation. `--design factorial` exports the same C schema with all eight combinations below **for each** original, prerequisite-matched legacy and BPF guest profile **on each datapath**:

| Queue pairs | Vhost affinity | Idle policy |
|---|---|---|
| 1 | Original | Default |
| 1 | Original | 10 µs |
| 1 | Pinned | Default |
| 1 | Pinned | 10 µs |
| 2 | Original | Default |
| 2 | Original | 10 µs |
| 2 | Pinned | Default |
| 2 | Pinned | 10 µs |

Per datapath, that is 24 distinct configurations plus three default-idle return controls per block. Across both paths, three blocks, five repetitions and three workloads: **2,430 ordinary invocations in 90 setup groups**. A single explicit `--datapaths` selection retains 1,215 / 45. Only idle policies share each boot; queue/affinity/forwarding settings use fresh setups. Table D keeps each matched context separate. Select the design before a new collection, rather than pooling the focused and factorial designs.

```bash
python3 experiments/cli.py plan isolation --design factorial
# LIVE after smoke validation:
python3 experiments/cli.py run isolation --design factorial \
  --guest-kernel GUEST_VERSION --host-kernel HOST_VERSION --traces --background
```

Exports: `table-C.md/.csv/.json`, with equally weighted rebuild means ± between-rebuild SD. CPU-per-GB and CPU-per-transaction proxies stay explicitly labelled in detailed outputs: CPU windows and benchmark-rate windows are not identical.

## D. Matched optimization effects

### D0. What is actually isolated?

This map applies separately to native/bridge and host VXLAN/bridge. The generated Table D repeats **Isolation status**, **Changed setting(s)**, **Held fixed** and **Setup comparison** alongside every numerical effect row, so this qualification travels with the exported Markdown/CSV/JSON.

| Contrast | Isolation status | Changed setting(s) | Held fixed | Setup comparison |
|---|---|---|---|---|
| Queues | **Single setting, conditional** | 1 → 2 queue pairs | Forwarding, affinity policy, idle policy | Fresh setups |
| Vhost affinity | **Single setting, conditional** | Original → pinned | Queues, forwarding, idle policy | Fresh setups |
| Idle policy | **Single setting, paired** | Default → 10 µs | Same VM boots, queues, affinity, forwarding | **Same boots** within setup |
| Guest forwarding | **Prerequisite-matched single setting** | Legacy → BPF forwarding | Identical service/masquerading prerequisites, queues, affinity, idle | Fresh setups |
| Queue or affinity contribution inside package | **Single setting, conditional on package** | Restore second queue or restore pinning | Other full-package settings | Fresh setups |
| Return baseline | **Drift/reversal control** | Fresh repeat | Requested baseline settings | Fresh setups |
| Complete package | **Bundled; not individually isolated** | Queues, affinity, idle, forwarding and prerequisites | Datapath, endpoints, MTUs and VM resource allocation | Fresh setups |
| Kube-proxy replacement alone | **Not isolated** | No standalone contrast | — | Not measured separately |
| BPF masquerading alone | **Not isolated** | No standalone contrast | — | Not measured separately |

**Focused versus factorial:** the focused design provides the selected single-setting contrasts and package removals above. The factorial additionally tests all queue × affinity × idle contexts within each forwarding profile. It still does not isolate service replacement or masquerading separately. Do not add percentage gains across contexts or describe a conditional effect as a universal independent gain.

### D1. Numerical effects with the isolation labels attached

The export contains a row per **datapath**, contrast, workload, metric and reference context, with reference/treatment values, absolute change, percentage change and rebuild count. It averages per-block contrasts; it does not subtract unrelated grand means or add gains across contexts.

| Contrast | Matched reference → treatment | Configuration proof | Diagnostic evidence returned | RR mean / P99 change | Single Stream change | Four Stream change | CPU / CPU-cost change |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Queue effect at baseline | Original 1 → 2 queues; original masks, default idle | Live guest channels / host queue XML | Per-core/vhost CPU, exposed queue counters, Pod TCP, softnet | — | — | — | — |
| Affinity effect | Original 2 queues: original → pinned; default idle | Managed task masks / restoration | Thread CPU, sampled CPU changes, scheduler waits where available | — | — | — | — |
| Drift / reversal | Original initial → fresh return baseline | Baseline configuration / restoration | Return-condition CPU/TCP diagnostics; repeated setup variability | — | — | — | — |
| Guest forwarding | Matched legacy → BPF; 2 queues, pinned; each idle policy separately | Matched prerequisites and live routing status | CPU/softirq/TCP; separate hooks and TX/RX observations | — | — | — | — |
| Idle effect | Default → 10 µs; legacy / BPF separately | Effective policy / restoration | Idle-state usage/residency; separate runnable/off-CPU/KVM observations | — | — | — | — |
| Queue contribution inside package | BPF 1 → 2 queues; pinned, 10 µs | Queue audit within package | Per-core/vhost activity, exposed queue counters and Pod TCP | — | — | — | — |
| Affinity contribution inside package | BPF original → pinned; 2 queues, 10 µs | Task masks within package | Thread CPU, sampled placement/changes and available waits | — | — | — | — |
| Complete package | Original baseline → BPF full package | All package settings / path audits | All available diagnostics; no individual attribution for bundled prerequisites | — | — | — | — |

Exports: `table-D.md/.csv/.json`, `contrast-summary.csv`, and per-rebuild `contrasts.csv`. Negative latency/CPU cost and positive goodput normally indicate improvement; more total CPU activity can accompany greater goodput. No power measurement or exclusive encapsulation CPU attribution is claimed. These separate RR and throughput invocations do not measure latency during saturation.

### D2. Does the optimization help VXLAN more than native?

| Optimization / matched context | Block / workload / metric | Native change | VXLAN change | VXLAN change − native change |
|---|---|---|---|---|
| Queue count | — | — | — | — |
| Vhost affinity | — | — | — | — |
| Guest forwarding | — | — | — | — |
| Idle policy | — | — | — | — |
| Package removals / complete package | — | — | — | — |

Each change is treatment minus that datapath's reference in the metric's own units. Matching retains block, workload and tuning context. C/D means and idle pairs never pool paths. D2 also retains the isolation status and setup comparison for each effect. A difference between bundled-package changes remains a bundled comparison. The comparison tests whether the complete-path optimization effects differ; it cannot assign the difference to encapsulation alone. Paths use fresh setups rather than a within-boot tunnel toggle. `table-D-interactions.*` and `optimization-interactions.*` export these per-block differences; `datapath-gaps.*` retains VXLAN minus native for every matched condition. Missing counterparts produce no interaction row.

## E. TX, RX and waiting diagnostics beside measured RR

Placement and physical-baseline traces remain enabled with `--traces`. **Isolation always includes RR, Single Stream and Four Stream diagnostic groups for each non-return condition**, without opt-in. Each group brackets its instrumented invocation with untraced references of the same workload. The trace runs on both endpoint guests and their physical hosts; the same-host trace tracks both VMs' backend tasks on its shared hypervisor. Primary RR uses a 15-second full trace within a 30-second benchmark. Primary isolation bulk traces use the lighter 5-second queue/scheduler profile within separate 30-second Single/Four Stream benchmarks. Isolation development smoke uses 10-second benchmarks with 3-second RR / 2-second bulk trace windows; other families retain their documented smoke behavior. These are excluded from A–D primary estimates.

Each function column is an **inclusive mean per observed callback invocation**, in microseconds. Each row identifies condition, block, scope and machine. Request and reply traverse TX and RX; these panels classify callbacks, rather than correlating one request across all machines.

### E1. Transmit and forwarding

| Condition / block / scope | Machine | tcp_sendmsg | handle_tx | tun_get_user | tap_get_user | ip_forward | br_forward | vxlan_build_skb | vxlan_xmit | udp_tunnel_xmit_skb | Measured RR aggregate µs |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Pending diagnostic | Guest / host | — | — | — | — | — | — | — | — | — | — |

### E2. Receive and guest delivery

| Condition / block / scope | Machine | vxlan_rcv | __iptunnel_pull_header | handle_rx | tun_recvmsg | tap_recvmsg | tcp_v4_rcv | tcp_rcv_established | tcp_recvmsg | Measured RR aggregate µs |
|---|---|---|---|---|---|---|---|---|---|---|
| Pending diagnostic | Guest / host | — | — | — | — | — | — | — | — | — |

`handle_rx` observes the vhost receive callback; `tun_recvmsg`/`tap_recvmsg` observe backend reads where those symbols are available. A guest's `tcp_recvmsg` can include blocked socket waiting. Availability and zero-hit probes remain explicit; missing functions are dashes, not zero cost. The physical baseline intentionally omits networking function probes and contributes scheduler/queue evidence in E3.

### E3. Scheduling, wake-up and handoff

| Condition / machine | Observation | Count | Mean µs | Maximum µs | P99 histogram upper bound µs | Measured RR aggregate µs |
|---|---|---|---|---|---|---|
| Pending diagnostic | vhost / vCPU / benchmark runnable delay | — | — | — | — | — |
| Pending diagnostic | Off-CPU interval | — | — | — | — | — |
| Pending diagnostic | Available KVM halt/wake observation | — | — | — | — | — |
| Pending diagnostic | Device queue / receive handoff | — | — | — | — | — |

E3 intervals can overlap E1/E2 and are not added to them. Device observations are not exact-flow filtered. Histogram upper-bin bounds are not exact percentiles. All timing differences stay within each machine's clock domain.

**The final column is directly measured instrumented RR, not the sum of callbacks.** It repeats across machines tracing the same invocation; those rows are not independent RR observations. Nested calls, packet batching, differing counts, blocked calls and probe perturbation prevent an additive budget. No per-request distributed critical-path tracer or validated cross-machine clock alignment is implemented. Unexplained latency must not be called network time by subtraction.

Exports: `table-E.md/.csv/.json`, `table-E-waiting.csv/.json`, counts/exact symbols and raw traces. Physical/isolation analyzers also export trace-versus-adjacent-reference changes; placement retains those three diagnostic observations for direct inspection. Historical TX-only traces cannot supply missing receive measurements retroactively.

### E4. Queue and scheduling intervals during Single/Four Stream load

| Datapath / condition / block | Workload | Target | Observation / count | Mean µs | Maximum µs | P99 histogram upper bound µs | Reference before Gb/s | Instrumented Gb/s | Reference after Gb/s | Goodput change % |
|---|---|---|---|---|---|---|---|---|---|---|
| Pending | Single Stream | — | — | — | — | — | — | — | — | — |
| Pending | Four Stream | — | — | — | — | — | — | — | — | — |

**Included automatically in isolation.** Bulk traces omit full function-duration probes and retain device queue handoff, scheduler runnable/off-CPU and available KVM observations. A managed VXLAN transmit-entry count provides count-only path evidence; its timing cells are unavailable. Table E4 is exported as table-E-throughput.md/.csv/.json; raw kernel-observations and trace-perturbation exports retain workload identity.

Transmit handoff is net_dev_queue → net_dev_start_xmit on the matched skb/device. It is a software interval including intervening processing, not VirtIO virtqueue, hardware NIC residence or end-to-end transaction queueing. Device events are not exact-flow filtered. The instrumented goodput covers the whole diagnostic invocation and repeats across its observation rows; it is not an independent rate per callback. Change % compares it with the mean of the two untraced references and includes ordinary variation. These groups do not measure RR latency concurrently with saturation, and never enter primary goodput/latency means.

The focused isolation suite has 900 ordinary + 486 diagnostic invocations (11 h 33 min benchmark time before setup/validation); factorial has 2,430 + 1,296 (31 h 03 min). Primary ordinary counts are unchanged. The focused final bundle has 20 ordinary benchmark hours plus 4 h 03 min mandatory isolation diagnostics; enabled placement/physical diagnostics and all resets/validation add further time.

## F. Configuration proof and diagnostic evidence for each optimization

**This section reports evidence beyond mean latency, throughput and aggregate CPU.** Configuration proof establishes that the intervention was applied. Diagnostic changes can support an explanation, but are not themselves proof of one exclusive cause. All new numerical evidence remains pending collection; an unavailable counter is not zero.

| Optimization | Configuration proof | Diagnostic observations | Supported inference | Interpretation limit |
| --- | --- | --- | --- | --- |
| Queues | Guest ethtool channels; live VirtIO/vhost XML; attachment audit | Per-core and vhost-thread activity; exposed NIC/queue counters; softirq/softnet; Pod TCP counters | Queue capacity changed; evidence can test backend concentration and transport tradeoffs | Driver counters may be absent. More queues alone does not prove balanced work, less queueing or less reordering. |
| Vhost affinity | Managed task identities and actual affinity masks; restoration records | Thread CPU activity; sampled CPU placement/changes; available scheduler waits; separate wake-up/off-CPU traces | Pinning was applied; evidence can test execution concentration and scheduling changes | Sampled CPU changes are not a complete migration count; cache/NUMA effects are not separately isolated. |
| Idle policy | Requested/effective/default policy and verified restoration | Idle-state usage/residency in holder records; separate task runnable/off-CPU and available KVM observations | Eligible idle policy changed; evidence can test whether scheduling delays accompany RR changes | Holder windows differ from benchmark windows. Runnable delay is not pure hardware C-state exit latency. |
| Guest forwarding | Saved Cilium configuration, live routing/service/masquerade status and kube-proxy presence | CPU/softirq/TCP observations; BPF-hook snapshots; separate TX/RX path/function observations | Prerequisite-matched legacy/BPF contrast isolates the supported forwarding setting | Hook presence and probe counts do not establish lower total kernel work, context-switch reductions or exclusive BPF cost. |

The isolation analyzer includes Table F directly in `report.md` and exports `table-F.md/.csv/.json`. It also publishes the actual available numerical evidence:

| Numerical export (CSV and JSON) | Included data | Scope / interpretation |
|---|---|---|
| evidence-machines | Observed CPU-window duration, busy-core equivalents, hottest logical CPU activity, softnet drops/time-squeeze, warnings | One row per invocation and machine. Whole-machine activity includes background work; full per-core values remain in linked summary.json. |
| evidence-threads | PID/TID/start identity, VM/Pod identity where available, thread CPU, sampled CPU placement/changes, available scheduler wait | Sampled changes are not a complete migration count. Disabled scheduler statistics produce unavailable wait values, not zero. |
| evidence-counters | Exact Pod TCP, NIC, softirq and softnet counter names and deltas | Preserve target and Pod/interface identity. NIC counters include invocation setup/cleanup; Pod counters use their observed active window. Never duplicate host counters per logical core or interpret retransmissions as physical packet-loss percentage. |
| evidence-configuration | Availability and paths for live queue/attachment/environment audits, Cilium status/configuration, path validation and restoration | Links to proof sources; mere file presence does not independently validate a setting. Original affinity has no pinning artifact by design. |
| evidence-idle-policy | Requested/effective/baseline policy, restored/expected policy, observed state availability and original holder source | Per-CPU state usage/residency remains in the holder JSONL. Holder windows differ from benchmark windows; empty state coverage is unavailable, not zero idle time. |

Rows retain native/VXLAN datapath, rebuild, condition, forwarding profile, queues, affinity, idle policy, workload, repetition, target and source as applicable. Qdisc observations remain in the linked raw samples where tc succeeds. Hook snapshots and invasive function/wake-up evidence remain with E and its trace-versus-reference checks. Trace observations never enter primary performance means.

### F1. Machine activity — numerical layout

| Datapath / block / condition | Workload / repetition | Machine | Observed CPU window s | Busy-core equivalents | Hottest logical CPU | Hottest CPU busy % | Softnet drops | Softnet time-squeeze | Warnings / source |
|---|---|---|---|---|---|---|---|---|---|
| Pending native or VXLAN condition | — | — | — | — | — | — | — | — | — |

### F2. Thread activity and placement — numerical layout

| Datapath / block / condition | Workload / repetition | Machine / VM or Pod | PID / TID / start identity | Thread | CPU % of one core | Observed CPUs | Sampled CPU changes | Available scheduler wait ms | Status / source |
|---|---|---|---|---|---|---|---|---|---|
| Pending native or VXLAN condition | — | — | — | — | — | — | — | — | — |

### F3. TCP, NIC and softirq/softnet counters — numerical layout

| Datapath / block / condition | Workload / repetition | Machine | Pod or interface | Counter family | Exact counter name | Counter delta | Observed window / scope | Source |
|---|---|---|---|---|---|---|---|---|
| Pending native or VXLAN condition | — | — | — | — | — | — | — | — |

Each exact counter is a separate row. Native/VXLAN, Pod/interface identity and observation windows remain separate. Queue counters are included only when exposed; no queue-balance or packet-loss value is invented from a missing counter.

### F4. Configuration and restoration proof — layout

| Datapath / block / condition | Profile / queues / affinity | Evidence artifact | Available? | Qualification | Source |
|---|---|---|---|---|---|
| Pending native or VXLAN condition | — | Queue, attachment, Cilium, path or restoration record | — | Availability is not an independent validation | — |

### F5. Idle-policy verification — numerical layout

| Datapath / block / condition | Workload / repetition | Host | Requested µs | Effective µs | Before µs | Restored µs | Expected restored µs | State observations before / after | Source |
|---|---|---|---|---|---|---|---|---|---|
| Pending native or VXLAN condition | — | — | — | — | — | — | — | — | — |

State observation counts describe coverage. Actual per-CPU state usage/residency remains in the linked holder record. These layouts correspond to the five evidence-*.csv/.json exports listed above; dashes remain pending/unavailable until collection. Table D carries the configuration/diagnostic evidence fields directly for every effect row, so evidence is not confined to a methods paragraph.

**Per-optimization interpretation:** compare the native effect and VXLAN effect in D/D2, inspect whether the relevant F evidence changes in the expected context, then use E to examine path activity or waiting separately. Report unchanged or unsupported diagnostic evidence as well as favorable evidence. Neither a faster benchmark nor fewer probe hits establishes reduced context switches, cache misses, packet copies or exclusive encapsulation CPU time without a corresponding measurement.

## Collection and analysis

```bash
# Offline previews, no SSH or output creation:
python3 experiments/cli.py plan final --smoke --traces
python3 experiments/cli.py plan placement --traces

# LIVE: run only after reservation configuration and development acceptance.
python3 experiments/cli.py run placement --smoke --traces --background
# After all selected smoke paths and restoration pass:
python3 experiments/cli.py run placement --traces --background

# Read-only analysis, a new output directory:
python3 experiments/cli.py analyze placement results/final/primary/STUDY \
  --no-plots --output results/final/primary/STUDY/analysis
```

Use [the catalogue](../experiments/README.md) for the separate physical and isolation commands. All families honor the shared collection lock. Batches within a setup reduce resets; the three families remain separate runs and scientific contrasts. No new live runs have been launched while preparing this workflow.
