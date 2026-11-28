# Work handoff

## COMPLETED: primary VXLAN head-to-head — November 28

The user authorized the full primary comparison, supervision, master table,
charts, impact analysis and baseline restoration. This task is COMPLETE. No
collection remains active. Do not restart benchmarks or repeat the smoke.
No measurement source changed and no code/tests were added during this run.
All changes are local documentation commits; do not push.

- Primary root: `results/vxlan-head-to-head-20261127T204024.237020Z/`.
  Passed 18/18 cases and 270/270 ordinary 30-second workload invocations,
  with 3 rebuild blocks × all 6 cells × 5 repetitions × 3 workloads.
  All cases passed on attempt1; no failed attempts or source revisions.
  Source ec87ccf and deployment configuration stayed fixed (hashes verified).
- Ran November27 14:40 to November28 01:38 CST, approximately10h58m. The local
  supervisor polled manifests every600s with compact checkpoints, without
  changing measurement sampling. Script is archived in supervision/supervisor.py.
- Report: `docs/vxlan-head-to-head-impact-report.md` contains the master table,
  chart, every package/attachment/placement comparison, CPU observations,
  evidence strength, diagnostic limits and cloud-provider interpretation.
- Primary tables/charts/raw-derived data: `RESULTS_ROOT/analysis-primary/`:
  report.md, head-to-head.svg/png, master-table.csv, observations.csv/JSON,
  block-means.csv/JSON, summary.csv/JSON, contrasts.csv/JSON, collection-audit.json.
  There are15 invocations per workload/configuration but only3 independent
  rebuilds. SD is between rebuild means. P99 averages invocation P99s.
- Six configurations (mean RRµs / P99µs / singleGb/s / fourGb/s):
  Cilium/macvtap baseline: 704.764 / 1337.467 / 3.228 / 4.102.
  Cilium/macvtap optimized: 409.103 / 882.400 / 3.463 / 4.028.
  Cilium/bridge baseline: 801.932 / 1455.667 / 3.070 / 3.823.
  Cilium/bridge optimized: 452.211 / 919.867 / 2.796 / 3.453.
  Host VXLAN baseline: 982.245 / 1657.333 / 3.585 / 4.020.
  Host VXLAN optimized: 263.282 / 582.800 / 3.763 / 5.583.
- Main result: optimized host vs optimized Cilium/macvtap mean latency−35.6%,
  P99−34.0%, single+8.7%, four+38.6%, favorable in all3 blocks for all4 metrics.
  Host package vs its own baseline mean−73.2%, P99−64.8%, single+5.0%,four+38.9%.
  Stock host vs stock macvtap mean+39.4%,single+11.1%,four−2.0%: placement alone
  was not an overall win. Optimized Cilium/bridge improved latency but reduced
  single/four throughput8.9%/9.7%; macvtap package had no clear four-stream gain.
- 18 separate capture-validation benchmarks /36 physicalPCAPs are excluded.
  Smoke and older component-study data were NOT pooled into this study.
  All270 invocations have performance and active-window host+guest CPU records.
  Diagnostic warnings were unsupported ethtool queries and disabled kernel
  scheduler statistics; precise scheduler-wait attribution remains unavailable.
- The optimized package combines supported guest BPF forwarding/service/
  masquerading prerequisites,2queues,vhost pinning,10µs physical-host idle QoS.
  It excludes our raw physical-host TC shortcut. Individual contributions are
  not isolated here. RR and throughput are separate workloads, not concurrent
  latency-under-throughput tests. Native guests still use Cilium; host tunnel
  carries VM node/control-plane traffic too. Kernels and transport MTUs differ
  by placement as documented, while Pod MTU1450/physical1500 remain matched.
- Final collector restoration PASSED. A separate fresh live audit at01:43 CST
  verified host-vxlan-1450 baseline, physical1500/guest+bridge1450, one queue,
  broad vhost masks, matching hardware reference, idle QoS2000000000µs on BOTH
  physical hosts, no path/forwarding markers. Shared collection lock is free.
  Proof: supervision/final-live-verification.json plus saved live env/attachments.
- Source selection is indexed at the TOP of docs/results-guide.md. Older report.md
  and docs/experiment-impact-report.md link to the new primary report while
  preserving their historical cohorts. README links the new report too.

Existing analyzer produced the primary exports; read-only analysis generated the
wide master CSV and documentation. No new experimental code was written. Older
completed sections below are historical and do not authorize reruns.

## Completed: six-cell VXLAN head-to-head implementation — November 25

The user explicitly authorized implementing the planned comparison and reducing
trials/duration for development, superseding the earlier no-code/no-tests rule
for this task. Implementation and development validation are COMPLETE. No
collection remains active. Do not restart the smoke or automatically launch the
primary collection; the user has not requested its 12–14 hour execution yet.
Starting snapshot was 8f2e33b. All changes are local commits; nothing was pushed.

- New coordinator: `experiments/head_to_head.py`; three architectures × baseline/
  optimized profiles. Cilium macvtap, Cilium TAP/Linux bridge, native guest Cilium
  over hypervisor VXLAN. Original default eight modes remain unchanged.
- Baseline retains ordinary Cilium BPF/offloads and kube-proxy, one queue, broad
  vhost masks, default idle. Optimized adds supported guest BPF forwarding,
  kube-proxy replacement/BPF masquerading, two queues, vhost pinning and temporary
  physical-host 10 µs idle QoS. The physical-host custom TC shortcut is excluded.
