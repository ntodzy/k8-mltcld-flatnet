# VXLAN placement and host optimization for Kubernetes virtual machines

Draft manuscript — measured results revised December 2, 2026; evidence-reporting protocol added December 4, 2026

## Abstract

VXLAN encapsulation can run inside a Kubernetes virtual machine or on its physical hypervisor. Moving the tunnel changes the forwarding path, virtual interface attachment and CPU resources available to networking, so tunnel placement alone does not establish which architecture performs better. We evaluate Cilium VXLAN, custom Linux VXLAN inside each VM, and a shared Linux VXLAN fabric on the hypervisors. Our methodology first measures native routing at two Pod MTUs, then compares the three tunnel deployments at matched inner and physical MTUs, and finally studies guest forwarding, virtual NIC queues, vhost CPU affinity and physical-host idle policy. In the baseline placement comparison, host VXLAN provides higher single-stream throughput but lower four-stream throughput and higher mean request/response latency than custom guest VXLAN. Paired path controls with unchanged VM boots and attachments show additional complete-path latency of 224 ±47 µs for guest VXLAN and 257 ±118 µs for host VXLAN. Queue and affinity interventions improve host throughput and are supported by reversal measurements. A final study across three independent rebuilds compares baseline and combined optimized profiles for Cilium over macvtap, Cilium over a Linux bridge, and host VXLAN. Optimized host VXLAN achieves 263.3 µs mean transaction latency and 5.583 Gb/s four-stream throughput, compared with 409.1 µs and 4.028 Gb/s for optimized Cilium over macvtap. The corresponding improvements are 35.6% lower mean latency and 38.6% higher throughput, with favorable directions in all three rebuilds. A subsequent collection completed one rebuild block covering native routing and host VXLAN over bridge or macvtap, each baseline and optimized. Optimized native achieved 144.2 µs and 9.289 Gb/s, while optimized host bridge achieved 245.4 µs and 5.522 Gb/s; replacing the host bridge with macvtap did not improve optimized throughput in that block. These results support a tuned hypervisor-managed VXLAN architecture on this testbed; they do not establish an inherent placement advantage or a fully optimized comparison against custom guest VXLAN.

## 1 Introduction

Container networks running inside virtual machines have multiple places at which to implement an overlay. A Kubernetes networking system can encapsulate Pod traffic inside each guest, allowing the guest to manage its own overlay. Alternatively, the infrastructure can provide a shared VXLAN fabric below the VMs while Kubernetes routes Pod IPs natively inside the guests. Both arrangements can provide connectivity between Pods on different physical hosts, but their processing and resource boundaries differ.

A guest tunnel shares the VM's vCPU allocation with the application, guest networking and operating-system work. A hypervisor tunnel moves encapsulation outside that allocation, but introduces a host forwarding path and changes the guest attachment. Consequently, a faster host deployment could reflect the tunnel integration, backend queueing, CPU placement or wake-up policy rather than a more efficient VXLAN header operation. A comparison that changes these factors together can establish an architecture-level outcome, but cannot attribute the entire outcome to encapsulation location.

We organize the evaluation around three questions. First, how much of the observed performance difference is associated with reducing the Pod MTU before introducing a tunnel? Second, what tradeoffs arise among Cilium-managed guest VXLAN, custom guest VXLAN and shared hypervisor VXLAN under baseline settings? Third, which forwarding and host-resource interventions improve the hypervisor architecture, and does their combined configuration outperform an optimized Cilium overlay?

The experiments provide three contributions. They establish a matched-MTU baseline and show that moving the tunnel does not improve every workload. They use unchanged-boot tunnel/bypass pairs, attachment controls, interventions and restoration measurements to narrow the explanations for the observed costs. Finally, they validate a combined optimization package across fresh cluster rebuilds, showing that a tuned host fabric can outperform the tested Cilium guest-overlay configurations while retaining kernel VXLAN.

## 2 Architectures and experimental method

### 2.1 Packet paths

In the Cilium/macvtap architecture, packets leave a Pod through Cilium's guest datapath, enter the guest's Cilium VXLAN device, and cross virtio and the host's macvtap backend before reaching the physical NIC. In the custom guest architecture, Cilium operates in native routing mode and Linux routes remote Pod traffic through a separately configured guest VXLAN device. Both use macvtap attachments, but their forwarding integration and BPF hooks differ.

In the host architecture, the guests route Pod traffic natively. Guest virtio interfaces connect through host TAP devices to a Linux bridge, which forwards remote traffic through a shared hypervisor VXLAN device. This removes guest encapsulation but retains guest Cilium processing, virtio/vhost transport, Linux bridge forwarding and Linux VXLAN. The host fabric also carries VM node/control-plane traffic, whereas the Cilium guest tunnel carries the Pod overlay. That difference is part of the complete architecture being evaluated.

The final study adds Cilium/bridge, which retains Cilium encapsulation inside the VM but connects virtio through a host TAP/Linux bridge to the physical NIC. Comparing it with Cilium/macvtap measures the attachment difference. Comparing it with host VXLAN reduces that attachment mismatch when examining tunnel placement, although the remaining forwarding steps and guest transport MTUs still differ.

No measured configuration uses a DPDK or AF_XDP kernel-bypass datapath. Cilium BPF forwarding and the custom TC redirect prototype execute within the kernel. The custom TC shortcut is distinct from the supported guest BPF forwarding profile and is excluded from the final optimization package.

<!-- table T02 begin -->

### T02. Architecture and MTU definitions

All tunnel implementations use kernel VXLAN. Custom tunnels use UDP 4789/VNI 740; Cilium uses UDP 8472. The no-tunnel bridge control changes guest MTU and attachment as well as removing the host tunnel.

| Mode | Tunnel location | VM attachment | Pod MTU | Guest MTU | Physical MTU |
| --- | --- | --- | --- | --- | --- |
| native | None | macvtap | 1500 | 1500 | 1500 |
| direct-1450 | None | macvtap | 1450 | 1500 | 1500 |
| bridge-1450 | None | TAP/Linux bridge | 1450 | 1450 | 1500 |
| vxlan | Guest: Cilium/Linux VXLAN | macvtap | 1450 | 1500 | 1500 |
| vm-vxlan-1450 | Guest: custom Linux VXLAN | macvtap | 1450 | 1500 | 1500 |
| host-vxlan-1450 | Hypervisor: Linux VXLAN | TAP/Linux bridge | 1450 | 1450 | 1500 |
| vm-vxlan | Guest: custom Linux VXLAN | macvtap | 1500 | 1550 | 1550 |
| host-vxlan | Hypervisor: Linux VXLAN | TAP/Linux bridge | 1500 | 1500 | 1550 |
| Cilium/bridge (H) | Guest: Cilium/Linux VXLAN | TAP/Linux bridge | 1450 | 1500 | 1500 |

<!-- table T02 end -->

The newer host-macvtap architecture attaches virtio through macvtap directly to the hypervisor VXLAN device, without an experiment Linux bridge. Its guest and tunnel MTUs are 1450, with physical MTU 1500. The new native control retains macvtap to the physical NIC and has no guest or host tunnel.

### 2.2 Workloads and platform

Cross-host measurements use worker-1 as the client and worker-2 as the server, with the workers on different physical hypervisors. The final study allocates two vCPUs and 4 GiB RAM to each endpoint VM. The physical experiment NICs negotiate 10 Gb/s. Management traffic uses a separate NIC, and all experimental setup preserves management connectivity.

