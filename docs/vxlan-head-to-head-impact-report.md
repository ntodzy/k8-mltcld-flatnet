# Primary VXLAN head-to-head: measured performance impact

The optimized provider-style host VXLAN backplane outperformed optimized Cilium
VXLAN over macvtap in this testbed: **35.6% lower mean transaction latency,
34.0% lower P99, 8.7% higher single-stream throughput and 38.6% higher four-stream
throughput**. Every one of these comparisons had the favorable direction in all
three rebuild blocks. The stock host configuration had higher latency than both
Cilium configurations. The result supports a tuned provider-managed backplane;
placing VXLAN on the hypervisor alone did not deliver the overall improvement.

## Primary evidence and method

Use only [`results/previous/vxlan-head-to-head-20261127T204024.237020Z/`](../results/previous/vxlan-head-to-head-20261127T204024.237020Z/)
for the numbers in this report. All **18 rebuild cases and 270 ordinary workload
invocations passed on their first attempts**, with measurement source fixed at
`ec87ccf`. Collection ran November 27, 14:40 through November 28, 01:38 CST,
approximately 10 hours 58 minutes. No smoke measurements, earlier collections,
failed attempts, or capture-instrumented measurements enter these estimates.

Each of three rebuild blocks tested all six architecture/profile combinations.
Each case used five separate 30-second invocations of TCP_RR, single-stream
TCP and four-stream TCP: **15 invocations per metric/configuration across three
independent cluster rebuilds**. Repetitions within a boot are averaged first;
rebuild means receive equal weight. Configuration and workload orders rotate.
The three-block schedule does not fully balance all six configuration positions.

The fixed client/server pair was worker-1 → worker-2 across two physical hosts.
Each endpoint VM had 2 vCPUs and 4 GiB RAM. Guest kernels were
`6.8.0-151-generic`; physical kernels were `6.8.0-149-generic`, held unchanged
throughout. Pod MTU was 1450 and physical MTU 1500. Guest/bridge transport MTU
was 1500 for Cilium tunnels and 1450 for host VXLAN, as required by encapsulation
placement. Physical NIC offloads/coalescing, `menu` idle governor, `schedutil`
frequency governor and KVM halt polling remained fixed. Frequency itself was
not pinned. All configurations use Linux kernel VXLAN.

| Architecture | Guest attachment | Encapsulation | Host bridge connection |
|---|---|---|---|
| Cilium/macvtap | virtio + direct/macvtap | Cilium guest tunnel, UDP 8472 | Direct physical attachment |
| Cilium/bridge | virtio + TAP/Linux bridge | Cilium guest tunnel, UDP 8472 | Physical NIC is a bridge port; no host tunnel |
| Host VXLAN | virtio + TAP/Linux bridge | Linux VXLAN on hypervisor, UDP 4789; native Cilium inside VM | TAPs connect to host VXLAN; physical NIC stays outside bridge |

| Setting | Baseline | Optimized package |
|---|---|---|
| Ordinary Cilium BPF and standard NIC offloads | Retained | Retained |
| Guest services/forwarding | Original Cilium profile and kube-proxy | Supported BPF guest forwarding, kube-proxy replacement, BPF masquerading |
| Guest experiment NIC queues | 1 | 2 |
| Managed vhost task affinity | Original broad masks | Explicit NUMA-aware pinning |
| Both physical hosts' idle policy | Default | Temporary 10 µs CPU latency QoS request |

The guest forwarding profile runs inside the Kubernetes VMs. The custom physical
host TC shortcut is excluded. Physical egress captures, guest tunnel devices,
bridge membership, full-size DF pings and live Cilium status validated every
case. The 18 separate validation benchmarks and 36 physical PCAPs are excluded
from performance statistics. Egress captures can contain GSO super-packets;
captured lengths are not exact wire-frame measurements.

## Master table

Latency is **TCP_RR request/response transaction latency**, including endpoint
processing, not one-way wire delay. Throughput is application throughput.
Values are **mean ± sample SD between the three rebuild means**. Each cell has
B=3 rebuilds and n=15 workload invocations. P99 is the average of invocation
P99s, not a percentile pooled over every transaction.

| Experiment | Mean RR baseline µs | Mean RR optimized µs | P99 baseline µs | P99 optimized µs | Single baseline Gb/s | Single optimized Gb/s | Four baseline Gb/s | Four optimized Gb/s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Cilium/macvtap | 704.8 ± 17.5 | 409.1 ± 8.9 | 1337.5 ± 30.3 | 882.4 ± 28.9 | 3.228 ± 0.102 | 3.463 ± 0.109 | 4.102 ± 0.077 | 4.028 ± 0.010 |
| Cilium/bridge | 801.9 ± 30.1 | 452.2 ± 15.5 | 1455.7 ± 44.0 | 919.9 ± 46.6 | 3.070 ± 0.027 | 2.796 ± 0.097 | 3.823 ± 0.036 | 3.453 ± 0.081 |
| Host VXLAN | 982.2 ± 10.8 | 263.3 ± 14.2 | 1657.3 ± 16.3 | 582.8 ± 27.4 | 3.585 ± 0.075 | 3.763 ± 0.074 | 4.020 ± 0.072 | 5.583 ± 0.045 |