- Full procedure and standalone mode links: `docs/experiments/vxlan-head-to-head.md`.
  Primary command: `python3 experiments/head_to_head.py --background` (3 rebuild
  blocks × 6 cells × 5 repetitions × 3 workloads = 270 invocations, 30 seconds).
  CLI dry-run was checked; **no primary collection has started**.
- Development collection `results/vxlan-head-to-head-20261126T001447.410947Z/`
  PASSED all 6 cells / 18 ordinary workload invocations (one repetition, 3 seconds).
  Every case has separate excluded captures proving expected Pod TCP/VXLAN path,
  outer-MTU DF ping, live routing/profile checks and guest/hypervisor diagnostics.
- Initial baseline-host capture failed because node/control-plane TCP filled the
  2,000-packet cap before the benchmark. The parser was not weakened: capture
  filters now select inner TCP between the live worker Pod CIDRs, and decoding
  still requires the exact benchmark Pod IP pair. Failed attempt/PCAPs remain.
- Development resumed deliberately across immutable source revisions 0/0831da4
  (first two passed optimized cases) and 1/cfb8282 (remaining four cells, including
  baseline host attempt 2). `--accept-smoke-source-change` is explicitly rejected
  for primary data. These mixed short development results are NOT efficacy data.
- Final smoke report/charts/CSV/JSON: `.../analysis-smoke-final/report.md`.
  Earlier `analysis-first-case/` and `analysis-four-cases/` are retained interim
  outputs. Existing paper reports/results were not changed or pooled with smoke.
- Final LIVE restoration PASSED at `restoration-20261126T015939.237089Z/`:
  host-vxlan-1450 baseline, physical MTU1500 / bridge+guest+Pod1450, one queue,
  original broad vhost masks, both physical-host idle requests restored to
  2000000000 µs. Local active-experiment.json agrees. All six saved hardware
  fingerprints were checked against the fixed reference.
- Local validation: 139 unit tests run, one optional dependency skip; all others
  pass. Changed Ansible playbooks passed syntax checks, cluster.sh accepted the
  Cilium VXLAN BPF profile, and new bridge profiles succeeded on live libvirt.
  Master report rendering was checked against both synthetic and live data.
- Code checkpoints: 0831da4 feature; 4eab810 profile/deployment guards; 46cf74e
  capture fix/development source history; cfb8282 cleanup-status fix; b14ac98
  startup-status fix (unit validated; packet-path code unchanged). Latest
  coordinator publishes starting/preflight immediately and stays running until
  baseline restoration completes. Source snapshots cover deployment/templates/
  Terraform/helpers without copying credentials or generated inventories.

The original paper evidence below remains historical and valid. The new smoke
numbers cannot establish optimization benefits; use a fresh primary collection
under one fixed source revision for those conclusions.

## Completed supervised collection and impact collation — November 25

The user explicitly requested NO MORE CODE OR TESTS except bug fixes, no new
suite to fill missing data, and a collated numeric impact report. Those constraints
apply to future continuation too. This work is COMPLETE; do not restart collections.

- Latency study results/host-latency-20261125T183320.140179Z/ passed49/49.
- Throughput results/host-followup-workflow-20261125T194314.961685Z/throughput/
  passed34/34; parent workflow passed3/3. Final setup restored host-vxlan-1450.
  Local active-experiment.json is baseline, inner/guest1450 physical1500;
  no path-control or forwarding-control marker remains. This is collector/local
  state verification, not a new live SSH audit.
- D results (five30s each, DEFAULT idle, one queue): hostBPF single3.808±.129,
  multi4.090±.195Gb/s; guestBPF single3.832±.200,multi4.698±.231;
  Cilium single3.242±.123,multi4.177±.100. No idle-tuned throughput was measured.
- Existing tools produced workflow/paper-analysis-complete/ and analysis-all/.
  The earlier paper-analysis/ directory is empty from an interrupted attempt;
  preserve it; completed report is paper-analysis-complete/report.md.
- Full collation: results/impact-collation-20261125T230019.309151Z/.
  43 primary conditions/364 ordinary workload invocations, plus5 separate
  short correctness cases. all-tests-overview.svg/png, all-throughput.svg/png,
  all-latency.svg/png; all-metrics.md/CSV, cases.json, raw-observations.csv,
  collation.json and excluded-instrumentation.json. Generated data/figures only;
  no new script or tests were written for collation. Instrumented/failed runs
  and superseded exploratory data are excluded from efficacy claims.
- New separate report docs/experiment-impact-report.md describes every test
  family/control/reversal, effect sizes, evidence strength and missing cells.
  docs/results-guide.md is the exact-attempt index; report.md separates A
  mode-only, B1 custom TC correctness, B2 supported guest forwarding, C idles,
  D default-idle throughput, E queues/affinity. Report does NOT claim combined
  best latency/throughput/queue tuning was measured.

Main findings: host guest-BPF routing lowers matched-prerequisite RR1008→811µs
(~20%); idle tuning lowers means46–51% across allfour profiles (20/20positive
paired reductions), converging optimized overlays near400µs. Host throughput
+5.7%/+6.7% versus old baseline is modest/confounded by temporal variation;
Cilium reference also gained3–4% without optimization. Guest BPF configuration
single-stream +46.9%, multi+2.2% (no clear gain). Queues improve host multi+39.6%
but single−7.3%; pinning adds13.5% with reversal. Cilium queue gain1% not clear;
guest queues12.5% more variable. Custom TC smoke1.2%mean gain/P99worse is not
convincing. Larger MTU gives no consistent win. Paired tunnel penalties224/257µs
are complete-path latency, not isolated header-writing time.