We use the installed Cilium CLI to run TCP request/response, single-stream TCP throughput and four-stream TCP throughput. TCP_RR measures a complete application request/response transaction, including endpoint processing; it is not one-way wire delay. Throughput is application goodput. “Single Stream” and “Four Stream” columns report Gb/s; Four Stream is the aggregate across four concurrent TCP streams. Latency and throughput are measured in separate invocations, so these results do not describe latency under simultaneous throughput saturation. Matched tunnel comparisons use Pod-to-Pod traffic. The same-host VM control uses host-network traffic between a different colocated VM pair and is treated separately.

The matched overlay experiments use Pod/inner MTU 1450 and physical MTU 1500. A VM performing encapsulation retains guest transport MTU 1500 so that a full inner packet plus VXLAN headers fits the underlay. Host VXLAN instead uses guest/bridge/tunnel MTU 1450. The native MTU experiment changes Pod MTU while retaining guest and physical MTU 1500.

Cilium's baseline retains its ordinary BPF datapath, kube-proxy and normal NIC offloads. Baseline therefore means no additional experimental tuning, rather than an absence of BPF or offloads. The final source snapshot specifies Kubernetes v1.36.6 and Cilium 1.20.4; guest kernels are 6.8.0-151-generic and physical kernels are 6.8.0-149-generic. Earlier diagnostic studies include different recorded guest kernel patch versions, including 6.8.0-147-generic. Their measurements remain separate cohorts. Physical offloads/coalescing, the menu idle governor, schedutil frequency governor, KVM halt polling, VM allocations and endpoint placement remain fixed within the final architecture study; CPU frequency is not pinned. [E1, E5]

### 2.3 Replication and analysis

The baseline and component experiments generally use five 30-second observations per workload and configuration. Queue and affinity reversals retain their actual three/five/three or other recorded sample counts. Paired controls match observations by mode and pair number. These repeated invocations are not independent physical reservations or fresh cluster rebuilds.

The final study tests six architecture/profile combinations in each of three independent cluster rebuild blocks. Every combination receives five 30-second repetitions of each of the three workloads, yielding 18 rebuilt cases and 270 ordinary invocations. We average the repetitions within each configuration boot before summarizing the three rebuild means with equal weight. Reported final-study SD is the sample SD between rebuild means; baseline/component SD is the sample SD across the stated invocations or paired differences. P99 values average invocation P99s and are not pooled transaction percentiles. We report descriptive effect sizes and variation without adding hypothesis tests or confidence intervals. [E5]

A recorded seeded ordering rotates configuration positions across rebuilds, and workload ordering also rotates. Three rebuilds reduce ordering dependence but do not fully balance all six positions. The measurement source and deployment configuration remain fixed during the final collection. A failed attempt would require a fresh attempt and would remain excluded; all 18 final cases passed on their first attempts.

Physical egress captures, live tunnel/interface snapshots, bridge membership, full-size DF pings and Cilium status establish the intended paths. The final study's 18 separate validation benchmarks and 36 captures are excluded from primary performance estimates. Captures can contain GSO super-packets, so observed captured lengths are not exact wire lengths. Guest Pod TCP counters are collected in the benchmark Pods' network namespaces; host namespace counters alone do not cover ordinary Pod connections. [E1, E5]

<!-- table T01 begin -->

### T01. Experiment blocks and units of replication

Repeated invocations within a boot are not independent rebuilds. Keep these blocks separate.

| Block | Question | Conditions | Replication |
| --- | --- | --- | --- |
| A2 native | Reduced Pod MTU without tunneling | native vs direct-1450 | 5 × 30 s per workload/configuration |
| A2 placement | Cilium vs custom guest vs host VXLAN | Inner 1450, physical 1500; baseline settings | 5 × 30 s per workload/configuration |
| F paired paths | Complete tunnel-path latency cost | Same VM boots and attachments; route/uplink toggle | 5 pairs per custom mode |
| E queues/affinity | Backend parallelism and placement | Intervention and reversal; default idle | Typically 3/5/3 observations; see T08–T09 |
| B2/C forwarding/idle | Guest forwarding and host wake-up policy | 4 profiles; default/10 µs | 5 same-profile idle-policy pairs |
| D throughput | Throughput under forwarding profiles | 3 profiles; default idle, one queue | 5 × 30 s per workload/profile |
| H combined package | Final architecture/profile comparison | 3 architectures × 2 profiles | 3 rebuilds × 5 repetitions × 3 workloads |
| Diagnostic traces | Executed stages and instrumentation effects | Separate instrumented cases | Not primary performance repetitions |

<!-- table T01 end -->

The newer extension completed all six conditions in block 1, each with five 30-second invocations per workload. Blocks 2 and 3 did not complete. A kubelet connection refusal interrupted block 2; its retry was rejected before benchmarking because worker-1's kernel differed from the reference. Only passed block-1 cases enter T27. Two successful throughput observations in an incomplete block-2 attempt are excluded. The extension used guest kernel 6.8.0-147-generic and host kernel 6.8.0-149-generic; it is a separate cohort from the earlier three-block study. [E8]

### 2.4 Configuration verification and evidence for optimization mechanisms

We distinguish an intervention's performance effect from evidence explaining its mechanism. Live configuration audits establish that the requested queue count, affinity, forwarding or idle setting was applied. Per-core/thread activity, TCP and device counters, and separate function/scheduler traces provide additional observations. A change in throughput or RR latency alone does not establish reduced scheduling delay, better cache locality, less reordering or a uniquely expensive VXLAN operation.

The historical measurements below retain their original coverage. For example, the original host reference records a sender vhost task near 84% of one logical CPU (Section 6.1), and the affinity block verifies actual CPU masks and their restoration (Section 6.2). Existing traces expose synchronous backend work, but some scheduler statistics were disabled. Missing observations cannot be reconstructed as zeros. [E1–E3]

The implemented final-run protocol expands this evidence consistently across matched native/bridge and host-VXLAN/bridge conditions. **This expanded protocol has not yet produced new live measurements.** Its numerical outputs must remain separate from the historical result tables until the new collection completes.

| Optimization | Configuration proof retained | Diagnostic evidence to report beside its effect | Interpretation boundary |
|---|---|---|---|
| VirtIO queue pairs | Guest channel count, live VirtIO/vhost XML, attachment/MTU audit | Per-core/vhost-thread CPU, exposed NIC/queue counters, softirq/softnet and Pod TCP retransmission/reordering indicators | More queue capacity does not itself prove balanced execution, lower queue occupancy or a particular cause of retransmission. |
| Vhost affinity | Managed task identities, actual masks and restoration | Thread CPU, sampled CPU placement/changes, available scheduler wait and separate wake-up/off-CPU observations | Pinning does not reserve exclusive cores. Sampled placement is not an exhaustive migration count; cache/NUMA effects are not individually isolated. |
| Host idle policy | Requested/effective policy, baseline and verified restoration | Per-CPU idle-state usage/residency plus separate runnable/off-CPU and available KVM observations | A 10 µs QoS request limits eligible idle states; it is not a packet-latency guarantee or a direct C-state exit-latency measurement. |
| Guest forwarding | Cilium configuration and live routing/service/masquerading status; kube-proxy presence | CPU/softirq/TCP, hook snapshots and separate TX/RX function/path observations | Only prerequisite-matched legacy/BPF isolates forwarding. Hook presence and probe counts do not measure total kernel work or context-switch reductions. |

