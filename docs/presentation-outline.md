# Proposed presentation content and speaking notes

**Format:** 15 proposed slides, 60 seconds each, approximately 15 minutes total.
This is a content outline, not a slideshow. Speaking notes are a draft script;
allow brief pauses to point to the values or paths. Target about 120–130 spoken
words per minute and advance at the one-minute mark.

The structure follows **question and methodology → experiments and what they
measure → measured takeaways and remaining tests**. Author status labels are
preparation notes, not necessarily text to put on the audience-facing slide:

- **MEASURED:** completed observations support the stated, scoped takeaway.
- **MEASURED; EXTENSION PENDING:** existing result is complete, but a broader
  conclusion awaits one of the newly implemented tests.
- **IMPLEMENTED; UNMEASURED:** automation exists; live correctness and results
  remain pending CloudLab access. Do not fill these slides with predictions.
- **OPEN; NOT IMPLEMENTED:** a remaining question that the two new tests do not
  address, such as matched-load CPU accounting or equal networking CPU budgets.

## Slide 1 — Where should the overlay live

**Duration:** 1 minute. **Section:** Question.

**Author status:** MEASURED; EXTENSION PENDING. We can compare tested deployments;
we cannot claim a universal placement winner.

**On-slide content**

- Kubernetes runs inside VMs; VXLAN can run inside the guest or on the hypervisor.
- Question: how do placement, forwarding and host-resource configuration affect performance?
- Goal: identify useful architectures and bottlenecks, not assume placement alone determines performance.

**Speaking notes**

Our question is where to place the overlay when Kubernetes runs inside virtual
machines. One option is to let Cilium encapsulate Pod traffic inside each guest.
Another is to route Pod IPs natively inside the guests and provide VXLAN beneath
them on the physical hosts. Moving the tunnel also changes forwarding integration,
VM attachment and access to CPU resources, so this is more than moving a header
operation. We approach the question in stages: establish a native reference,
compare baseline deployments, then investigate and tune the host architecture.
The evidence identifies a successful tuned host configuration, while the new
controls address remaining attachment and native-reference questions. We should
present a conditional architecture result rather than recommend one placement
for every deployment.

**Evidence:** Draft §§1–2; T01–T02. No performance claim on this opening slide.

## Slide 2 — The three tunnel paths

**Duration:** 1 minute. **Section:** Methodology.

**Author status:** MEASURED. The original custom guest and host modes have
unequal attachments; the final study adds a Cilium bridge attachment control.

**On-slide content**

```text
Cilium guest: Pod → Cilium/Linux VXLAN → virtio → macvtap → physical NIC
Custom guest: Pod → native Cilium/routing → Linux VXLAN → virtio → macvtap → NIC
Custom host:  Pod → native Cilium → virtio → TAP → bridge → Linux VXLAN → NIC
```

- All three use Linux kernel VXLAN; no DPDK/AF_XDP kernel bypass.
- Inner/Pod MTU 1450 and physical MTU 1500 for the principal placement comparison.

**Speaking notes**

These paths distinguish Cilium's guest tunnel from our custom guest tunnel and
our host tunnel. Cilium and both custom modes use Linux kernel VXLAN; our custom
implementation configures the tunnel and surrounding forwarding rather than
introducing a different packet encoder. In the guest modes, packets are
encapsulated before crossing virtio and macvtap. In the host mode, unencapsulated
traffic crosses virtio and a TAP, then reaches a bridge and host VXLAN. A bridge
is a virtual switch; macvtap is another VM attachment mechanism. Both retain
kernel networking. Although inner and physical MTUs match, attachment and guest
transport MTU differ. This explains why we need controls before attributing a
performance difference solely to where encapsulation runs.