The command-scoped CPU wrapper was previously unit-validated (118tests passed
before the latest no-tests instruction). Its optional live smoke was NOT run;
do not start it to satisfy obsolete notes. Default lease-capable helper worked
through the completed throughput collection. No pushes. Latest changes are
reports/README only and are saved in the final local documentation commit. Nothing
else is required for this task.


## Active host VXLAN latency optimization follow-up (November 25)

User explicitly reopened investigation: fix host-placement latency; full benchmarks
authorized as needed. Earlier completed-study stop instructions below apply only
to those earlier studies. Do not interrupt the new studies or launch competing
setups. Local snapshots 74e665d / 746179f / 3d14966; no push.

Initial same-boot host default/10µs screening PASSED at
`results/host-latency-20261125T181639.324738Z/` (3 pairs,20sRR). Final mean:
default960.677±13.309µs versus10µs502.360±7.688µs; average P991600→978.667.
All three paired reductions positive434.86–473.41µs. Final baseline rebuild
passed. analysis/report.md has final plots/tables. Draft interpretation is in
docs/host-vxlan-latency-followup.md. No claim of advantage over equally tuned Cilium.

Full study ACTIVE: `results/host-latency-20261125T183320.140179Z/`, PID1535012.
It runs `host_latency_study.py` with host-vxlan-routing-legacy-1450,
host-vxlan-routing-bpf-1450, vm-vxlan-bpf-1450, vxlan: five30sRR pairs per mode
at default/10µs hypervisor policy, plus separate traces (49steps incl.setups).
The temporary shell-background queue helper did not survive its launching shell;
it never started a second study. Started the durable fork/setsid coordinator
directly AFTER predecessor passed. Do not use that obsolete /tmp queue helper.

Both host blocks and separate traces PASSED: legacy/default1007.952±23.758µs,
legacy/10µs514.108±10.416; guest-BPF/default810.660±57.375,
guest-BPF/10µs400.762±15.732, n5x30s each. Mean reductions19.6%/22.0%;
combined versuslegacy/default60.2%. BPF trace: both guest ip_forward count0;
physical vxlan_xmit12411/12408 and br_forward24724/24727. Host bridge/VXLAN
remain; this is supported guest forwarding improvement, not our TC shortcut.
VM-custom-BPF and Cilium reference blocks are still underway. Report draft
docs/host-vxlan-latency-followup.md retains separate boot/comparison limitations.

FULL THROUGHPUT VALIDATION IS QUEUED and required before finishing this task:
`results/host-followup-workflow-20261125T194314.961685Z/`, durable PID1579300.
Its queue.py uses fork/setsid, waits for the active latency collection to PASS,
then starts host_latency_study.py for host-vxlan-routing-bpf-1450,
vm-vxlan-bpf-1450,vxlan: five30s single and multi runs at DEFAULT idle policy
only (30ordinary phases, plussetups/finalrestoration). Future directory is
the workflow's `throughput/`. The controller polls293s, preserves current NIC
settings and1queue drivers, and rejects predecessor failures. It holds no lock
while waiting; the actual study holds the normal collection lock. Do not use
collect.py's default host-preparation step, which could restore/change NIC state.
The new --policies default option is covered by113passing tests (d419a84).
The latency coordinator uses its archived original source; this small new flag
does not alter its loaded implementation or any run.py/diagnostics code.

New optional host-routing modes retain physical VXLAN/bridge and change Cilium
forwarding inside the guests. Their Helm prerequisites match and only legacy
host routing differs. They are NOT the host TC bridge shortcut. Both endpoint
agent runtime JSON and physical tunnel receipt counters must validate.
Mode aliases are excluded from original default8. --reuse-base now rejects
changed guest profiles, avoiding silent relabeling as original baseline.
All112 unit tests and cluster syntax validation passed. Snapshot46395fa adds
optional strict environment guards for NIC coalescing/offloads, CPU idle/frequency
governors and KVM halt polling in new studies. Legacy latency-study guards keep
their previous schema by default. Source copies/hashes saved in new result root.

Next: monitor durable manifests at a sensible interval; fix execution failures,
finish repeated latency comparisons/traces AND queued full single/multi
validation; analyze with `analyze_host_latency.py`. Compare equal idle policies and retain a matched
guest-BPF custom-tunnel reference. Do not claim cross-reset comparisons isolate
placement alone. Physical NIC audit saved under the screening directory:
mlx4_en, adaptive RX on, rx-usecs16/high128, TX16; hardware UDP tunnel segmentation
and tunnel-port offloads off [fixed]. Do not toggle these during active pairs.

Primary code/guide: experiments/host_latency_study.py,
experiments/analyze_host_latency.py, docs/experiments/host-latency-optimization.md.
Helpers constrain CPU idle eligibility only per invocation, have600sfallback,
verify restoration and reject premature expiry. Final setup restores baseline
host-vxlan-1450; on failure only CPU policy is restored and current mode remains
for resume. Preserve successful phases and failed attempts. Finish analysis,
baseline restoration audit and a final local commit; no push.

## Completed optional forwarding experiment integration (November 25)