[Download the master CSV](../results/previous/vxlan-head-to-head-20261127T204024.237020Z/analysis-primary/master-table.csv).
[Full generated report and block-level contrasts](../results/previous/vxlan-head-to-head-20261127T204024.237020Z/analysis-primary/report.md).

![Primary latency and throughput comparison](../results/previous/vxlan-head-to-head-20261127T204024.237020Z/analysis-primary/head-to-head.svg)

## Did each optimization package help?

Percentages below are ratios of the overall means above. The raw per-block
changes remain in [contrasts.csv](../results/previous/vxlan-head-to-head-20261127T204024.237020Z/analysis-primary/contrasts.csv).
“Repeatable” describes direction across three rebuilds and effect size relative
to observed variation. No hypothesis tests or confidence intervals were added.

| Package versus its own baseline | Mean latency | P99 | Single-stream | Four-stream | Assessment |
|---|---:|---:|---:|---:|---|
| Cilium/macvtap | −42.0% | −34.0% | +7.3% | −1.8% | Clear latency benefit; modest variable single-stream gain; no demonstrated four-stream benefit |
| Cilium/bridge | −43.6% | −36.8% | −8.9% | −9.7% | Clear latency benefit with repeatable throughput regressions |
| Host VXLAN | −73.2% | −64.8% | +5.0% | +38.9% | Large latency and four-stream gains; modest single-stream gain |

For Cilium/macvtap, mean latency fell from 704.8 to 409.1 µs, with reductions
of 40.1–43.6% across the three blocks. Single-stream throughput improved in all
three blocks, but the increase ranged from only 1.2% to 11.8%. Four-stream
throughput changed by −3.8%, approximately zero, and −1.6%; it would be misleading
to call this a multistream optimization success. This package primarily improved
latency for the original Cilium attachment.

Cilium over the Linux bridge also benefited substantially in latency, falling
from 801.9 to 452.2 µs. Both throughput workloads regressed in every block:
single-stream changes ranged from −11.7% to −4.9%, and four-stream changes from
−11.2% to −8.6%. Applying the same package to different architectures does not
guarantee the same throughput outcome. These results identify an interaction
between the attachment/datapath and the package, but this experiment does not
isolate queues, pinning, BPF prerequisites or idle policy individually.

The host backplane benefited most from the package. Mean latency fell from
982.2 to 263.3 µs and P99 from 1657.3 to 582.8 µs. The mean-latency reduction was
71.5–74.2% in every block, and four-stream throughput improved 36.0–41.9%, reaching
5.583 Gb/s. Single-stream improvement was smaller, 3.0–7.4% across blocks. This
demonstrates both lower transaction latency and greater throughput for the same
combined host configuration, measured in separate workload invocations.

## Attachment, placement and the cloud-provider question

| Change within the named profile | Mean latency | P99 | Single-stream | Four-stream |
|---|---:|---:|---:|---:|
| Baseline: Cilium bridge versus macvtap | +13.8% | +8.8% | −4.9% | −6.8% |
| Optimized: Cilium bridge versus macvtap | +10.5% | +4.2% | −19.2% | −14.3% |
| Baseline: host VXLAN versus Cilium bridge | +22.5% | +13.9% | +16.8% | +5.1% |
| Optimized: host VXLAN versus Cilium bridge | −41.8% | −36.6% | +34.6% | +61.7% |
| Baseline: host VXLAN versus Cilium/macvtap | +39.4% | +23.9% | +11.1% | −2.0% |
| Optimized: host VXLAN versus Cilium/macvtap | −35.6% | −34.0% | +8.7% | +38.6% |

The attachment control shows that changing Cilium from macvtap to a Linux bridge
added latency and reduced throughput in this deployment. All three block-level
comparisons had those directions under each profile. Consequently, the original
macvtap/bridge difference was a real confounder worth controlling. Even with
matching bridge attachments, baseline host VXLAN still had 22.5% higher mean
latency than baseline Cilium/bridge. Attachment alone therefore does not explain
the stock host backplane's latency disadvantage.

Under the optimized profile, host VXLAN won against both Cilium attachments.
Against optimized macvtap—the faster of the two Cilium configurations—it reduced
mean latency from 409.1 to 263.3 µs and increased four-stream throughput from
4.028 to 5.583 Gb/s. Per-block improvements were 33.1–37.3% lower mean latency,
29.8–37.9% lower P99, 5.9–12.8% higher single-stream throughput and 37.2–40.1%
higher four-stream throughput. These benefits are directionally consistent over
all three rebuilds. Against optimized Cilium/bridge, the host also achieved
41.8% lower mean latency, 34.6% higher single-stream throughput and 61.7% higher
four-stream throughput. A favorable macvtap attachment did not create the host win.