**Evidence:** T02; [architecture discussion](paper-draft.md#21-packet-paths).

## Slide 3 — What we measured and how we compared it

**Duration:** 1 minute. **Section:** Methodology.

**Author status:** MEASURED. Sampling units and cohort boundaries are essential.

**On-slide content**

- Fixed cross-host endpoint VMs; Pod-only TCP_RR, single-stream TCP and four-stream TCP.
- Earlier controls: generally five 30-second observations per condition; paired/reversal identities retained.
- Final study: 3 rebuild blocks × 6 cases × 5 repetitions × 3 workloads = 270 ordinary invocations.
- Final means weight rebuilds equally; SD is between rebuild means. Earlier SD is across runs/pairs.

**Speaking notes**

The cross-host tests use worker one and worker two on different physical hosts.
We measure request/response transaction latency and application throughput, with
one or four TCP streams. Those are separate workloads, so we do not measure
latency during concurrent throughput saturation. The earlier baseline and
component studies mostly contain five thirty-second observations per condition.
The final study rebuilds every architecture and profile in three blocks, giving
two hundred seventy ordinary invocations. Repetitions are averaged within each
boot before comparing rebuild means. This avoids treating fifteen repetitions
as fifteen independent rebuilds. We retain original reports and monitor both
endpoint guests and physical hosts. Separate captures validate paths; traced
and capture-validation benchmarks do not enter ordinary performance estimates.

**Evidence:** T01; final source/coverage audit. Explain that `n` counts invocations,
not streams or individual transactions.

## Slide 4 — Experiment 1 isolates reduced Pod MTU

**Duration:** 1 minute. **Section:** Experiments.

**Author status:** MEASURED; EXTENSION PENDING — **new optimized native test**.
The baseline MTU observation is complete; an optimized native ceiling is not.

**On-slide content**

**Measure:** change Pod MTU without adding a tunnel or changing macvtap attachment.
Guest and physical MTU remain 1500.

| No-tunnel mode | Pod MTU | Single Gb/s | Four-stream Gb/s |
|---|---|---|---|
| Native | 1500 | 5.847 ± 0.569 | 8.858 ± 0.287 |
| Direct-1450 | 1450 | 5.796 ± 0.182 | 8.312 ± 0.583 |

**Takeaway:** four-stream mean fell 6.2%; reduced MTU does not explain the full overlay gap.

**Speaking notes**

We first ask what happens when we reduce the Pod MTU before adding VXLAN. Native
and direct fourteen-fifty use the same macvtap attachment and fifteen-hundred-byte
transport. Single-stream throughput changes little. Four-stream throughput falls
from about eight point eight six to eight point three one gigabits per second,
a six point two percent change in this sequence. This is a packet-size control,
not a direct measurement of encapsulation processing. Direct fourteen-fifty
also has greater four-stream variability, and native latency is highly variable.
We should not present these observations as a precise causal latency effect or
a proven physical-link ceiling. The new optimized native experiment will provide
a tuned no-tunnel reference; it has not yet been measured.

**Evidence:** T04. Put latency variability in notes or backup material, not a
claim that lower MTU reliably improves latency.

## Slide 5 — Experiment 2 compares baseline tunnel placement

**Duration:** 1 minute. **Section:** Experiments.

**Author status:** MEASURED; EXTENSION PENDING — **new host macvtap test** reduces
an attachment gap, but does not supply a fully tuned custom guest comparison.

**On-slide content**

**Measure:** complete baseline deployments at inner MTU 1450, physical MTU 1500,
one queue, broad vhost affinity and default idle policy.

| Tunnel | Mean RR µs | Single Gb/s | Four-stream Gb/s |
|---|---|---|---|
| Cilium guest | 822 ± 53 | 3.143 ± 0.111 | 4.015 ± 0.181 |
| Custom guest | 964 ± 29 | 2.608 ± 0.148 | 4.597 ± 0.174 |
| Custom host | 1002 ± 12 | 3.603 ± 0.157 | 3.835 ± 0.109 |

**Takeaway:** no baseline architecture wins every workload.

**Speaking notes**

The matched-MTU comparison gives different winners for different metrics.
Cilium has the lowest request/response latency. Our custom guest tunnel has the
highest four-stream throughput. The host tunnel has the highest single-stream
throughput, but gains little when increasing to four streams. Relative to custom
guest VXLAN, moving to this host configuration improves single-stream throughput
but reduces four-stream throughput and has a higher mean latency. Therefore,
placement alone was not an overall success under baseline settings. These are
complete architecture comparisons: the custom guest uses macvtap while the host
uses a TAP and bridge. The new host macvtap test addresses that attachment choice,
while a fully tuned custom guest comparison remains a separate missing experiment.

**Evidence:** T05; five observations per workload, SD across invocations. These
numbers are from A2, not the later final head-to-head collection.

## Slide 6 — Supporting controls narrow the throughput bottleneck

**Duration:** 1 minute. **Section:** Experiments.

**Author status:** MEASURED. These controls narrow explanations; they do not
isolate one universal bottleneck.

**On-slide content**

| Supporting condition | Four-stream Gb/s | What it tests |
|---|---|---|
| Cross-host bridge, no tunnel | 8.858 ± 0.258 | Bridge-backed path capacity |
| Baseline host VXLAN | 3.835 ± 0.109 | Complete host tunnel path |
| Same-host VM control | 24.080 ± 0.510 | Separate local virtualized path |

- Bridge attachment alone cannot explain the host overlay's lower throughput.
- Larger inner MTU produced small, mixed changes; no consistent improvement.

**Speaking notes**

The no-tunnel bridge control reaches almost eight point nine gigabits per second,
well above baseline host VXLAN's three point eight. This means the bridge-backed
path can sustain much more traffic without the tunnel; it does not establish
that bridge processing has zero cost. A separate same-host VM test reaches
twenty-four gigabits per second, with captures and hardware counters confirming
that bulk traffic stays local. It uses different endpoints and host-network
traffic, so it is context rather than a matched Pod baseline. Together these
controls rule out a universal low ceiling from virtualization alone. Finally,
larger inner packets did not consistently help the custom tunnels. We therefore
investigate the combined tunnel and backend path rather than blame packet size
or the bridge alone.

**Evidence:** T03; same-host validation; original 1500-inner-MTU sensitivity modes.
The local result does not prove cross-host native is exclusively link-limited.

## Slide 7 — Paired controls measure the additional tunnel path

**Duration:** 1 minute. **Section:** Experiments.

**Author status:** MEASURED. This is a within-setup path intervention, not a new
clean-native deployment or a kernel-bypass experiment.

**On-slide content**

**Measure:** change routes or bridge uplinks on the same running VMs to use or
avoid VXLAN; five pairs per custom mode.

| Custom mode | Bypass RR µs | Tunnel RR µs | Paired added RR µs |
|---|---|---|---|
| Guest | 722 ± 46 | 946 ± 43 | 224 ± 47 |
| Host | 757 ± 130 | 1014 ± 15 | 257 ± 118 |

**Takeaway:** all ten paired mean-latency penalties were positive.

**Speaking notes**

Here we retain each prepared tunnel configuration and redirect benchmark traffic
either through VXLAN or around it. Guest bypass replaces the remote Pod routes;
host bypass connects the same bridge to the physical uplink instead of VXLAN.
VM boots, attachments, MTUs, queues and allowed CPU masks remain fixed within
each block. Benchmark Pods and connections are fresh for each invocation. Every
pair has higher latency through the tunnel. The additional cost includes
forwarding, interrupts, scheduling and batching, not just header construction.
The bypass retains tunnel-related configuration and should not replace the
separately collected native baseline. In particular, guest bypass is slower
than that earlier native point mean. These controls establish within-setup
latency penalties, not a definitive guest-versus-host ranking or a throughput penalty.

**Evidence:** T06–T07; paired-study path audits. Paired SD is over differences,
not obtained by adding or subtracting the displayed condition SDs.

## Slide 8 — Queue and affinity interventions improve host throughput

**Duration:** 1 minute. **Section:** Experiments.

**Author status:** MEASURED. This block uses older forwarding settings and
default idle; it is separate from the final combined package.

**On-slide content**

**Measure:** change backend parallelism and task placement, then restore the baseline.

| Host intervention | Before Gb/s | Changed Gb/s | Restored Gb/s |
|---|---|---|---|
| One → two queues | 4.013 ± 0.130 | 5.601 ± 0.156 | 3.854 ± 0.076 |
| Affinity at two queues | 5.664 ± 0.035 | 6.427 ± 0.147 | 5.665 ± 0.094 |

- Approximately 40% queue gain and 13.5% affinity gain in their respective blocks.
- More queues did not help every architecture; host retransmission/reordering indicators increased.

**Speaking notes**

Diagnostics showed concentrated sender vhost activity even while the host had
idle CPU capacity. We increased the worker experiment NICs from one to two
queues, and host four-stream throughput rose by about forty percent. Restoring
one queue returned throughput close to the earlier level. In a separate
two-queue block, pinning vhost tasks increased throughput by thirteen point five
percent; restoring the masks reversed that gain. These reversals provide stronger
bottleneck evidence than simply observing a fast local path. The intervention
pins networking backend tasks, not VM vCPUs, and does not reserve exclusive cores.
There are tradeoffs: single-stream throughput can fall and transport counters
worsen. These results do not supply matching latency measurements or a fully
optimized custom guest comparison.

**Evidence:** T08–T10. Queue counts are 5/5/3 observations for the host block;
affinity counts are 3/5/3. CPU-cost proxies are supporting estimates only.

## Slide 9 — Guest forwarding and host idle policy affect latency

**Duration:** 1 minute. **Section:** Experiments.

**Author status:** MEASURED. Forwarding changes are in the VM; idle QoS is on
both physical hosts. These are distinct interventions.

**On-slide content**

| Host VXLAN configuration | Mean RR µs |
|---|---|
| Legacy guest routing, default idle | 1008 ± 24 |
| BPF guest routing, default idle | 811 ± 57 |
| BPF guest routing, 10 µs host idle limit | 401 ± 16 |

- BPF host profiles share Service/masquerade prerequisites; Pod-to-Pod source IPs remain intact.
- Cilium's reference also approaches 400 µs with the idle constraint.

**Speaking notes**

The forwarding experiment keeps the host bridge and Linux VXLAN but changes
supported Cilium forwarding inside the guests. The host legacy and BPF controls
share kube-proxy replacement and BPF masquerading prerequisites. Their default-idle
means change from about one thousand eight to eight hundred eleven microseconds.
That profile comparison involves separate setups. Idle policy is then tested
in pairs within each profile, with unchanged boots and other settings. A temporary
ten-microsecond CPU latency request restricts deep physical-host idle states;
it does not guarantee ten-microsecond packet latency or set frequency. The BPF
host result approaches four hundred microseconds, but so does Cilium under the
same constraint. This identifies a general latency sensitivity rather than a
host-only placement advantage.

**Evidence:** T11–T13 and T23. Five policy pairs per profile. Do not attach the
old default-idle throughput values to these constrained-idle latency conditions.

## Slide 10 — Final study tests the complete optimization package

**Duration:** 1 minute. **Section:** Experiments and measured result.

**Author status:** MEASURED. Complete for the three tested architectures;
**custom guest VXLAN is not included**.

**On-slide content**

**Package:** BPF guest services/forwarding + two queues + vhost affinity + 10 µs host idle QoS.

| Optimized architecture | Mean RR µs | Four-stream Gb/s |
|---|---|---|
| Cilium/macvtap | 409 ± 9 | 4.028 ± 0.010 |
| Cilium/TAP/bridge | 452 ± 15 | 3.453 ± 0.081 |
| Host VXLAN/TAP/bridge | 263 ± 14 | 5.583 ± 0.045 |

**Relative to optimized Cilium/macvtap:** host mean RR −35.6%, P99 −34.0%,
single-stream +8.7%, four-stream +38.6%.

**Speaking notes**

The final study applies the same defined package to Cilium over macvtap, Cilium
over a bridge, and host VXLAN over a bridge. Each also has a fresh baseline.
Across three independent rebuild blocks, optimized host VXLAN has lower mean
and tail transaction latency and higher single- and four-stream throughput
than optimized Cilium over macvtap. All four comparison directions favor the
host in every block. The Cilium bridge control reduces the original attachment
mismatch, and the host also wins against that case. This validates the complete
optimized host architecture against these Cilium configurations. It does not
isolate each setting's contribution, equalize networking CPU budgets, or test
the custom guest tunnel with the full package. Those qualifications define the
scope of the result.

**Evidence:** T14–T15 and T18. SD is between three rebuild means, not across
individual transactions. Each metric/configuration has 15 invocations.

## Slide 11 — More CPU activity can accompany more throughput

**Duration:** 1 minute. **Section:** Measurement interpretation.

**Author status:** MEASURED CPU activity; **APPROXIMATE derived cost proxies**.
Aligned transaction counting and matched-load tests remain unimplemented.

**On-slide content**

| Final host VXLAN, four-stream | Baseline | Optimized |
|---|---|---|
| Throughput Gb/s | 4.020 | 5.583 |
| Host busy-core equivalents | 5.668 | 6.586 |

- Fixed-duration, maximum-rate tests do more work when capacity increases.
- Host CPU includes VM execution; do not add guest and host totals.
- CPU/GB and CPU/transaction are approximate whole-host proxies, not direct request-level timing.

**Speaking notes**

The optimized host uses more CPU each second, but also transfers more data each
second. Because the benchmark runs at its achievable rate, extra capacity is
immediately consumed. This differs from asking which configuration uses less
CPU at an equal traffic rate. We saved raw timestamped CPU counters and aggregate
busy time across logical CPUs on both hosts. We also derive cost per gigabyte
or transaction, but those ratios use a whole-test benchmark rate against an
interior CPU sampling window. They are approximate, not precise per-request
CPU costs, and a small SD does not remove that uncertainty. The stronger findings
remain throughput, latency and observed CPU activity. We did not measure electrical
power or aligned transaction counts.

**Evidence:** T16–T17; [metric definitions](handoff.md#measurement-metrics-and-interpretation-for-the-paper--december-1).
Keep CPU-cost ratios in supporting material rather than making a precise savings claim.

## Slide 12 — What the completed measurements establish

**Duration:** 1 minute. **Section:** Measured takeaways.

**Author status:** MEASURED. These conclusions survive the two pending controls
within their stated scope.

**On-slide content**

- Baseline tunnel placement has workload-dependent tradeoffs.
- Queue/affinity reversals and forwarding/idle controls identify useful interventions.
- The tuned host architecture beats the tested tuned Cilium guest overlays on this testbed.
- No convincing efficacy result for the custom TC bridge shortcut; all measured tunnels remain in the kernel.

**Speaking notes**

The completed experiments support three positive findings and an important
boundary. First, moving VXLAN to the host alone is not a universal win: the
baseline architectures favor different workloads. Second, the host architecture
responds to targeted interventions, with throughput reversals supporting the
queue and affinity effects and paired idle controls supporting latency changes.
Third, the final combined package beats both tested Cilium guest-overlay
attachments across repeated rebuilds. However, our custom TC redirect only has
short correctness observations; its small latency change is not a demonstrated
speedup. Traces locate executed stages but perturb timing and cannot be summed
into an RTT budget. The result is a supported configuration-level advantage,
not proof that encapsulation must always live outside a VM.

**Evidence:** T05–T24. Cilium/bridge throughput regressed under the package,
reinforcing that tuning benefits are architecture-dependent.

## Slide 13 — Incomplete extension: optimized native reference

**Duration:** 1 minute. **Section:** Pending experiment and expected contribution.

**Author status:** **IMPLEMENTED; UNMEASURED — NEW TEST 1.**
This is an incomplete experimental section, not an incomplete analysis of
already recorded data.

**On-slide content**

- Compare `direct-1450` baseline versus the full optimized native package.
- Same macvtap attachment; Pod MTU 1450; guest/physical MTU 1500; no VXLAN.
- Measure whether tuning also raises the native reference and lowers its latency.
- **Pending:** live correctness, mean/P99 RR, throughput, CPU activity and rebuild variation.

**Speaking notes**

Our native baseline was not given the full optimization package, so it is not
an optimized ceiling. The first new control compares native fourteen-fifty
baseline and optimized profiles while keeping the tunnel absent. It applies
the same guest forwarding, two-queue, affinity and idle settings, with fresh
rebuilds and separate path validation. The native-only schedule contains ninety
ordinary invocations across three blocks. This will show how much improvement
is available without any tunnel and whether the old native reference understated
that capacity. A matched architecture ranking should co-collect native and the
relevant tunnel cases in the same new study. The automation exists, but CloudLab
correctness and measurements are pending. We should leave result cells empty,
not predict that native must win.

**Evidence:** [optimized native guide](experiments/direct-1450-bpf.md).
This does not add matched offered-load tests or exact CPU/transaction accounting.

## Slide 14 — Incomplete extension: host attachment comparison

**Duration:** 1 minute. **Section:** Pending experiment and expected contribution.

**Author status:** **IMPLEMENTED; UNMEASURED — NEW TEST 2.**
The existing host/Cilium results remain measured; the best host attachment is open.

**On-slide content**

```text
Existing: VM → TAP → bridge → host VXLAN → physical NIC
New:      VM → macvtap      → host VXLAN → physical NIC
```

- Compare both attachments under baseline and full optimized profiles.
- Keep encapsulation on the host and match guest routing and MTUs.
- **Pending:** live stacking/path validation and performance; no presumed macvtap gain.

**Speaking notes**

The second new control asks whether our bridge-based host implementation leaves
performance available through another attachment. Macvtap must attach to the
host VXLAN device, not directly to the physical NIC, which would bypass the
tunnel. We compare bridge and macvtap under both baseline and optimized profiles,
using three rebuild blocks and one hundred eighty ordinary invocations. The
experiment holds host tunnel placement, guest routing and MTUs constant while
changing the attachment path. It can reveal a useful improvement, no material
change, or a regression; we have not measured which. Live libvirt and kernel
stacking also remain unverified. This extension sharpens the host implementation
comparison but does not supply a fully tuned custom guest comparison or equal
networking CPU budgets.

**Evidence:** [host VXLAN macvtap guide](experiments/host-vxlan-macvtap-1450.md).
Use a fresh collection, never append these cases to the completed final study.

## Slide 15 — Answer the question within the measured scope

**Duration:** 1 minute. **Section:** Measured conclusion and incompleteness summary.

**Author status:** Measured conclusion below; broader questions explicitly open.

**On-slide content**

> On this testbed, native Cilium guests over a tuned hypervisor VXLAN fabric
> outperform the tested tuned Cilium guest overlays.

| Broader question | Current status |
|---|---|
| How close is that to optimized native? | **Pending new native test** |
| Is bridge the best host attachment? | **Pending new macvtap test** |
| Does host beat fully tuned custom guest under matched CPU budgets? | **Open; not covered by those tests** |
| Are CPU-efficiency savings precise at equal load? | **Open; aligned-count/matched-load tests not implemented** |

**Speaking notes**

We can now answer the deployment question conditionally. For our tested hardware,
worker pair and tuning package, the provider-style host VXLAN architecture
outperforms the tested Cilium guest-overlay configurations. That result is
supported by three rebuilds, while the earlier controls explain important
tradeoffs and useful bottleneck interventions. We cannot extend it to everyone
or to every guest implementation. The optimized native test will establish a
better no-tunnel reference, and the host macvtap test will examine our attachment
choice. Neither will automatically resolve equal CPU budgets, multi-tenant
scaling, latency under saturation or exact CPU efficiency. The contribution is
a measured architecture result with clearly identified conditions and remaining
questions, rather than a universal rule about where VXLAN belongs.

**Evidence:** T14–T18 and T26. No extrapolation to energy, provider scale, failure
recovery or a fully optimized custom guest datapath.

## Preparation and source checklist

- Main prose: [paper draft](paper-draft.md). Its CPU interpretation has not yet
  been revised with the latest handoff qualifications; this outline uses those
  qualifications explicitly.
- Values and CSVs: [26-table appendix](../results/previous/paper-evidence-20261201/paper-draft/data-appendix.md).
- Final study: [impact report](vxlan-head-to-head-impact-report.md).
- Source selection: [paper evidence index](paper-evidence.md).
- New tests: [native](experiments/direct-1450-bpf.md) and
  [host macvtap](experiments/host-vxlan-macvtap-1450.md).
- Keep A2 baseline, paired-path, component-intervention and final-rebuild
  results in their own blocks. Changes between blocks are not matched contrasts.
- Show units and replication with each result. Earlier ± is invocation/pair SD;
  final-study ± is between-rebuild SD. P99 averages invocation percentiles.
- Do not label traces or five-second TC correctness smokes as performance
  repetitions. No new test results have been substituted for pending cells.
- If time is limited, simplify displayed tables before cutting the explanation
  of scope. Rehearse each script to the one-minute slide boundary.