User requested separate integrated host/guest bypass experiments. COMPLETE.
Four optional modes: host-vxlan-bpf-pass-1450 / host-vxlan-bpf-1450 use our
exact-Pod-IP TCP L2 TC pass/redirect on managed TAP/VXLAN ports; guest
vm-vxlan-bpf-legacy-1450 / vm-vxlan-bpf-1450 use supported Cilium host routing
with shared kube-proxy replacement/BPF masquerade prerequisites. Only their
hostLegacyRouting differs. Never attach the raw isolated L3 lab program before
Cilium policy. Original eight defaults remain. Setup/run/collect support all
four labels; collector --test-type rr supports latency-only collection. Individual
guides and the full one-command comparison are in docs/experiments/bpf-forwarding.md.
forwarding_trace.py provides separate instrumented RR validation on worker-1/2.

ALL LIVE WORK FINISHED. Do not restart or extend the validation collection.
- Host direct pass/redirect smokes passed with all four attachment counters and
  verified cleanup: results/bpf-integration-smoke-20261125T171045.529636Z/.
- Actual collector passed guest Legacy, guest BPF, then original host baseline:
  results/bpf-forwarding-validation-20261125T172708.253081Z/.
  Guest legacy selected successful attempt2; BPF successful attempt1. Both
  endpoint agents' structured JSON proves Native/Legacy vs Native/BPF. Custom
  routes validated and both tunnel receivers advanced (~4891/4892 vs7330/7340).
- Combined host BPF / diagnostics / trace wrapper passed:
  results/integrated-host-bpf-trace-20261125T175202.363427Z/.
  Both hypervisors executed VXLAN transmit (~10,274/10,272 calls) and receive;
  selected Pod-TCP br_forward count0 at both hosts. Separate15s active tracing
  inside30sRR; do not pool it with untraced performance or add inclusive timings.
  The added expected-endpoint execution guard was checked on these actual rows.
- All108 unit tests passed; Ansible syntax validation and git diff checks passed.
  Tests loaded existing Nix Jinja2/MarkupSafe via test sys.path; no new packages.
- Final-audit.json in the integrated trace directory passed: host-vxlan-1450,
  baseline Cilium Native/Legacy + iptables masquerading, kube-proxy Ready4,
  nodes Ready4, guest queues1, masks0..15, physical1500/inner1450, configSHA
  unchanged, no prototype filters/qdiscs, benchmark namespaces, active tracing/
  netperf processes or CPU QoS requests. Original active mode label restored.

All measurements are SHORT FUNCTIONAL SMOKES or explicitly instrumented. They
are not new scientific effect estimates; original paper datasets/report numbers
remain unchanged. No full comparative performance collection was launched.

Retained failures: first guest workflow guest-bpf-integration-smoke-20261125T171252.093838Z
failed before traffic on old text-status matching, then restored baseline.
Fixed to pinned Cilium1.20.4 JSON routing fields and save-before-assert. Actual
collector first legacy attempt completed TCP but failed an overly strict TX
packet-stat check. Worker2 TXpackets stayed0 despite both receivers advancing;
cause NOT isolated. Raw counters retained. Guard now requires RX at BOTH ends,
not TXstat>0; resumed --use-current-setup without reset. Device activity is not
exact per-flow capture; optional traces provide executed-stage observations.
An earlier queued host diagnostic script aborted before action because it
checked that first failed manifest. All processes/coordinators are now finished.

Local checkpoints: snapshot0c9ea0e, feature103cb5c, JSONfixcd448bd,
RR/trace3a5a923, receive-evidence00d669e; final validation snapshot follows in Git.
Nothing pushed. No new CPU, queue or affinity tuning bundled into these modes.
Host classic TC filters require explicit scoped-agent cleanup; after an
interruption use python3 experiments/host_bypass.py --restore. Recovery refuses
live owners or changed program IDs; never flush unrelated filters/Cilium links.

## Completed optional BPF prototype (November 25)

User requested the CPU idle/optimization breakdown in its own file and a
noncritical prototype. Both are complete: `docs/vxlan-latency-and-optimization.md`
and `experiments/vxlan_bpf_lab.py --host cs740-node1-jump`.
The prototype is restricted to four disposable namespaces, never real Cilium
devices. It models an L3 forwarding shortcut retaining Linux VXLAN, not a host
bridge replacement or completed Cilium integration. Private per-attachment maps
select static prefixes/ifindices/MACs and count redirects/fallbacks/drops.
It does not preserve Cilium policy/identity; do not deploy it to the cluster.

Final live correctness run passed:
`results/vxlan-bpf-lab-20261125T164717.298390Z/report.json`.
Baseline ping passed, disabling forwarding blocked delivery, four BPF programs
restored bidirectional full-size DF traffic with forwarding disabled, TTL checks
passed, 1,000 TCP exchanges passed, and ordinary forwarding recovered on detach.
Post-run audit in the same directory verifies no owned namespaces/programs/maps,
unchanged base configuration, active host-vxlan-1450. No package or idle-policy
changes. All 98 repository tests pass. No comparable performance gain is claimed.
Initial local snapshot b101632; final implementation snapshot follows in Git.
Nothing pushed. No new cluster experiment is running or required for this task.

## Completed latency-isolation follow-up (November 25)

