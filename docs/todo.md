# Research follow-up TODO

## Direct physical-host throughput reference

- [ ] Add standalone hypervisor-to-hypervisor TCP Single Stream and Four Stream goodput measurements in both directions over the experiment NICs, without VMs or Pods in the benchmark path. The existing physical-host baseline measures TCP_RR only.
- [ ] Retain repeated untraced primary runs, host CPU/counter observations, live route/MTU/NIC settings and raw benchmark output. Keep any tracing in separate diagnostic runs and report this reference separately from VM/Pod throughput. Reuse the shared collection lock; do not interrupt the active collections.

## Table B and E additions — December 3

- [x] Include custom guest Linux VXLAN, baseline and full package, in the six-architecture placement plan (540 ordinary invocations). Live verification remains pending.
- [x] Export Table B with CPU activity and Table E with per-function inclusive callback means, counts and observed instrumented RR aggregate; never sum nested callback means.
- [ ] If exact per-request stage attribution is required, implement correlated packet/request events and non-overlapping intervals with validated clocks; the current Table E is a diagnostic callback summary.

## Organization and reduced rerun plan — December 3

Use [the experiment catalogue](../experiments/README.md) and
`python3 experiments/cli.py list`. The recommended families are physical
host-baseline, placement, and isolation; paired path and native MTU reruns are
optional question-specific controls. Historical collectors are retained for
reproducing old cohorts, not additional mandatory reruns.

The isolation default is now focused: 450 ordinary invocations in 24 setup
groups, preserving the requested queue/affinity effects, legacy/BPF × idle
pairs, component removals and a return control. `--design factorial` explicitly
retains 1,215 invocations. Traces are separate and only use the policies selected
in a setup. All plans await live validation; reorganized sources require new
collection identities. Saved result directories have not been changed.

## Implementation status — December 3, 2026

The [attribution study](experiments/attribution-study.md) now implements the main
component-isolation design. The checkboxes below remain measurement and analysis
work, not claims that new experiments have run.

- [x] Implement all-workload queue/affinity controls, matched-prerequisite guest forwarding, paired idle policies, return controls, independent setup blocks and package component contexts in attribution_study.py.
- [x] Reuse bounded scheduler/queue/function/KVM tracing in separate diagnostic runs with adjacent untraced references; retain local clock and inclusive-time limits.
- [x] Add active root-namespace qdisc sampling, source/config/kernel drift guards, post-restart kubelet/Cilium exec readiness and installed guest-kernel boot selection with restoration.
- [x] Implement accepted-attempt analysis, idle pair differences, per-block and equal-weight rebuild contrasts, CPU activity/cost proxies, diagnostic summaries and trace perturbation exports.
- [x] Implement direct physical-host TCP_RR with default/10 µs pairs in both directions, leased server/address cleanup, separate scheduler wake-up traces and accepted-attempt analysis; see [host baseline](experiments/host-baseline.md).
- [ ] Validate the new automation on the next live reservation with smoke, effective settings and restoration checks before primary collection.

Loaded latency, queue-depth sweeps, true jumbo frames, offload-capable hardware,
equal-budget custom-guest full-package comparisons and per-transaction cross-VM
critical-path tracing remain separate work; this implementation does not silently
expand to those experiments.

## Isolate VirtIO queue count and request/response latency

- [ ] Design a host-VXLAN/bridge comparison of one versus two VirtIO queue pairs, measuring TCP_RR mean latency, P50/P90/P99 and transaction rate.
- [ ] Keep guest forwarding, MTUs, endpoint placement, VM resources, kernel versions, physical NIC settings and host idle policy fixed. Use the same broad vhost affinity policy in both conditions so queue count is the intervention.
- [ ] Use repeated, balanced-order setup blocks and a return-to-one-queue control. Queue changes restart workers, so record boot identity and wait for kubelet/Cilium readiness; do not describe this as an unchanged-boot comparison.
- [ ] Verify queue counts on both the guest and hypervisor. Restore any prior affinity before replacing vhost task IDs, and restore the queue baseline afterward.
- [ ] Collect per-workload guest/host CPU and transport diagnostics, keeping traces separate from primary latency runs. Analyze repetitions within setups and variation across setup blocks separately.
- [ ] Update the paper with the isolated latency result. Until then, report the measured throughput gain without attributing the combined package's latency improvement to queue count.