The focused final protocol changes queue count, affinity, idle policy or prerequisite-matched forwarding individually within a stated context, and also tests package removals. Only idle-policy pairs retain the same VM boots; queue, affinity and forwarding comparisons cross fresh setups. Repeated rebuilds and return controls address setup variation. Kube-proxy replacement and BPF masquerading remain bundled prerequisites, and the complete package changes multiple settings. Their individual benefits are not established by the package result. The optional factorial extends queue/affinity/idle contexts without separately isolating these prerequisites.

The final report's [Table F and numerical evidence exports](final-report-tables.md#f-configuration-proof-and-diagnostic-evidence-for-each-optimization) preserve each observation's datapath, rebuild, condition, workload, repetition, target and source. Native and VXLAN observations are never pooled. Per-invocation machine/thread/counter evidence is linked to the corresponding optimization context, and available policy/configuration/cleanup sources are indexed. CPU and Pod TCP observations use their recorded active windows; NIC deltas cover the whole invocation, including setup. Idle-holder windows and trace windows have their own boundaries. Unsupported fields and disabled scheduler statistics are explicitly unavailable.

We interpret mechanism evidence only when a corresponding diagnostic change is observed in the matched comparison. The native/VXLAN change comparison tests whether an optimization affects the complete tunneled architecture differently; it is not an exclusive encapsulation-cost estimate. Instrumented callback durations remain inclusive, potentially batched and perturbed, and are not summed into an application transaction budget. Ordinary performance estimates exclude the separate trace runs.

The final isolation protocol includes separate trace groups for RR, single-stream and four-stream workloads as a standard part of every non-return condition. Each instrumented benchmark is bracketed by untraced references of the same workload. RR uses a 15-second full trace within a 30-second invocation; bulk uses a lighter five-second software queue/scheduler trace without full function-duration probes. Workload-specific arming aligns the bounded trace to observed client activity. Table E4 reports queue/scheduling observations alongside instrumented and reference goodput, quantifying perturbation rather than substituting trace goodput for ordinary results. These measurements characterize software transmit handoff and scheduling during bulk load; they do not time VirtIO/hardware queue residence or measure RR under simultaneous throughput load. This mandatory coverage is implemented but remains pending live validation and collection.

## 3 Native MTU and baseline VXLAN placement

### 3.1 Native MTU control


We first compare native routing at Pod MTU 1500 with direct-1450 at Pod MTU 1450. Both configurations have no guest or hypervisor tunnel, use direct/macvtap attachment and retain guest/physical MTU 1500. This establishes an observed native reference at the packet size used by the matched overlays.

<!-- table T04 begin -->

### T04. Native MTU contrast

Percentage changes are ratios of condition means. Native latency varies substantially; this block does not isolate a precise latency effect or prove a physical-link bottleneck.

| Metric | Pod MTU 1500 | Pod MTU 1450 | Change % | Unit |
| --- | --- | --- | --- | --- |
| Mean RR | 432.010 ± 265.964 | 377.368 ± 186.399 | -12.65 | µs |
| P99 RR | 1145.000 ± 197.037 | 1194.200 ± 157.384 | +4.30 | µs |
| Single Stream | 5.847 ± 0.569 | 5.796 ± 0.182 | -0.87 | Gb/s |
| Four Stream | 8.858 ± 0.287 | 8.312 ± 0.583 | -6.17 | Gb/s |

<!-- table T04 end -->

Reducing Pod MTU changes four-stream throughput from 8.858 to 8.312 Gb/s, a 6.17% reduction in this collection sequence. Single-stream throughput changes only slightly, from 5.847 to 5.796 Gb/s. The native RR observations vary substantially, so their point means do not support a precise latency attribution to MTU. The throughput result shows that part of a tunnel-versus-native difference can accompany reduced packet size even before adding encapsulation.

Both native configurations approach the 10 Gb/s physical link capacity in the four-stream workload. However, application throughput below line rate does not by itself establish a physical-link bottleneck; headers, TCP behavior, guest/backend processing and CPU placement can also contribute. These baseline values are observed references rather than proven implementation ceilings. A later full-package native control is measured in one completed rebuild block (T27); it is a preliminary tuned reference, not a demonstrated implementation ceiling.

![Native MTU observations](../results/previous/paper-evidence-20261201/paper-draft/figures/native-mtu.png)

### 3.2 Matched MTU placement comparison


We next compare Cilium VXLAN, custom per-VM Linux VXLAN and hypervisor Linux VXLAN with the same cross-host worker pair, Pod/inner MTU 1450 and physical MTU 1500. Each retains its baseline forwarding profile, one experiment NIC queue, broad original vhost affinity masks and default physical-host idle policy.

<!-- table T05 begin -->

### T05. Matched MTU VXLAN placement

A2 baseline profiles, one queue, original vhost masks, default idle; n=5 per workload. These compare complete deployment paths, including different attachments.

| Architecture | Mean RR µs | P99 RR µs | Single Stream | Four Stream |
| --- | --- | --- | --- | --- |
| Cilium guest tunnel | 821.668 ± 53.065 | 1517.200 ± 74.885 | 3.143 ± 0.111 | 4.015 ± 0.181 |
| Custom guest tunnel | 964.236 ± 29.301 | 1661.800 ± 46.607 | 2.608 ± 0.148 | 4.597 ± 0.174 |
| Custom host tunnel | 1001.836 ± 12.392 | 1661.600 ± 39.929 | 3.603 ± 0.157 | 3.835 ± 0.109 |

<!-- table T05 end -->

The three architectures have different strengths. Cilium has the lowest mean RR latency at 821.7 µs. Custom guest VXLAN reaches the highest four-stream throughput at 4.597 Gb/s. Host VXLAN reaches the highest single-stream throughput at 3.603 Gb/s, but increases only to 3.835 Gb/s with four streams. Relative to custom guest VXLAN, host placement improves single-stream throughput by 38.2%, reduces four-stream throughput by 16.6%, and has a 3.9% higher mean RR point estimate. Placement alone therefore does not establish an overall host advantage.

The native controls indicate substantial performance headroom above all three baseline overlays. At the same Pod MTU, direct-1450 reaches 8.312 Gb/s with four streams. However, the overlay comparison changes complete forwarding arrangements, including host attachment for the hypervisor tunnel. We therefore use additional controls before interpreting the difference as intrinsic encapsulation overhead.

## 4 Attachment and local path controls

### 4.1 Consolidated attachment results and Cilium comparison

The three-rebuild study compares Cilium VXLAN over macvtap with Cilium VXLAN over a TAP/Linux bridge, each at baseline and under the full package. Cilium encapsulates inside the guest in both cases; the physical transport MTU is 1500 and Pod MTU is 1450. This contrast asks whether attachment changes performance while retaining Cilium's guest overlay. T14 consolidates the Cilium and host-VXLAN attachment observations with the native references. Its collection column distinguishes the three-rebuild study, the newer one-block extension and the earlier native controls; the rows are not pooled. These are the same observations, not an additional experiment. [E5]

<!-- table T14 begin -->

### T14. Consolidated attachment and native performance

All rows use Pod MTU 1450 and physical MTU 1500. H [E5]: three independent rebuilds; mean ± SD of rebuild means, 15 invocations/workload. N [E8]: one completed block; mean ± within-setup invocation SD, five invocations/workload. A2 [E1]: earlier baseline collection; mean ± invocation SD, five invocations/workload. These cohorts are not pooled or fully matched across collections. Native/macvtap guest MTU is 1500; native/bridge guest MTU is 1450. Host macvtap attaches to the host VXLAN device, whereas native and Cilium macvtap attach to the physical NIC. P99 averages invocation P99s. Optimized native/bridge was not measured. T27 repeats only the N subset for the later analysis; it is not additional evidence. CPU columns report mean busy-core equivalents as host / guest, each summed across the two endpoint machines in its role. One busy core equals 100% of one logical CPU; these are not whole-machine percentages. H CPU means weight rebuild means equally; N and A2 average invocations. Each machine uses its own observed active CPU window. Host values already include guest execution and must not be added to guest values. CPU values include background and monitoring work and are not isolated VXLAN cost. CPU columns show means only; the performance columns retain their stated SDs. Single Stream and Four Stream throughput report Gb/s; Four Stream is aggregate throughput.