The requested isolation study is complete. Do not restart or append controls.
All 44 steps passed without failed attempts, producing 42 TCP_RR phase reports
and 20 successful machine traces. All 95 unit tests passed after restoration.
Full results and graphs: `results/latency-isolation-20261125T144819Z/analysis/report.md`.
The first section of `report.md` explains the findings and limitations.

Five same-boot, same-attachment tunnel/bypass pairs measured marginal transaction
latency of 224.454 ±46.783 µs for custom VM VXLAN and 256.764 ±117.637 µs for
custom host VXLAN. All ten pair differences were positive. These are complete
path costs, not exclusive header CPU costs. Shared Linux header helpers averaged
roughly 3–4 µs under instrumentation. Custom VM traffic traversed Linux
`ip_forward`; the available probe had zero hits for the Cilium reference.
Custom `cs740vx` DOES have generic `cil_from_netdev` TCX ingress; Cilium's tunnel
has dedicated `cil_from_overlay` ingress and `cil_to_overlay` egress. Never claim
that the custom configuration has no BPF or that Cilium bypasses the kernel.
Host worker `handle_tx` means rose from ~53 to ~109 µs with the tunnel.
Inclusive, probe-perturbed timings overlap and must not be added into an RTT budget.

A separate three-round host idle-policy block used temporary descriptor-scoped
10 µs CPU latency QoS requests on both hypervisors. Default paired tunnel penalty
574.497 ±214.569 µs fell to 298.313 ±22.989 µs, a mean interaction of
276.183 ±205.015 µs. All three interactions were positive, but the small sample
and broad default variation prevent a universal allocation to idle exits. Do not
pool this fresh block with the original five-pair baseline. Deep-idle usage was
zero under the constraint. No power measurements or permanent tuning were made.

Final audit: `results/latency-isolation-20261125T144819Z/final-state-audit.json`.
Host-vxlan-1450 is restored; all nodes Ready, guest queues one, original CPU masks,
physical MTU 1500 and inner MTU 1450. No path override, benchmark namespace,
tracer/benchmark process or CPU latency request remains. Base config and keys
are preserved. bpftrace and dependencies were installed on hypervisors.

Initial local snapshot: 732a76d. Implementation commits: 2a87e38, 424f2ac,
9aceae5, 715c568. Final documentation snapshot follows these in local Git.
Nothing pushed. Live work is finished; reproduction guide is
`docs/experiments/latency-isolation.md`. Retain raw data and prior studies.

## Completed overnight study (November 25)

The authorized work is complete. `results/extended-study-20261125T042706Z/collection.json`
reports **passed, 48/48 steps**. There are 25 successful measurement steps and
210 phase reports, including four separate profiles with all 16 target profiles
successful. All eight existing modes plus bridge1450 were rerun with guest and
hypervisor monitoring. Four failed attempts remain preserved/excluded; repairs
included optional JSON parsing, capture-direction interpretation, vhost task-group
discovery, and stable custom-tunnel MAC initialization across reboot.

Read `report.md` for the written findings and the study's `analysis/report.md`
for detailed tables, profiles, CSV/JSON, and 62 PNG plus 62 SVG figures.
The final state audit is `final-state-audit.json`. It verifies host-vxlan-1450,
physical MTU1500, guest/bridge/tunnel MTU1450, one queue on every guest, broad
original vhost masks, four Ready nodes, no benchmark namespaces or perf/tcpdump/
netperf processes. Both physical NICs negotiated10Gb/s. No push was performed.
The base deployment config and SSH credentials were preserved.

Key outcomes: host two queues4.013→5.601Gb/s (+39.6%), reversal3.854; separate
vhost affinity A/B/A5.664→6.427→5.665Gb/s (+13.5%). Combined versus fresh host
one-queue baseline3.835 is +67.6%, with lower physical-host CPU cost/GB. The
queue intervention helped Cilium only~1%, at higher CPU cost, and per-VM VXLAN
~12.5%, also at higher CPU cost and retransmissions. Baseline matched-mode
ranking depends on workload: Cilium lowest RR, per-VM highest multi, host highest
single. Bridge no-tunnel multi8.858Gb/s rules out the bridge alone as the full
explanation for host overlay throughput. No contention, multi-VM scaling, Cilium
tuning profiles, or Hubble toggles were run. Do not mix tuned controls into the
main equal-settings mode ranking. No required work remains.

Initial user-requested Git snapshot is `f589e34`; subsequent local commits
contain implementation and repairs. The final documentation/analysis checkpoint
can be found with `git log`. Results/generated configuration remain ignored.

## Overnight execution notes (historical)


11:31 UTC update: VM queue2 control passed (multi5.245 ±0.504 vs one4.662
±0.136 Gb/s), but its restored-one-queue run failed: reboot-created cs740vx
devices had persistent/random MACs instead of static02:74 peers. Ubuntu's
default99-default.link applies MACAddressPolicy=persistent. Fixed startup to
wait for udev settling before applying the intended MAC; added fail-closed
MAC/MTU/state preflight using existing snapshots. Snapshot2ecb9ee,88 tests.
Repaired all4 existing guest scripts with backups, restarted services, rebooted
onlyworker1/2, verified static MACs afterward and full-size1450 tunnel pings.
Audit is under vm-tunnel-startup-repair/. All86 saved endpoint snapshots from
successful prior VM modes had correct static MACs, so retain those results.
Resumed PID1293370 from vm-vxlan-1450-restored-queue-control-attempt-2. Remaining:
that3-sample reversal, VM profile, direct1450 profile setup+run, finalhost setup.
Four failed attempts total so far; all are preserved/excluded from aggregates.