Status: the focused isolation runner now implements these ordinary RR/throughput controls locally; live validation and measurement require compute access. No new live benchmark has been launched. RR here is measured separately from throughput saturation; loaded latency would require an additional experiment.

## Attribute latency and throughput changes to individual interventions

Objective: explain the observed changes in RR latency and Single Stream / Four Stream goodput. Separate a measured intervention effect from an inferred mechanism. This is an experiment design backlog, not new measurement evidence.

| Intervention | Motivation from existing evidence | Already isolated | Highest-priority missing measurement |
|---|---|---|---|
| Two VirtIO queue pairs | Backend work concentrated on a sender vhost task despite machine-wide idle capacity | Host Four Stream gain and Single Stream regression, with queue reversal; smaller guest/Cilium queue effects | RR mean/P99 at one versus two queues, with unchanged forwarding, affinity policy and idle policy |
| Vhost task affinity | Test whether controlled backend CPU placement improves the two-queue path | Host Four Stream gain, approximate CPU-cost reduction and affinity reversal | RR and Single Stream controls at two queues; measure migration/placement if supported rather than claiming cache or scheduling mechanisms from throughput alone |
| Guest BPF forwarding | Shorten guest forwarding while retaining host VXLAN | Prerequisite-matched legacy/BPF RR comparison across separate setups, plus path traces | Matched-prerequisite legacy/BPF Single Stream and Four Stream comparisons; repeat at two queues with pinned vhost tasks |
| Physical-host idle constraint | Test wake-up eligibility as a contributor to RR latency | Same-profile default/10 µs RR pairs, including original-profile screening | Single Stream and Four Stream under paired idle policies; measure on the two-queue/pinned reference to investigate the lower later package throughput |
| Combined package | Determine architecture-level results after applying selected interventions | Three-rebuild Cilium/host comparison; separate one-block native/host-macvtap extension | Matched component removals from the package, to expose interactions and explain why the earlier 6.43 Gb/s condition exceeded the later 5.58 Gb/s condition |

### Controlled comparison design

- [ ] Start with one host-VXLAN/bridge reference, fixed MTUs, endpoints, physical NIC settings, VM resources and kernel versions. Record actual settings before every condition.
- [ ] Measure baseline and each intervention with RR, Single Stream and Four Stream in separate invocations. Do not infer latency from throughput or assign combined-package latency gains to queues/affinity.
- [ ] Treat guest BPF prerequisites explicitly: compare legacy and BPF guest forwarding with identical kube-proxy-replacement and BPF-masquerading prerequisites. Keep the original unmodified guest profile as a distinct reference, not the same baseline.
- [ ] Preserve the two-queue context of the existing affinity result. Its estimated effect is conditional on two queues; add a queue-count × affinity control if testing their interaction.
- [ ] Starting from the earlier two-queue/pinned configuration, cross guest legacy/BPF forwarding with default/10 µs idle policy. This targets the unresolved throughput difference without assuming either setting caused it.
- [ ] Test removals from the complete package under matched setups. A standalone benefit and a package-removal effect need not agree when interventions interact; do not add percentage gains from independent collections.
- [ ] Use repeated independent setup blocks, balanced order and reversals where feasible. Record reboot/connection identities, wait for kubelet/Cilium readiness and retain failures. Do not pool the existing heterogeneous collections as a synthetic factorial experiment.
- [ ] Keep ordinary performance runs separate from invasive traces. Collect per-core/vhost activity, queue distribution, TCP retransmission/reordering indicators and effective idle policy; use stronger mechanism claims only when corresponding observations are available.
- [ ] Report each contrast's absolute change, percentage change, mean/P99 variability and replication unit. Keep per-invocation CPU-cost ratios qualified for observation-window alignment.

### Secondary mechanism tests

- [ ] Measure RR latency during controlled throughput load, along with backlog/drop indicators. This is distinct from the current separate RR and saturation tests.
- [ ] Consider targeted queue-depth changes only after locating which queue accumulates backlog or drops. High throughput on the local VM path does not exclude queueing on the cross-host tunnel path.
- [ ] Keep jumbo-frame and tunnel-offload-capable hardware comparisons as separate future mechanisms, rather than explanations established by current data.

All additional live work requires compute access. Existing measurements can motivate these tests and support the already isolated contrasts, but cannot fill their missing cells.

## Quantify baseline constraints before applying optimizations