| Architecture | Profile | Collection / repetitions | Mean RR µs | P99 RR µs | Single Stream | Four Stream | RR CPU host / guest | Four Stream CPU host / guest |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Cilium VXLAN/macvtap | optimized | H: 3 rebuilds × 5 | 409.103 ± 8.877 | 882.400 ± 28.881 | 3.463 ± 0.109 | 4.028 ± 0.010 | 2.772 / 1.132 | 6.859 / 2.948 |
| Host VXLAN/bridge | optimized | H: 3 rebuilds × 5 | 263.282 ± 14.185 | 582.800 ± 27.378 | 3.763 ± 0.074 | 5.583 ± 0.045 | 3.222 / 0.887 | 6.586 / 2.037 |
| Host VXLAN/bridge | baseline | H: 3 rebuilds × 5 | 982.245 ± 10.814 | 1657.333 ± 16.318 | 3.585 ± 0.075 | 4.020 ± 0.072 | 2.424 / 0.899 | 5.668 / 1.852 |
| Cilium VXLAN/bridge | optimized | H: 3 rebuilds × 5 | 452.211 ± 15.482 | 919.867 ± 46.560 | 2.796 ± 0.097 | 3.453 ± 0.081 | 2.715 / 1.113 | 6.884 / 2.916 |
| Cilium VXLAN/bridge | baseline | H: 3 rebuilds × 5 | 801.932 ± 30.095 | 1455.667 ± 44.010 | 3.070 ± 0.027 | 3.823 ± 0.036 | 2.673 / 0.980 | 6.127 / 2.802 |
| Cilium VXLAN/macvtap | baseline | H: 3 rebuilds × 5 | 704.764 ± 17.511 | 1337.467 ± 30.307 | 3.228 ± 0.102 | 4.102 ± 0.077 | 2.690 / 0.955 | 6.128 / 2.774 |
| Native/macvtap | baseline | N: 1 rebuild × 5 | 537.074 ± 286.646 | 1289.000 ± 182.040 | 5.771 ± 0.403 | 8.832 ± 0.162 | 3.385 / 0.888 | 6.422 / 2.822 |
| Native/macvtap | optimized | N: 1 rebuild × 5 | 144.166 ± 3.496 | 319.000 ± 49.193 | 8.695 ± 0.337 | 9.289 ± 0.022 | 3.668 / 0.890 | 7.203 / 2.541 |
| Host VXLAN/bridge | baseline | N: 1 rebuild × 5 | 1000.176 ± 26.990 | 1755.800 ± 42.323 | 3.520 ± 0.075 | 4.080 ± 0.262 | 2.431 / 0.891 | 5.731 / 2.011 |
| Host VXLAN/bridge | optimized | N: 1 rebuild × 5 | 245.426 ± 28.187 | 555.600 ± 53.612 | 3.685 ± 0.194 | 5.522 ± 0.295 | 3.198 / 0.857 | 6.527 / 2.053 |
| Host VXLAN/macvtap | baseline | N: 1 rebuild × 5 | 934.108 ± 41.368 | 1559.200 ± 46.580 | 3.566 ± 0.145 | 3.897 ± 0.182 | 2.400 / 0.902 | 5.659 / 1.782 |
| Host VXLAN/macvtap | optimized | N: 1 rebuild × 5 | 259.582 ± 35.564 | 591.400 ± 76.843 | 3.023 ± 0.287 | 4.525 ± 0.407 | 3.171 / 0.875 | 6.468 / 1.832 |
| Native/macvtap | baseline | A2: 5 invocations | 377.368 ± 186.399 | 1194.200 ± 157.384 | 5.796 ± 0.182 | 8.312 ± 0.583 | 3.656 / 1.021 | 5.889 / 2.904 |
| Native/bridge | baseline | A2: 5 invocations | 789.898 ± 109.999 | 1439.400 ± 72.279 | 5.861 ± 0.507 | 8.858 ± 0.258 | 2.552 / 0.931 | 6.112 / 2.714 |
| Native/bridge | optimized | Not measured | — | — | — | — | — | — |

<!-- table T14 end -->

At baseline, the bridge attachment has 13.8% higher mean RR latency and 6.8% lower four-stream throughput than macvtap. Under the optimized profile, the bridge has 10.5% higher mean latency, 19.3% lower single-stream throughput and 14.3% lower four-stream throughput. This is an attachment-path comparison, not isolated CPU timing of Linux bridge forwarding. Within the Cilium deployment, macvtap is the faster tested attachment. Section 7 consequently compares tuned host VXLAN against both Cilium attachments rather than attributing its advantage to a favorable attachment choice.

### 4.2 Host VXLAN macvtap versus Linux bridge

The later single-block study retains host Linux VXLAN while replacing TAP/bridge attachment with macvtap attached to the host VXLAN device. Baseline single-stream throughput is similar (3.520 Gb/s bridge, 3.566 Gb/s macvtap); four-stream throughput is 4.080 versus 3.897 Gb/s. Under the optimized package, bridge reaches 3.685 and 5.522 Gb/s, versus macvtap's 3.023 and 4.525 Gb/s, respectively. Macvtap is approximately 18% slower in both optimized throughput workloads. This differs from the Cilium attachment result, indicating that attachment performance depends on the surrounding datapath and tuning. Only one rebuild block completed; T27 in Section 7 gives the full values and within-setup variability. [E8]

### 4.3 No-tunnel and local-path controls


T14 includes the earlier native/macvtap and native/bridge controls as A2 rows. Optimized native/bridge remains unmeasured, so these data do not supply a full baseline/optimized native attachment comparison. The guest MTU also changes between these two controls.

The no-tunnel bridge control reaches 8.858 Gb/s with four streams and 5.861 Gb/s with one stream. This demonstrates that the tested bridge-backed path can sustain much higher throughput than baseline host VXLAN's approximately 3.8–4.0 Gb/s. It does not show that bridge processing is free: its mean RR latency is higher than the direct native control, and the modes differ in guest MTU as well as attachment. [E1; Appendix T03]

The separate same-host VM control reaches 24.080 Gb/s with four streams. Placement snapshots, egress captures and physical hardware counters verify that the measured bulk traffic stays off the physical link. Because this uses host-network traffic, a different worker pair and a local forwarding path, it is not another sample of the cross-host Pod comparison. It demonstrates a different achievable virtualized path, not proof that cross-host native routing is exclusively network-limited. [E1; Appendix T03]

The original 1500-inner-MTU custom tunnel modes provide a further sensitivity check. Guest VXLAN reaches 4.486 Gb/s with four streams versus 4.597 Gb/s at inner MTU 1450; host VXLAN reaches 4.002 versus 3.835 Gb/s. The small, mixed changes do not establish a consistent large benefit from increasing the inner MTU. Those modes require physical MTU 1550 and remain separate from the matched 1450-byte comparison. [E1; Appendix T03]

![Baseline mode performance and physical-host resource observations](../results/previous/paper-evidence-20261201/paper-draft/figures/baseline-modes.png)