Cilium queue control completed too: one queue4.148 ±0.128 Gb/s (n3), two
queues4.190 ±0.276 (n5), restored3.996 ±0.107 (n3). CPU-cost proxy
12.566→14.201→12.572 CPU-s/GB: more CPU without material throughput gain.
Two queues were verified live; receiver significant RX queues1.6±0.548 means
some invocations concentrated traffic in one queue despite two configured.
Cilium profile passed on all4 targets. Remaining plan is currently setting up
vm-vxlan-1450 for its queue controls, then direct1450 profile/final host restore.

Host affinity A/B/A has now completed successfully: unpinned two queues
5.664 ±0.035 Gb/s (n3), pinned6.427 ±0.147 (n5), restored masks5.665 ±0.094
(n3). Pinned CPU-cost proxy9.825 ±0.277 CPU-s/GB versus10.647 ±0.223 before
and10.616 ±0.073 after. Sender retrans/1000OutSegs4.264→3.428→4.101.
All broad [0..15] masks and original one-queue drivers restored. Study is now
at vxlan-queue-control-setup (31/48 passed); follow the remaining existing plan.
Pinning gain~13.5% is repeatably reversible in this workload. Compared to the
fresh host one-queue baseline3.835 Gb/s, combined queues+pinning gain~67.6%,
but do not compare this tuned result as an equal-settings implementation ranking.

Latest: initial22 passed and the full48-step plan is running. Final host baseline
passed (single3.603 ±0.157, multi3.835 ±0.109 Gb/s, meanRR1001.836 ±12.392µs).
Final two-queue repeat passed. First pin step failed before any change because
vhost workers are QEMU task-group threads on this kernel, not top-level /proc
processes. Fixed discovery to search QEMU/task plus legacy /proc leaders, tested
87 unit checks, local snapshot997a22a, resumed PID1244315. Pin attempt2 PASSED:
both workers' three vhost tasks have verified masks [1],[2],[1]. The five pinned
samples are running. Original broad masks are saved and will be restored next;
then three unpinned samples, queue restore, Cilium and VM queue controls/profiles,
direct1450 profile, and final host1450 setup. No more --append-host-controls:
the full plan has already been appended; use --resume only on failures.

09:24 UTC update: ALL INITIAL 22 STEPS PASSED. Host VXLAN inner1500 multi
4.002 ±0.188 Gb/s, mean RR1007.790 ±16.334 µs; VM VXLAN inner1500 multi
4.486 ±0.404, mean RR982.320 ±43.512. Bridge1450 control multi8.858 ±0.258,
single5.861 ±0.507, mean RR789.898 ±109.999. Thus the bridge alone does not
explain the overlay's throughput deficit, though attachment affects latency.
Next action is the already implemented append-host-controls command below,
which appends the remaining 26 steps. Scope is frozen at these 48 total steps
unless an execution failure requires a repair. Complete them, generate final
analysis/report and local Git snapshot, verify original host1450 one-queue state.

07:27 UTC update: VM-local attempt 2 passed its full measurements (multi
24.080 ±0.510 Gb/s, mean RR109.706 ±1.830 µs). Cilium VXLAN passed (multi
4.015 ±0.181 Gb/s, mean RR821.668 ±53.065 µs). Thus its multistream result
matches the initial host baseline closely; do not repeat the prior assumption
that host VXLAN alone has poor stream scaling. Initial study is now setting up
vm-vxlan-1450. Based on this result, `final_controls()` now adds matching queue
controls for Cilium and per-VM VXLAN too, after the host affinity/reversal series,
then restores the initial host mode. The same `--append-host-controls` command
now appends 26 steps for a total of 48, not the earlier nine/31. Separate
one-sample profiles on restored one-queue Cilium/per-VM VXLAN and native routing
provide comparisons to the host kernel profile; they add four steps including
native setup and are excluded from ordinary performance averages. Each extra mode
uses 3xmulti one-queue, 5xsingle+multi two-queue, 3xmulti restored, plus setup and
reversible queue changes. This tests whether the queue benefit is generic across
the tunnel paths. No contention/multi-VM scaling or Cilium tuning/Hubble profiles.

Latest update (06:30 UTC): native and direct-1450 baselines passed. Native
multi 8.858 ±0.287 Gb/s; direct-1450 8.312 ±0.583. Native RR sample means
236.63,317.75,635.75,788.77,181.15 µs show substantial run-to-run variation.
The first VM-local attempt stopped on a validation error before its main samples:
ordinary tcpdump sees local macvtap traffic at the physical lower device's taps.
Linux `macvlan_queue_xmit` explicitly forwards locally through those taps.
Hardware physical TX increased only 201516 bytes across the invocation while
the 5-second application run transferred roughly 15 GB (23.948 Gb/s). The corrected
validation uses egress-only capture, checks live same-parent bridge-mode MACs,
and compares hardware TX bytes against application bytes (<1% including background).
It preserves the failed attempt and will resume VM-local in a new attempt.
Local Git checkpoints now include `ab8b3ec` (affinity), `07889a7` (compact figures),
and `817ac04` (macvtap validation correction). Resume PID 1124699 is running
VM-local attempt 2. Its new validation PASSED: zero captured egress TCP packets,
zero capture drops, 204567 physical TX bytes versus 15196312500 estimated
application bytes (0.001346%). libpcap's pre-direction-filter received count
was 381708, demonstrating why it cannot be used as a zero-egress condition.