- [ ] For each selected baseline architecture, collect mean/P99 RR latency, RR transaction rate, Single Stream and Four Stream goodput, preserving workload and setup identities.
- [ ] Measure per-core and managed-vhost-task CPU activity alongside whole-host/guest CPU activity. Identify concentrated execution rather than treating machine-wide idle capacity as proof that CPU processing is unconstrained.
- [ ] Record per-queue traffic distribution and, where available, backlog and drop observations. Keep VirtIO, physical-NIC and software queues distinct; do not infer queue occupancy from throughput alone.
- [ ] Collect Pod TCP retransmission/reordering indicators and explain their scope. They are transport indicators, not a physical packet-loss percentage or proof of a specific cause.
- [ ] Measure CPU migrations and scheduling/wake-up delays if supported. Separate CPU execution from waiting; modest average CPU activity does not explain RR latency by itself.
- [ ] Use separate instrumented runs to validate stages and inspect synchronous work. Do not sum nested inclusive callback times into an RR latency budget or substitute instrumented results for ordinary samples.
- [ ] For every optimization, report the chain: baseline constraint → intervention → change in diagnostic evidence and performance → restoration. Show absolute and percentage changes against the same reference.
- [ ] Use matched native and no-tunnel attachment controls to quantify complete-architecture gaps, without assigning the entire gap to encapsulation or one forwarding stage.

Existing example to preserve: one-queue host VXLAN had a sender vhost task near 84% of one logical CPU; Four Stream goodput increased 4.013 → 5.601 Gb/s with two queues and returned to 3.854 Gb/s after restoration. This motivates backend parallelism, but does not supply the missing isolated latency or queue-occupancy measurements.

## Final-report recomputation reservation — December 4, 2026

The user reports reserved compute starting December 4, 2026, to begin recomputing the metrics for the final report. Reservation endpoints, duration and available node types have not yet been supplied. This records the plan; it does not schedule an automatic start or launch a deployment.

- [ ] Confirm the reservation endpoints and hardware, then update them through experiments/controls/configure.py while preserving keys, VM topology and the management network.
- [ ] Agree on the final condition matrix from the attribution tasks above, including matched baselines, individual interventions and combined-package comparisons. Distinguish recomputing saved-data statistics from collecting fresh measurements.
- [ ] Before collection, fix and audit guest/host kernel versions and boot selection, VM resources, NIC capabilities, MTUs, forwarding prerequisites, endpoint placement and background update behavior. Investigate the previous guest-kernel drift and prevent it during the new cohort without bypassing consistency checks.
- [ ] Validate all selected paths and worker readiness with development smoke tests before primary measurements. Exclude smoke, path-validation and tracing runs from primary statistics.
- [ ] If hardware, host boot identity or benchmark sources differ from the interrupted study, create a new collection; preserve its completed block and failed attempts as a separate cohort.
- [ ] Retain original Cilium reports/console output, per-workload CPU diagnostics, configuration/placement, manifests, retry history and restoration proofs. Keep the existing shared collection lock and restore temporary tuning safely.
- [ ] Recompute final tables from accepted observations with explicit replication units, per-invocation ratios and equal rebuild weighting where applicable. Keep CPU-window alignment qualifications and avoid double-counting mirrored reports or host counters.
- [ ] Refresh the paper, consolidated T14, data appendix, Word artifact and presentation values together, with clear measured/unmeasured status and source provenance.


## Final workflow implementation — December 3

- [x] Remove prototype flat-script/import compatibility aliases; use grouped modules.
- [x] Archive previous evidence separately from new final primary/smoke collections.
- [x] Add supported receive callbacks (`handle_rx`, backend receive, TCP delivery/socket receive) to separate bounded diagnostics.
- [x] Export TX/RX/waiting panels and measured instrumented RR without adding nested timings.
- [x] Batch distinct-VM same-host and cross-host placement controls in each rebuilt case; require physical off-link proof and keep scope/CPU denominators separate.
- [x] Preserve separate queue, affinity, forwarding, idle and package-removal contrasts in the focused isolation design.
- [x] Define/export final A–E tables with custom guest VXLAN, CPU, variability and replication identities.
- [ ] Live smoke-check all receive probes, same-host paths, idle policies and restoration on the new reservation.
- [ ] Collect the fresh final cohort, then refresh the manuscript/presentation from accepted observations.
- [ ] If a true additive round-trip critical path is required later, implement per-request correlation and validate clock/boundary accounting; callback means cannot provide that budget.