For a provider supplying VXLAN connectivity beneath Kubernetes VMs, this is
evidence that native Cilium guests over a tuned hypervisor VXLAN fabric can
outperform guest Cilium VXLAN on both latency and throughput. The baseline
results qualify the claim: moving encapsulation to the host with stock settings
produced a single-stream benefit but a substantial latency penalty. Deployment
and tuning together determine the useful outcome. This is an implementation
and architecture result; all modes retain the Linux kernel VXLAN implementation.

## CPU observations, attribution and limitations

The diagnostics recorded active-window CPU measurements on both endpoint VMs
and both physical hosts for every invocation. The values below sum the two
machines within each role, then average rebuild means. Host totals already
include VM execution; **do not add guest and host values together**.

| Configuration | RR host busy-core equivalents | RR guest busy-core equivalents | Four-stream host busy-core equivalents | Four-stream guest busy-core equivalents |
|---|---:|---:|---:|---:|
| Cilium/macvtap baseline | 2.690 | 0.955 | 6.128 | 2.774 |
| Cilium/macvtap optimized | 2.772 | 1.132 | 6.859 | 2.948 |
| Cilium/bridge baseline | 2.673 | 0.980 | 6.127 | 2.802 |
| Cilium/bridge optimized | 2.715 | 1.113 | 6.884 | 2.916 |
| Host VXLAN baseline | 2.424 | 0.899 | 5.668 | 1.852 |
| Host VXLAN optimized | 3.222 | 0.887 | 6.586 | 2.037 |

Optimized host VXLAN had more physical-host CPU activity during RR than
optimized Cilium/macvtap, while its guest CPU activity was lower. It also
completed more transactions per second. During four-stream throughput its host
CPU activity was slightly lower while its achieved rate was substantially higher.
These observations are compatible with moving work out of the guest and using
host resources effectively. They include application, virtualization, monitoring
and background activity, so they are not exclusive VXLAN CPU costs. The provider
tunnel also transports VM node/control-plane traffic; the Cilium guest tunnel
carries the Pod overlay. That traffic-scope difference belongs to the complete
provider architecture tested here.

Guest encapsulation shares each VM's two vCPUs with its application and other
guest work. Host encapsulation runs outside that VM allocation. Physical hosts
and VM allocations were fixed, but the networking stages did not have identical
CPU quotas. Access to host resources is part of the placement outcome measured.

The package changes forwarding/services, queueing, affinity and idle eligibility
together. Reduced wake-up delay, different scheduling/cache behavior and shorter
guest forwarding paths are plausible contributors, but this matrix does not
assign a latency budget to each mechanism. **Kernel scheduler statistics were
disabled**, limiting scheduler-wait attribution. Some driver/interface ethtool
queries were unsupported. These are diagnostic limitations; all CLI performance
metrics, path checks and host/guest active-window CPU records were available.
Warnings and original command outputs are retained in
[observations.json](../results/previous/vxlan-head-to-head-20261127T204024.237020Z/analysis-primary/observations.json).

The 10 µs QoS request restricts physical-host idle eligibility; it does not set
packet latency, CPU frequency or busy polling. Power consumption was not
measured. Latency and throughput were separate workloads, so this does not
establish latency under simultaneous throughput saturation. Guest/physical
kernel patch versions and transport MTUs differ by placement, while remaining
fixed within the defined architectures. Three cluster rebuilds improve the
evidence over one-boot repetitions, but do not establish performance across
hardware, kernels, tenants, contention levels, VM migration or failures.

## Provenance and restoration

- [Collection manifest and exact attempts](../results/previous/vxlan-head-to-head-20261127T204024.237020Z/collection.json)
- [Coverage/source audit](../results/previous/vxlan-head-to-head-20261127T204024.237020Z/analysis-primary/collection-audit.json)
- [Individual measured observations](../results/previous/vxlan-head-to-head-20261127T204024.237020Z/analysis-primary/observations.csv)
- [Rebuild means and within-boot SD](../results/previous/vxlan-head-to-head-20261127T204024.237020Z/analysis-primary/block-means.csv)
- [Aggregate means and between-rebuild SD](../results/previous/vxlan-head-to-head-20261127T204024.237020Z/analysis-primary/summary.csv)
- [Fresh live restoration proof](../results/previous/vxlan-head-to-head-20261127T204024.237020Z/supervision/final-live-verification.json)

Final restoration passed, followed by a separate live audit at November 28,
01:43 CST. The cluster is back in `host-vxlan-1450` baseline, with physical MTU
1500, guest/bridge MTU 1450, one queue, original broad vhost masks and default
physical-host idle QoS on both hosts. Hardware fingerprints match the reference,
no path/forwarding override marker remains, and the collection lock is free.
Measurement source stayed unchanged. No new tests or measurement code were
written during the primary collection, and nothing was pushed.