The user explicitly authorized remote changes, cluster resets, all eight mode
reruns, host/Pod diagnostics, queue and attachment controls, and a final analysis
report. They excluded contention/multi-VM scaling and Cilium/Hubble tuning.
They are asleep and asked for no permission questions, a local Git snapshot,
no push, and reduced orchestration polling. Snapshot commit: `f589e34`.

The durable active study is `results/extended-study-20261125T042706Z/`.
Inspect `collection.json` and `collection.log`; use `experiments/status.py`.
It holds the shared collection lock. Do not run competing tests/resets.
Resume failed work with `./experiments/study.py --resume DIR --background`.
The first host baseline attempt failed only in optional interface-counter
parsing: Ubuntu iproute2 emits a fan-map message on stderr, which had been merged
into JSON. Capture now separates stdout/stderr and parsing errors become explicit
coverage warnings. Attempt 2 is running; preserve all old artifacts.

Update: host baseline attempt 2 and the separate CPU/drop profile have passed;
the study has configured and verified two queues on both worker experiment NICs
and is measuring `host-1450-two-queues`. Initial baseline multistream mean is
4.013 ± 0.130 Gb/s, sender vhost 83.821 ± 1.958% of one CPU, sender Pod retrans
0.848 ± 0.544 per 1000 TCP OutSegs. Physical host CPU cost proxy is about
11.933 CPU-s/application-GB. These are not the old host-namespace counters.
Two receiver-host TAP tx/drop deltas were nonzero (22 and 439) in whole-invocation
windows. Avoid asserting exact flow attribution or packet/segment equivalence.

The profile succeeded on all four targets. Host sender flat self symbols include
memory copies, checksum work, DMA/IOMMU mapping and cache flushes. Most aggregate
CPU samples are idle, so inclusive child percentages are misleading; sort by
self overhead and inspect worker vhost threads. Receiver host skb-free trace
has about 204k NOT_SPECIFIED frees at skb_release_data. Linux consume/free paths
can free fragment lists this way, so these are NOT 204k lost benchmark packets.
Raw profile data is saved, including CPU perf.data and drops.data.

`experiments/analyze_study.py DIR --output NEWDIR` produces the combined report
and five comparison groups with SVG/PNG figures and evidence.json; `--partial`
labels interim output. An interim report exists at the study's `analysis-interim-1/`.
It includes only the completed baseline. Main report still needs final results,
verification, and interpretation after the complete rerun.

The VM-local diagnostic runner now performs a separate 5-second physical NIC
capture validation before its ordinary samples, saves a pcap and validation.json,
checks actual host-network Pod addresses, and requires zero matched TCP packets
and zero capture drops. tcpdump is installed on node2. This validation is not
part of its five-sample averages.

After the 22-step study completes, restore the initial host-vxlan-1450 mode and
repeat a full 5x30s host baseline using the now-stable sampler, then use that
latest baseline for the main mode comparison. This also leaves the cluster in
its initial mode. Early sampler additions were made during the first host
baseline; the queue/reversal and later mode runs use the settled implementation.
One clean way is to append setup-host-vxlan-1450 + host-1450-final-baseline steps
to the completed manifest and resume the same study (preserve all history).
Use the implemented command:
`./experiments/study.py --resume results/extended-study-20261125T042706Z --append-host-controls --background`.
It adds nine steps: host setup, full final baseline, two queues, 3-sample unpinned
multi, vhost pinning, 5-sample pinned multi, affinity restore, 3-sample unpinned
reversal, and final queue restore. This explores the observed heavy migration of
vhost threads, using two distinct physical cores near the NIC where available.
The queue intervention itself completed: single 3.326 ±0.130 Gb/s (baseline
3.587 ±0.071), multi 5.601 ±0.156 (baseline 4.013 ±0.130), about +40% multi.
TCP retrans/1000 OutSegs increased to 4.467 ±0.374, with much larger DSACK and
SACK reordering counters. Two vhost threads each carry substantial load. Do not
claim retransmissions disappeared: no TAP drops were observed in the two-queue
samples, but retransmission/reordering indicators rose. Queue-restore reversal
was running at last check; remaining ordinary modes then run automatically.

The analysis selects the last baseline per mode, so the final host repeat will
replace the initial host baseline only in the main comparison; queue-control
tables retain the initial A/B/A sequence. Do not stop work at detached status.

The study first measures current host-vxlan-1450 (5x30s, Pod-only), profiles it
separately, enables two virtio queues on the two workers, measures throughput,
restores original drivers, and performs a three-sample reversal check. It then
resets/measures native, direct-1450, vm-local, vxlan, vm-vxlan-1450, vm-vxlan,
host-vxlan, plus the new bridge-1450 attachment control. Every ordinary mode is
rerun with host monitoring. The study's main process uses its loaded plan;
measurement/setup commands read current source for each invocation.

Implemented new diagnostics: Pod UID/cgroup identification, namespace-specific
TCP counters and socket state, QEMU/vhost/softirq/benchmark per-thread CPU and
scheduler wait, virtual-interface counters, qdisc/sysctl snapshots. `perf` works
on all four monitored machines and uses software cpu-clock. A separate profile
also records skb:kfree_skb drop reasons/location for up to 15 seconds; capture
is system-wide, so do not assert every event belongs to the benchmark. Host-net
Pods share the host namespace. The new data-socket parser excludes port 12865
control connections; earlier naive cwnd/RTT summaries include them.