The independent three-rebuild architecture study adds Cilium/macvtap and Cilium/bridge (T14–T15). Their comparison measures the attachment change within the Cilium guest-overlay architecture. Comparing Cilium/bridge with host VXLAN/bridge reduces the attachment mismatch but also changes forwarding and tunnel placement. The newer host bridge/macvtap control (T27) changes attachment while retaining host encapsulation; it has only one completed block. Custom guest VXLAN is represented in T05 and component studies, but lacks a full-package rebuild comparison. Cilium is not assumed to substitute for that missing control.

## 5 Complete tunnel path latency


To reduce the attachment and reboot confounds, we alternate each custom tunnel with a bypass path while retaining VM boots, attachment, queue counts and allowed CPU masks within that mode. Guest bypass changes remote PodCIDR routes to direct next hops while leaving the tunnel device and its static state in place. Host bypass changes the same bridge's remote uplink between the VXLAN device and the physical interface, retaining the same guest TAPs. The experiment uses five pairs per mode with balanced tunnel/bypass order and separate untraced 30-second RR invocations.

<!-- table T06 begin -->

### T06. Paired complete tunnel-path latency cost

Same boots/attachments within each custom mode; balanced order; 30 s per untraced observation. Extra is tunnel minus bypass per pair. It includes scheduling, batching and forwarding effects, not only header construction.

| Mode | Pairs | Bypass RR µs | Tunnel RR µs | Paired extra µs | Extra range µs |
| --- | --- | --- | --- | --- | --- |
| vm-vxlan-1450 | 5 | 721.710 ± 45.742 | 946.164 ± 42.946 | 224.454 ± 46.783 | 167.270–270.080 |
| host-vxlan-1450 | 5 | 756.804 ± 129.852 | 1013.568 ± 14.630 | 256.764 ± 117.637 | 134.810–448.160 |

<!-- table T06 end -->

Every paired mean-latency difference is positive. The guest path adds 224.5 ±46.8 µs and the host path 256.8 ±117.6 µs per request/response transaction. These paired results establish a cost of the complete tunnel path with the stated controls. They include forwarding, outer lookup, batching, receive processing, interrupts and scheduling effects induced by the path; they do not isolate the CPU cost of constructing a VXLAN header. Fresh benchmark Pods/connections and automatic CPU placement can still alter RSS and scheduling behavior. No paired throughput experiment accompanies these latency controls. [E2]

![Paired complete tunnel-path penalty](../results/previous/paper-evidence-20261201/paper-draft/figures/paired-tunnel-cost.png)

Separate instrumented runs help distinguish common VXLAN helpers from the surrounding forwarding work. The VXLAN build-SKB helper averages roughly 3.1 µs per call under Cilium, 3.4–3.5 µs in the custom guest tunnel and 3.3 µs in the host tunnel. Header-pull helpers are also on the scale of a few microseconds. These observed durations include probe overhead and offload preparation; they cannot establish an exact uninstrumented header-writing cost. They provide no support for attributing a hundreds-of-microseconds transaction gap to a custom header-building algorithm. [E2; Appendix T20]

For the host tunnel, instrumented vhost handle_tx means are approximately 108–110 µs versus 52–55 µs in bridge bypass. The full VXLAN transmit callback includes outer UDP/IP transmission and downstream work. These synchronous callback observations locate extra work in the host backend, but their nested inclusive times overlap and cannot be summed into a transaction-latency budget. The trace windows also perturb execution: instrumented-run RR means exceed the corresponding untraced point means by approximately 10–34%, depending on mode and path. [E2; Appendix T20–T21]

These traces narrow attribution: the selected helper observations do not support explaining the hundreds-of-microseconds RR differences by a uniquely expensive custom header-building routine. Host backend callbacks expose additional synchronous work on the tunnel path, motivating the queue and affinity interventions below. Callback durations can cover batches and nested work; they are not per-packet costs and cannot be summed into a transaction budget.

A function-column view of the saved instrumented runs is provided in [Table E](../results/previous/paper-revision-20261202/table-E-historical/table-E.md). Its final column is the observed instrumented RR aggregate, not a sum of inclusive callback means. Exact counts and symbols remain available in the companion JSON. The [fresh report table definitions](final-report-tables.md) include the planned full-package custom guest comparison; no new measurements are substituted here.

## 6 Targeted forwarding and host resource optimizations

### 6.1 Queue parallelism


Host diagnostics identify concentrated backend work despite substantial machine-wide idle capacity. In the original one-queue host reference, the busiest sender vhost task averages about 84% of one logical CPU. The physical NIC already distributes traffic over multiple hardware queues, so additional physical queue capacity alone does not remove the VM/backend concentration.

We increase the endpoint VMs' experiment NICs from one to two virtio queue pairs, allowing networking backend work to spread across more tasks. The intervention changes only the managed worker experiment interfaces and is followed by restoration. We repeat comparable queue controls for Cilium and custom guest VXLAN.

<!-- table T08 begin -->

### T08. Queue intervention and reversal

Default idle and old forwarding profiles. Missing single-stream controls are shown as —. Queue effect is +39.6% host, +12.5% guest, approximately +1% Cilium in their respective blocks.

| Condition | n four-stream | Four Stream | Single Stream |
| --- | --- | --- | --- |
| Host: one queue | 5 | 4.013 ± 0.130 | 3.587 ± 0.071 |
| Host: two queues | 5 | 5.601 ± 0.156 | 3.326 ± 0.130 |
| Host: restored one | 3 | 3.854 ± 0.076 | — |
| Cilium: one queue | 3 | 4.148 ± 0.128 | — |
| Cilium: two queues | 5 | 4.190 ± 0.276 | 3.318 ± 0.345 |
| Cilium: restored one | 3 | 3.996 ± 0.107 | — |
| Guest: one queue | 3 | 4.662 ± 0.136 | — |
| Guest: two queues | 5 | 5.245 ± 0.504 | 2.607 ± 0.320 |
| Guest: restored one | 3 | 4.605 ± 0.120 | — |

<!-- table T08 end -->

Host four-stream throughput increases from 4.013 to 5.601 Gb/s, approximately 39.6%, and returns to 3.854 Gb/s after restoring one queue. The comparable custom guest improvement is approximately 12.5%, while Cilium changes by only about 1%. Queue capacity is therefore not a universal overlay remedy; the host architecture benefits most in these controls.

The throughput benefit also has tradeoffs. Host single-stream throughput falls from 3.587 to 3.326 Gb/s, and sender retransmission/reordering indicators increase. The sender retransmission ratio rises from about 0.848 to 4.467 per 1000 TCP OutSegs. These Pod TCP counters describe transport behavior, not an equivalent physical-packet loss percentage. The observations support greater backend parallelism with TCP-processing tradeoffs rather than a clean reduction in every form of networking overhead. [E1; Appendix T10]

The increased TCP ratios are transport-side diagnostic indicators, not a measured physical-packet loss percentage. Reordering could contribute to retransmissions, but the observations do not establish that causal chain. The queue intervention and its reversal provide stronger evidence of an actionable backend constraint than a descriptive trace duration alone.

### 6.2 Vhost task affinity


With two queues enabled, we constrain the vhost tasks associated with each endpoint VM to selected CPUs on its physical hypervisor. The policy selects two logical CPUs on distinct physical cores, preferring the experiment NIC's NUMA node and avoiding CPU 0 where possible. Tasks are assigned alternately with sched_setaffinity; the measured three-task assignments are CPUs 1, 2 and 1. Original masks permit CPUs 0–15. We verify the masks and restore them after measurement, before any queue change can replace task IDs. This does not pin VM vCPUs or reserve exclusive cores.