A 15-second smoke test completed successfully at
`results/host-vxlan-1450-diagnostics-20261125T042125.395833Z/`: 3.73845 Gb/s and
8855 retransmitted segments in the identified sender Pod namespace. This is a
short diagnostic observation, not a five-sample conclusion. It exposed the
previous host-namespace observability hole. Inspect new repeated data before
claiming a bottleneck. Original three-mode results remain unchanged.

`experiments/queues.py` gracefully restarts workers and changes only the
experiment driver; remote baseline driver backups are under
`/var/lib/cs740-network/queues/`. No forced destroy. Queue restore changes only
the saved driver, preserving current management/attachment settings. Bridge
control uses a reversible direct-bridge systemd service and protects default
management routes. Ordinary setup disables the service before switching modes.
All eight defaults remain unchanged; bridge-1450 is an additional control.

Run local tests after edits. Plotting dependencies are in `/tmp/cs740-plot-deps`;
on this NixOS session use `PYTHONPATH=/tmp/cs740-plot-deps`,
`MPLCONFIGDIR=/tmp/cs740-matplotlib`, and
`LD_LIBRARY_PATH=/nix/store/dqj57l1prad38vjrad4bs9d977i4q5zm-gcc-15.3.0-lib/lib`.
The aggregation utility now includes Pod TCP/thread/interface tables. Produce
separate main-mode, queue, MTU and attachment comparisons and a final research
analysis explaining improvements/regressions and evidence limits. This work
is not complete merely because the study is detached: monitor, fix failures,
finish the measurements, generate graphs/report, and preserve changes locally.

Recorded November 24, 2026. Read `AGENTS.md` and `README.md` before continuing.

## Research reference

The Cilium/custom VXLAN packet paths, TC/eBPF prototype proposal, XDP and DPDK
alternatives, and scope/effort estimates are saved in
[vxlan-datapath-and-bypass.md](vxlan-datapath-and-bypass.md).
No custom TC/eBPF, XDP, or DPDK prototype has been implemented.

## Existing experiment tooling

- `experiments/configure.py`: interactive hostnames/NIC settings, preserving
  existing key paths and VM settings in the local base config.
- `experiments/setup.py MODE --reset`: mode-specific infrastructure and fresh
  cluster setup. Direct/macvtap MTU must not be specified in libvirt XML.
- `experiments/run.py`: pinned Cilium CLI performance measurements. `--pod-only`
  excludes host-network controls for matched Pod workloads.
- `experiments/collect.py --background`: all eight modes, logs, raw reports,
  metrics CSV, consistent endpoint pairs, shared lock, and resumable attempts.
- `experiments/status.py --watch`: latest comparison/collection progress; exits
  with `DONE` or a failure status. Ctrl+C stops only the watcher.

The two new custom profiles, `vm-vxlan-1450` and `host-vxlan-1450`, match Cilium
VXLAN's inner MTU 1450 and physical MTU 1500. They passed local Python/template
checks but have not been measured live. Use the command in
[matched-vxlan.md](experiments/matched-vxlan.md) after the active job finishes.

## Active matched comparison

A previously authorized native-1450 versus Cilium VXLAN comparison is running
in the background using worker-1 to worker-2, five 30-second samples per test,
and four streams. Its directory is:

```text
results/matched-vxlan-native1450-20261125T005229Z/
```

At the last status check, native-1450 had completed successfully and the VXLAN
performance measurement was running after the cluster rebuilt successfully.
All four Kubernetes nodes were Ready. This is a status snapshot, not a claim
that the background job has now completed.

Inspect `comparison.json`, `collection.log`, and `pid` in that directory, or:

```bash
./experiments/status.py --watch
```

The temporary background wrapper is `/tmp/cs740-matched-comparison.py`, and
`/tmp/cs740-active-comparison` contains the output directory. The wrapper holds
`infrastructure/generated/collection.lock`; do not launch a conflicting
collection/reset. Retain successful native data if another phase fails.
`run.py` refuses existing output directories, so a retried failed measurement
must use a new output directory rather than overwrite its partial artifacts.

## Reset and rebuild fixes

The comparison exposed two lifecycle bugs, now fixed:

1. Reset recursively deleted `/run/cilium`, traversing mounted cgroupfs and
   failing on `io.prio.class`. Reset now leaves runtime mounts to reboot.
2. Reset removed `/etc/kubernetes`, while installed packages did not recreate
   it. The shared Kubernetes node role now explicitly creates that directory
   for both controller and workers before kubeadm templates are written.

After the second fix, cluster apply succeeded on the live VMs and the VXLAN
measurement began. The local regression playbook
`infrastructure/tests/reset-reapply.yml` passes. The Python suite has 51 passing
tests; profile-template checks cover both custom tunnel MTUs. Use local checks
appropriate to subsequent changes, and distinguish them from live validation.

## Working tree

There are uncommitted changes from the ongoing session, including the suite
collector/status tools, SSH policy fix, MTU-matched modes, reset/reapply fixes,
and documentation. Preserve them; no commit was requested. Local deployment
config, generated SSH/inventory files, Terraform state, and results are ignored
and must remain untracked. SSH keys are already configured; reuse them.