<!-- table T09 begin -->

### T09. Host vhost affinity intervention at two queues

Mean ± invocation SD; three/five/three observations. Host CPU cost uses both physical hosts and already includes guest execution; it is not isolated VXLAN CPU time or energy. Affinity gain ≈13.5%.

| Condition | n | Four Stream | Host CPU s/GB | Sender retrans/1000 OutSegs |
| --- | --- | --- | --- | --- |
| Before pinning | 3 | 5.664 ± 0.035 | 10.647 ± 0.223 | 4.264 ± 0.130 |
| Pinned | 5 | 6.427 ± 0.147 | 9.825 ± 0.277 | 3.428 ± 0.350 |
| Restored masks | 3 | 5.665 ± 0.094 | 10.616 ± 0.073 | 4.101 ± 0.213 |

<!-- table T09 end -->

The separate two-queue affinity block increases throughput from 5.664 to 6.427 Gb/s, approximately 13.5%. Restoring the original masks returns it to 5.665 Gb/s. The host CPU-cost proxy also decreases, from about 10.647 to 9.825 CPU-seconds per application GB. The reversal strengthens attribution to the affinity intervention, although it does not distinguish migration, cache, NUMA and CPU-sharing contributions individually.

The 6.427 Gb/s configuration uses the older forwarding profile at default idle. It is not the later combined BPF/idle package, and there is no corresponding full affinity control for custom guest VXLAN. It must remain separate from an equal-tuning implementation ranking or a measured small-request latency improvement. [E1]

![Vhost affinity intervention and restoration](../results/previous/paper-evidence-20261201/paper-draft/figures/affinity.png)

The affinity intervention changes hypervisor task placement, not guest vCPU scheduling. Improved cache locality, reduced migration, NUMA placement and reduced contention are candidate explanations; these contributions were not isolated.

### 6.3 Guest forwarding and physical host idle policy


We next use Cilium-supported BPF guest forwarding while retaining host Linux VXLAN and its bridge. The guest profile enables kube-proxy replacement, BPF masquerading and bpf.hostLegacyRouting=false. Kube-proxy's Service handling is replaced by Cilium's eBPF service implementation. Native Pod destinations remain within the non-masqueraded routing CIDR, preserving Pod source addresses. Service replacement and BPF masquerading are shared prerequisites in the matched legacy/BPF host control; the requested guest forwarding setting differs between them.

This distinction matters because the throughput and RR benchmarks use direct Pod-to-Pod traffic. We do not attribute their changes specifically to Service load balancing or to source NAT. The forwarding control instead asks whether the supported guest datapath shortens the native forwarding path around the unchanged physical tunnel.

Separately, we compare default idle policy with a temporary 10 µs CPU latency QoS request on both physical hosts. The request restricts eligible CPU idle states; it is not a packet-latency guarantee or frequency setting. Five same-profile pairs retain VM boots, queues and affinity masks while changing idle policy. Effective policy, restoration and idle-state counters are recorded.

<!-- table T11 begin -->

### T11. Guest forwarding and paired idle-policy conditions

B2/C: five 30 s observations per policy/profile. Idle conditions are paired within a profile/boot; different forwarding profiles use separate setups. Both host profiles share BPF service/masquerade prerequisites. Cilium reference retains its original forwarding profile. P99 columns average invocation P99 values.

| Profile | Default RR µs | 10µs RR µs | Mean change % | Default P99 µs | 10µs P99 µs |
| --- | --- | --- | --- | --- | --- |
| host-vxlan-routing-legacy-1450 | 1007.952 ± 23.758 | 514.108 ± 10.416 | -48.99 | 1745.600 | 1019.600 |
| host-vxlan-routing-bpf-1450 | 810.660 ± 57.375 | 400.762 ± 15.732 | -50.56 | 1435.400 | 817.000 |
| vm-vxlan-bpf-1450 | 758.658 ± 178.839 | 408.726 ± 52.509 | -46.13 | 1437.400 | 879.000 |
| vxlan | 759.718 ± 122.518 | 400.440 ± 25.327 | -47.29 | 1414.200 | 852.200 |

<!-- table T11 end -->

At default idle, host BPF forwarding reduces mean RR latency from 1008.0 to 810.7 µs relative to its prerequisite-matched legacy control, a 19.6% change across their separate setups. The additional idle constraint reduces the BPF host result to 400.8 µs. BPF guest VXLAN and the Cilium reference also approach 400 µs under the same policy. Thus, low wake-up latency benefits multiple tunnel placements; this component experiment does not establish a universal host latency win.

An independent original-profile screening block reproduces a 960.7 to 502.4 µs reduction without first changing the guest BPF prerequisites. A separate three-round path-by-idle experiment reduces both bypass and tunnel latency and yields a positive reduction in the tunnel penalty in every round. Its mean interaction is 276 ±205 µs, with broad variation. These controls support an idle-policy contribution to apparent tunnel-path latency, while the remaining constrained-policy tunnel penalty shows that wake-up policy does not remove all path cost. [E2, E6; Appendix T19, T23]

The default-idle forwarding-throughput collection provides five single-stream and five four-stream observations per profile. Host BPF forwarding reaches 3.808 and 4.090 Gb/s, while custom guest BPF forwarding reaches 3.832 and 4.698 Gb/s. These are separate default-idle throughput conditions, not throughput measured alongside the roughly 400 µs constrained-idle RR results. There is no fresh matched-prerequisite legacy throughput control, so comparisons to the earlier baseline are configuration comparisons across collection blocks. [E4; Appendix T13]

The baseline custom guest traces execute approximately 21,000 selected guest ip_forward calls per endpoint during the trace window, while the Cilium overlay's available probe records zero selected calls. Hook snapshots show generic native ingress on the custom tunnel and dedicated overlay ingress/egress on Cilium's tunnel. In the later supported BPF guest-forwarding traces, selected guest ip_forward hits fall to zero while physical-host VXLAN and bridge forwarding remain active. This supports a change in forwarding integration, not replacement of Linux VXLAN. [E2, E3; Appendix T22]

The trace observation validates a change in the selected forwarding stages while preserving host encapsulation. It does not establish a reduction in context switches or prove that fewer function calls caused the latency change. The idle intervention is paired within a forwarding profile; the forwarding profiles use separate setups. T13's throughput runs remain separate default-idle measurements, with no fresh prerequisite-matched legacy throughput control.

## 7 Combined package architecture comparisons

### 7.1 Cilium versus host VXLAN across three rebuilds


The final experiment applies the complete package to Cilium/macvtap, Cilium/bridge and host VXLAN. Optimized profiles use supported BPF guest forwarding/services/masquerading, two experiment NIC queues, NUMA-aware vhost task affinity and temporary 10 µs physical-host idle QoS during each ordinary invocation. Cilium variants retain guest VXLAN; the host architecture retains native Cilium guests over physical-host VXLAN. Baselines use the original guest profile, one queue, broad vhost masks and default idle policy. Normal offloads remain enabled in both profiles.

The H-labelled rows of the consolidated performance table in Section 4 (T14) contain this six-condition study; this section uses those same observations to assess the combined package and host-versus-guest architecture contrasts.

The host package reduces mean RR latency from 982.2 to 263.3 µs and P99 from 1657.3 to 582.8 µs, while four-stream throughput increases from 4.020 to 5.583 Gb/s. Relative to its own baseline, these correspond to 73.2% lower mean latency, 64.8% lower P99 and 38.9% higher four-stream throughput. Single-stream throughput increases more modestly, by 5.0%.

Against optimized Cilium/macvtap, the tuned host architecture provides 35.6% lower mean RR latency, 34.0% lower P99, 8.7% higher single-stream throughput and 38.6% higher four-stream throughput. Every one of those comparisons has a favorable direction in all three rebuild blocks. Against optimized Cilium/bridge, host VXLAN also improves all four metrics. These observations show that the host win is not explained by giving it the more favorable macvtap attachment; in this deployment, macvtap is the faster of the two Cilium attachments.

<!-- table T15 begin -->

### T15. Final package and architecture contrasts

Ratios of equally weighted rebuild means, not averages of per-block percentage changes. Negative latency and positive throughput changes favor the named treatment.

| Comparison | Mean RR % | P99 % | Single % | Four % |
| --- | --- | --- | --- | --- |
| cilium-macvtap package | -41.95 | -34.02 | +7.27 | -1.80 |
| cilium-bridge package | -43.61 | -36.81 | -8.92 | -9.70 |
| host-vxlan package | -73.20 | -64.84 | +4.97 | +38.88 |
| baseline bridge vs macvtap | +13.79 | +8.84 | -4.89 | -6.79 |
| baseline host vs Cilium bridge | +22.48 | +13.85 | +16.76 | +5.14 |
| baseline host vs Cilium macvtap | +39.37 | +23.92 | +11.05 | -2.00 |
| optimized bridge vs macvtap | +10.54 | +4.25 | -19.25 | -14.29 |
| optimized host vs Cilium bridge | -41.78 | -36.64 | +34.57 | +61.70 |
| optimized host vs Cilium macvtap | -35.64 | -33.95 | +8.67 | +38.59 |

<!-- table T15 end -->

The package does not improve all architectures equally. Cilium/macvtap improves latency and modestly improves single-stream throughput but has no demonstrated four-stream gain. Cilium/bridge improves latency while single- and four-stream throughput regress in every rebuild block. The final experiment therefore measures an interaction between the architecture and the package rather than a universal tuning gain.

This study does not include the custom per-VM Linux VXLAN mode. Earlier experiments show custom guest strengths and selected tuning effects, but they do not supply an independently rebuilt, fully optimized custom guest comparison. The defensible final ranking is tuned host VXLAN versus the tested tuned Cilium guest-overlay architectures. [E5]

![Final baseline and optimized architecture comparison](../results/previous/paper-evidence-20261201/paper-draft/figures/combined.png)

### 7.2 Native routing and host attachment extension

<!-- table T27 begin -->

### T27. Native and host attachment extension with one completed rebuild block

Mean ± invocation SD across five repetitions per workload, within one setup per condition. These are not between-rebuild SDs. P99 is the average of invocation P99s. Pod MTU 1450 and physical MTU 1500; native guest NIC MTU 1500, host-tunnel guest NIC MTU 1450. Only successful complete block-1 cases are selected. [E8]

| Architecture | Profile | Mean RR µs | P99 RR µs | Single Stream | Four Stream |
|---|---|---:|---:|---:|---:|
| Native/macvtap | baseline | 537.074 ± 286.646 | 1289.000 ± 182.040 | 5.771 ± 0.403 | 8.832 ± 0.162 |
| Native/macvtap | optimized | 144.166 ± 3.496 | 319.000 ± 49.193 | 8.695 ± 0.337 | 9.289 ± 0.022 |
| Host VXLAN/bridge | baseline | 1000.176 ± 26.990 | 1755.800 ± 42.323 | 3.520 ± 0.075 | 4.080 ± 0.262 |
| Host VXLAN/bridge | optimized | 245.426 ± 28.187 | 555.600 ± 53.612 | 3.685 ± 0.194 | 5.522 ± 0.295 |
| Host VXLAN/macvtap | baseline | 934.108 ± 41.368 | 1559.200 ± 46.580 | 3.566 ± 0.145 | 3.897 ± 0.182 |
| Host VXLAN/macvtap | optimized | 259.582 ± 35.564 | 591.400 ± 76.843 | 3.023 ± 0.287 | 4.525 ± 0.407 |

<!-- table T27 end -->

Native routing benefits from the full package: single-stream throughput rises 50.7%, four-stream throughput rises 5.2%, and mean RR latency falls 73.2%. This establishes a measured tuned no-tunnel reference for this block. Optimized host bridge remains 40.6% below optimized native in four-stream goodput and has 70.2% higher mean RR latency. The gap concerns complete architectures, not isolated header processing.

At baseline, host macvtap and bridge deliver similar throughput, with lower mean RR point estimates for macvtap. Under the optimized package, macvtap instead delivers approximately 18% lower single- and four-stream throughput than bridge. Macvtap's own single-stream throughput falls 15.2% after tuning, although mean latency and four-stream throughput improve. The package therefore has attachment-dependent tradeoffs. The optimized latency difference, 259.6 versus 245.4 µs, is small relative to the within-condition variation. The completed block does not identify whether queue distribution, affinity interactions or other attachment behavior caused the throughput difference.

These results do not support removing the bridge as a sufficient performance remedy. They also do not establish reproducibility across rebuilds: five repetitions within one setup cannot replace the two missing rebuild blocks. The 5.522 Gb/s optimized host-bridge result is descriptively close to the earlier study's 5.583 Gb/s, but the cohorts are not pooled and this similarity does not complete the new comparisons' replication. [E5, E8]

### 7.3 CPU activity and approximate cost per unit of work


The final study monitors both endpoint guests and both physical hosts during every ordinary invocation. Host CPU totals already include VM execution, so guest and physical-host values describe overlapping scopes and must not be added together.

<!-- table T16 begin -->

### T16. Final host and guest CPU activity

Each role sums its two machines during active windows and averages rebuild means. Host totals include VM execution; host and guest columns must not be added together.

| Architecture | Profile | RR host cores | RR guest cores | Four host cores | Four guest cores |
| --- | --- | --- | --- | --- | --- |
| cilium-macvtap | baseline | 2.690 | 0.955 | 6.128 | 2.774 |
| cilium-macvtap | optimized | 2.772 | 1.132 | 6.859 | 2.948 |
| cilium-bridge | baseline | 2.673 | 0.980 | 6.127 | 2.802 |
| cilium-bridge | optimized | 2.715 | 1.113 | 6.884 | 2.916 |
| host-vxlan | baseline | 2.424 | 0.899 | 5.668 | 1.852 |
| host-vxlan | optimized | 3.222 | 0.887 | 6.586 | 2.037 |

<!-- table T16 end -->

During four-stream throughput, optimized host VXLAN has slightly lower physical-host CPU activity than optimized Cilium/macvtap while sustaining substantially more application throughput. During RR, the host architecture has higher physical-host activity but lower guest activity and completes more transactions per second. We therefore also report CPU cost per unit of application work in Appendix T17, computed within each invocation before averaging within boots and across rebuilds.

<!-- table T17 begin -->

### T17. Final CPU cost per unit of application work

NEW derived summary of existing H observations: compute the ratio within each invocation, average within each rebuild, then summarize three rebuild means. RR and four-stream throughput are separate workloads. These are whole-host proxies, not exclusive networking cost or energy.

| Architecture | Profile | Host CPU µs/transaction | Host CPU s/application GB |
| --- | --- | --- | --- |
| cilium-macvtap | baseline | 1903.995 ± 96.104 | 11.963 ± 0.132 |
| cilium-macvtap | optimized | 1134.377 ± 59.302 | 13.636 ± 0.090 |
| cilium-bridge | baseline | 2155.045 ± 225.156 | 12.828 ± 0.072 |
| cilium-bridge | optimized | 1229.488 ± 33.063 | 15.972 ± 0.434 |
| host-vxlan | baseline | 2388.305 ± 167.019 | 11.295 ± 0.144 |
| host-vxlan | optimized | 846.129 ± 5.135 | 9.442 ± 0.147 |

<!-- table T17 end -->

The newly derived final-study cost summary is consistent with this distinction. Optimized host VXLAN uses approximately 9.442 host CPU-seconds per application GB in the four-stream workload, versus 13.636 for optimized Cilium/macvtap. Its host CPU cost per RR transaction is approximately 846 versus 1134 µs. These ratios describe useful application work across the complete measured hosts; they do not assign those CPU times exclusively to packet encapsulation.

These measurements are compatible with moving encapsulation outside the guest's two-vCPU allocation and using physical-host resources effectively. They include application, virtualization, diagnostics and background work, and do not identify exclusive encapsulation CPU cost. The network processing stages do not have identical CPU quotas across placements. Host resource access is part of the complete architecture outcome, and no electrical power or energy measurement was collected. [E5]

Raw CPU observations are timestamped cumulative /proc/stat counters over an interior active window. Busy CPU-seconds are derived from user, nice, system, IRQ and softirq increments; guest execution is already included in host accounting. Host totals include application, guest, virtualization, monitoring and background work. They are not isolated encapsulation measurements, and host and guest totals must not be added together.

Cost ratios combine each host's busy CPU-seconds divided by its own observed duration with the benchmark's invocation-wide rate. CPU µs/transaction is busy-core equivalents divided by RR operations/s, multiplied by one million; CPU-seconds/application GB is busy-core equivalents divided by application Gb/s divided by eight. Ratios are computed per invocation before aggregation. CPU windows are shorter than the nominal 30-second benchmark and use SSH-receipt timestamps, so the ratios assume the sampled window represents the full-run rate. They are approximate supporting proxies, not exact CPU time per completed transaction. Small SD quantifies replication variability, not alignment accuracy. Higher total CPU activity can coexist with lower CPU per unit of work when throughput increases faster than busy-core equivalents. Electrical energy was not measured. [E5]

## 8 Discussion and future work

The evidence supports different conclusions at different levels. T04 shows that reduced Pod MTU alone does not explain the large native-to-overlay gap. T05 shows baseline placement tradeoffs rather than a universal host advantage. T06 establishes an additional complete-path latency cost within both custom architectures. Queue and affinity interventions, including reversals, show that host backend execution is an important performance constraint in the tested host architecture. Guest forwarding and physical-host idle policy affect different parts of the path; neither is equivalent to removing Linux VXLAN.

### 8.1 Bridge shortcut and alternatives for future work

Our custom hypervisor TC shortcut redirects exact benchmark flows between TAP and VXLAN ports, bypassing the observed Linux bridge-forwarding stage while retaining Linux VXLAN. Its single five-second pass-through/redirect correctness runs show only a small mean change, approximately 1024 to 1012 µs, with slightly worse P99. Separate traces establish the intended path, but these short observations do not demonstrate a repeatable performance benefit. We exclude the shortcut from the final package and do not present its kernel forwarding shortcut as kernel bypass. [E7; Appendix T24]

The shortcut is negative exploratory evidence: its path change was verified, but one five-second run per condition cannot establish either a repeatable gain or equivalence. Together with the single-block macvtap result, it cautions against assuming that removing bridge forwarding is sufficient. It is not included in the combined package.

The optimized host overlays remain below the 10 Gb/s link rate in the measured workloads, while tuned native reaches 9.289 Gb/s in the extension. This motivates investigating backend batching, queue distribution, copies, offloads and acceleration. It does not establish NIC saturation, identify one limiting kernel function, or prove that kernel bypass is required or would achieve line rate. A future DPDK or other bypass implementation should be compared under matched offered load and explicit CPU budgets, with per-core backend load, packet rates, batch sizes and CPU migrations measured alongside application performance.

### 8.2 Scope and incomplete comparisons

The three-rebuild Cilium/host study is the primary architecture comparison; the one-block native/macvtap extension is supplementary. Neither includes custom guest VXLAN with the full package and matched network-processing CPU budgets. Neither evaluates hardware diversity, tenant scaling, interference, migration, energy or request latency during throughput saturation. Configuration ordering is rotated rather than fully balanced. Earlier component studies use separate boots and prerequisites; their best latency and throughput must not be combined into an unmeasured configuration.

Trace timings are descriptive, instrumented, inclusive and potentially batched. Probe counts establish selected path activity, not total kernel work or context-switch counts. Scheduler statistics were disabled in some collections, limiting scheduler-wait attribution. Direct Pod traffic does not isolate service load-balancing or masquerading benefits. The earlier same-node Pod results were not repeated with the full package and are not part of the head-to-head cross-host comparison.

## 9 Conclusion

Baseline host placement does not dominate guest VXLAN across workloads. Paired tunnel/bypass controls expose complete-path latency costs, while backend queue and affinity interventions produce reversible host throughput gains. Supported guest forwarding and physical idle constraints further reduce latency. Across three independent rebuilds, the combined host-VXLAN/bridge package outperforms the tested optimized Cilium guest overlays. A separate single completed block shows that tuned native routing remains substantially faster and that replacing the host bridge with macvtap does not improve optimized throughput. The evidence favors tuning the complete architecture and preserving a native reference; universal placement claims, a fully optimized custom-guest comparison and the benefit of kernel bypass remain unresolved.

## Evidence references

[E1] [Monitored baseline, queue and affinity study](../results/previous/extended-study-20261125T042706Z/collection.json). [Analysis and original figures](../results/previous/extended-study-20261125T042706Z/analysis/report.md).

[E2] [Paired tunnel/bypass and path-by-idle study](../results/previous/latency-isolation-20261125T144819Z/collection.json). [Paired results, instrumentation checks and kernel timings](../results/previous/latency-isolation-20261125T144819Z/analysis/report.md).

[E3] [Guest forwarding and paired idle-policy study](../results/previous/host-latency-20261125T183320.140179Z/collection.json). Trace cases are diagnostic evidence; default/10 µs measurement cases are separate primary latency conditions.

[E4] [Default-idle forwarding-throughput study](../results/previous/host-followup-workflow-20261125T194314.961685Z/throughput/collection.json).

[E5] [Final three-rebuild head-to-head collection](../results/previous/vxlan-head-to-head-20261127T204024.237020Z/collection.json). [Final source/coverage audit](../results/previous/vxlan-head-to-head-20261127T204024.237020Z/analysis-primary/collection-audit.json).

[E6] [Independent original-profile idle screening](../results/previous/host-latency-20261125T181639.324738Z/collection.json).

[E7] [Custom TC shortcut correctness smoke](../results/previous/bpf-integration-smoke-20261125T171045.529636Z/manifest.json) and [separate execution trace](../results/previous/integrated-host-bpf-trace-20261125T175202.363427Z/validation.json).

[E8] [Native and host-macvtap extension](../results/previous/new-trials-20261201/primary/collection.json). Only six passed block-1 cases are selected; incomplete and failed attempts remain in the source manifest. [Selected invocation-level data](../results/previous/paper-revision-20261202/new-block-observations.csv).

## Appendix guide

The [historical data appendix](../results/previous/paper-evidence-20261201/paper-draft/data-appendix.md) retains T01–T26. T27 and its selected invocation and block summaries are provided with the [revised editable Word manuscript](../results/previous/paper-revision-20261202/paper-draft.docx). Original raw collections and previous drafts remain preserved.
