# Work handoff

## Mandatory throughput traces in isolation — December 4, 2026

RR + Single + Four Stream diagnostics now run automatically for every non-return
condition, on both native and host VXLAN and under each selected idle policy.
Each uses separate reference-before / trace / reference-after, all excluded from
primary means. --traces remains accepted for shared CLI commands; no bulk opt-in.
Primary RR: 30s benchmark / 15s full trace. Primary bulk: 30s / 5s queue-scheduler
profile, omitting duration probes and retaining a count-only VXLAN entry check.
Smoke: 10s diagnostics / 3s RR / 2s bulk. Return controls stay ordinary-only.

Fixed arming to select sample-01-pod-{rr,single,multi}, with profile/window saved
in tracer spec. Raw/parser path_count has no timing values. Host validation accepts
count-only path proof; native rejects positive tunnel entries. Analysis keeps
workload identity, compares mean RR or Gb/s with same-workload references and
exports E4 table-E-throughput. Bulk never receives an RR total or enters RR means.
Software net_dev_queue→net_dev_start_xmit includes processing and is not direct
VirtIO/hardware residence; no RR-under-bulk-load test was added.

Focused: 900 primary + 486 diagnostic (11h33 benchmark total); factorial:
2,430 + 1,296 (31h03). Extra bulk diagnostics versus RR-only add 2h42 focused
or 7h12 factorial, excluding setup/validation. Sources changed: new cohort only.
No live operations. New tests cover workload arming, mandatory groups, quality
separation, light probe profile, count proof and throughput-labelled exports.
Local validation: 219 tests ran (218 passed, one Jinja2-dependent skip); compile,
cluster, formatting and diff checks pass. Updated Word draft:
results/final/documents/report-trace-suite-20261204/paper-draft.docx.


## Evidence columns in final effect tables — December 4, 2026

Final Table D now places Configuration proof and Diagnostic evidence returned
beside each numerical effect. Generated table-D Markdown/CSV/JSON also carries
these columns, with named evidence exports and the relevant observations.
Added explicit F1–F5 numerical layouts for machine activity, thread placement,
TCP/NIC/softirq counters, configuration availability and idle-policy verification.
No pending evidence numbers were filled or inferred; measurement plan unchanged.


## Optimization evidence incorporated into reports — December 4, 2026

Added manuscript Section 2.4: intervention proof, supporting diagnostic evidence,
measurement scope and inference limits, distinguishing historical observations
from pending final-run coverage. Final table guide now includes F. The isolation
analyzer embeds F and publishes evidence-machines, evidence-threads,
evidence-counters, evidence-configuration and evidence-idle-policy in CSV/JSON.
Rows retain case/trial, native/VXLAN context and source. NIC counters are exported
once per target/entity, not repeated per core; sampled CPU changes are not full
migration counts, disabled scheduler waits are unavailable, and idle residency
stays in the linked holder records. Configuration artifact presence is only an
index of proof sources, not an additional validation claim. No new live data or
performance effects invented. Updated editable Word draft is
results/final/documents/report-evidence-20261204/paper-draft.docx, labelled as
historical measurements with a prospective reporting protocol. Local checks:
213 tests ran (212 passed, one Jinja2-dependent skip); Word archive/content and
diff checks pass. No SSH, deployment, reset or benchmark launched.


## Isolation made prominent in final tables — December 3, 2026

Final table guide now puts a bold isolation boundary above C and a D0 map before
numerical effects: changed setting, held-fixed context and same-boot versus fresh
setup. Explicitly marks kube-proxy replacement and BPF masquerading as not
individually isolated and the complete package as bundled. B also labels package
comparisons. Focused versus factorial coverage and conditional effects remain
explicit; no percentage-gain addition or universal independence claim.
Generated C/D artifacts repeat the isolation note. Every generated D numerical
row carries Isolation status / Changed setting(s) / Held fixed / Setup comparison
in Markdown, CSV and JSON. D2 keeps status/setup labels so native/VXLAN change
comparisons do not imply a stronger isolation claim. No measurement schedule,
benchmark observations or historical report data changed; no live operations.


## Native controls for every optimization — December 3, 2026

Isolation now defaults to native-bridge and host-vxlan-bridge, running the same
focused or factorial intervention plan on each. Matching groups are consecutive,
with path order reversed across contexts; every group still rebuilds independently.
Native modes: bridge-1450 original, bridge-routing-legacy-1450 prerequisite legacy,
bridge-routing-bpf-1450 BPF. Guest/Pod/bridge MTU 1450 and physical 1500 match the
host VXLAN reference. This differs from placement native-bridge-1450 guest MTU1500.
All runtime/analysis metadata carry datapath identity. Schema is network-attribution;
source changes require a new collection. No old primary data is relabelled.

Table C and D now separate native/VXLAN rows. Added per-condition datapath-gaps
and matched optimization-interactions / table-D-interactions exports (ΔVXLAN minus
Δnative in each metric's units). These compare complete-path effects across fresh
setups, not isolated encapsulation cost. Idle pairs never cross paths. Native
captures prove no tunnel and native traces reject positive VXLAN callback counts;
host trace execution checks remain positive. No live operations performed.

Focused defaults: 900 runs / 48 setup groups. Factorial: 2,430 / 90. Explicit
--datapaths selects one path (450 / 1,215 runs). Final focused A+B+C/D total is
2,400 ordinary runs / 20 benchmark hours before resets, captures, traces or retries.
The eight placement architectures remain unchanged. Previous counts below are
historical implementation notes. Tests cover full intervention matching, MTUs,
profile/setup routing, cross-path aggregation/pair rejection and change contrasts.
Local verification: 211 tests ran (210 passed, one Jinja2-dependent skip),
Python compilation, cluster validation, Terraform formatting and diff checks pass.


## Additional bridge controls — December 3, 2026

Added two final architectures: native-bridge and guest-vxlan-bridge, each
baseline/optimized and cross-host/cross-VM same-host. Modes are
native-bridge-1450 / native-bridge-bpf-1450 and
vm-vxlan-bridge-1450 / vm-vxlan-bridge-bpf-1450. Transport/guest/bridge MTU
stays 1500, matching the corresponding macvtap modes; Pod/inner MTU is 1450.
These use the physical-LAN bridge and never install host VXLAN. The optimized
VM tunnel retains supported guest BPF prerequisites; baseline does not enable
them. Native bridge is distinct from the earlier guest-MTU-1450 bridge control.
Updated Table B1/B2 and added native/custom-guest attachment and matched-bridge
custom Linux placement contrasts. Fixed host_audit to cover every supplied
worker, including the colocated client worker-3, rather than only workers 1/2.

Placement is now 8 architectures × 2 profiles × 3 rebuild blocks × 5 repetitions
× 3 workloads × 2 scopes = 1,440 invocations in 48 rebuilt cases. Cross-host only
is 720. The final focused bundle is 1,950 ordinary invocations / 16.25 benchmark
hours, plus resets/captures/traces. No live operations performed.

Table C default remains focused (450). The implemented --design factorial covers
all 2 queue counts × 2 affinities × 2 idle policies, independently in all three
guest profiles, plus return controls: 1,215 invocations in 45 setup groups.
The final table guide now shows all eight combinations explicitly. Designs and
optimization contexts must remain separate. New tests validate the complete
factorial, bridge setup/MTU/profile/topology, attachment contrasts and worker-3
audit coverage. Local validation: 206 tests ran (205 passed, one Jinja2-dependent
skip); cluster validation, Terraform formatting and diff checks pass. Earlier
notes below retain the prior six-architecture counts.


## Final workflow, RX coverage and local-VM controls — December 3, 2026

User requested final-run cleanup while away. Implementation is complete locally;
**no SSH, deployment, live reset, kernel change or CloudLab benchmark was run**.
Reservation endpoints for December 4 remain to be supplied/configured.

- Removed flat experiment aliases, `_entrypoint.py` and `_modules.json`. All
  runtime imports/subprocess/remote-agent paths use grouped implementations.
  Use `python3 experiments/cli.py ...` or `python3 -m experiments.GROUP.MODULE`.
- Archived 38 existing result entries under `results/previous/`, preserving raw
  measurements/source snapshots. `archive-index.json` maps previous locations
  and records manifest/file hashes. Raw provenance metadata retains old paths;
  maintained docs/evidence selectors point into the archive. No primary source
  guard is bypassed; rerun as a new cohort.
- New three-family outputs are enforced under `results/final/primary/` or
  `results/final/smoke/`. Optional collections default to final/supporting;
  individual controls/runs default to final/manual. Status discovery searches
  final only unless an archived directory is explicitly selected.
- Receive tracing now selects `handle_rx`, `tun_recvmsg`, `tap_recvmsg`,
  `tcp_v4_rcv`, `tcp_rcv_established`, `tcp_recvmsg`, plus existing VXLAN RX
  decapsulation/handoff probes. Backend functions filter managed vhost tasks;
  TCP delivery uses inner Pod IPv4 scope, socket calls use benchmark task roles.
  Availability/counts are retained; absent observations are never zero cost.
  TCP recv socket calls can include blocked waits. Existing scheduler, KVM and
  device handoff observations complement TX/RX function panels.
- Placement defaults to all six architectures, both baseline/optimized, and
  two scopes per rebuilt case: worker-1→worker-2 cross-host; worker-3→worker-2
  same-host distinct VMs. All three workers receive selected queues/affinity;
  restoration precedes task replacement. Scope order reverses by sample/block.
  Local validation uses excluded warm-up/capture, no matching physical egress
  Pod traffic and hardware TX <1% estimated application bytes. Case acceptance
  requires that proof; no placement-only off-link claim. Same-host hypervisor
  tracing tracks both endpoint VMs' backend tasks.
- Analysis never pools scopes. B1 uses two physical hosts / two guests CPU;
  B2 one host / two guests. Local host VXLAN can switch without a tunnel,
  so this is a complete-architecture control, not isolated encapsulation cost.
- Batches preserve optimization contrasts: placement shares each setup between
  locations/workloads; isolation shares only default/10µs pairs within a setup.
  Queue/affinity/forwarding contexts and families remain distinct. No new
  saturation-loaded RR or queue-depth sweep was added.

Final primary default counts, excluding validation/diagnostics:
physical reference A: 60; placement B1+B2: 1,080 in 36 rebuilt cases; focused
isolation C/D: 450 in 24 setup groups. Total 1,590 / 13.25 benchmark hours,
plus substantial rebuild and trace time. `--scopes cross-host` reduces placement
to 540; factorial isolation (1,215) remains an explicit separate design.

[Final table templates](final-report-tables.md) show A physical, B1 cross-host,
B2 cross-VM same-host, C component conditions, D matched effects, E1 TX/E2 RX/E3
waiting. All analyzers export their tables to Markdown/CSV/JSON. E exports
function counts, exact symbols and waiting rows; measured instrumented RR is
its final column. Inclusive callback times cannot be summed. This is TX/RX
callback coverage across the RR exchange, **not** a correlated per-request,
additive distributed latency budget. Raw traces cannot backfill missing old RX
probes. Historical observations remain a separate cohort.

Local validation: 201 unit tests ran, 200 passed and one Jinja2-dependent test
was skipped in the controller Python environment. All Python modules compile;
cluster validation, syntax checks for four changed experiment/reset playbooks,
Terraform formatting and diff whitespace checks pass. Read-only loading of the
archived head-to-head still returns its 270 accepted observations. All four
paper evidence selectors resolve to archived collection manifests.

Offline preview: `python3 experiments/cli.py plan final --smoke --traces`.
Run the three families sequentially after actual reservation setup and live
smoke/restoration acceptance; no auto-launch was scheduled. Primary sources
must stay fixed for resume. See experiments/README.md for commands and scope.

Earlier notes below document iteration history and are superseded by this section
where they describe compatibility aliases, old result locations or old defaults.

## Custom guest Table B and function-column Table E — December 3

Added optional guest-vxlan architecture (vm-vxlan-1450 / vm-vxlan-bpf-1450) to
head_to_head and the default grouped placement launcher. New schedule has six
architectures, 36 rebuilt cases and 540 ordinary invocations; legacy direct
head_to_head command still defaults to original three. Fixed capture preflight
for guest transport DF ping and explicit custom guest tunnel topology validation.
This implements the missing full-package guest test, not new measured evidence
or an equal-network-CPU-budget comparison.

Added optional placement --traces with separate RR trace and adjacent untraced
references. Primary metadata/rows exclude diagnostics. All three new-family
analyzers export Table E through analysis/trace_table.py: target/function inclusive
callback means and final measured instrumented RR aggregate, not summed nested
times. Raw counts, exact symbols, source identity and availability retained.
The placement analyzer also exports Table B with all selected architectures,
performance variability, replication and host/guest CPU. New schemas live in
docs/final-report-tables.md. Generated populated historical Table E from five
passed saved E2 traces under results/previous/paper-revision-20261202/table-E-historical;
linked from manuscript and refreshed Word copy. No current numbers fabricated.
No new live runs. Cross-machine correlated per-request critical-path tracing
remains unimplemented and explicitly distinguished from Table E summaries.

## Experiments organized and default isolation reduced — December 3

Moved implementations into experiments/{studies,analysis,controls,tracing,
datapaths,shared,paper,labs}; retained prototypes/tests. All original flat .py
paths were initially compatibility aliases; the final workflow below removed that layer.
That earlier iteration is superseded by canonical-only imports in the final workflow. Corrected repository-root discovery
and standalone remote-agent source paths. Head-to-head/attribution/host-baseline
snapshots now include recursive implementation sources, aliases and mapping;
historical result snapshots untouched. Old immutable primary hashes must not be
bypassed to resume across this refactor.

Added catalogue.py and cli.py: list, plan/run/analyze named families. Recommended
final plan bundle previews host-baseline, placement and isolation; it is offline,
not a live pipeline. Placement launcher selects all five architectures (450
ordinary invocations); legacy head_to_head.py default remains original three.
Optional paths, mtu and historical modes/bottleneck/forwarding entries remain.
New experiments/README.md inventories questions, pairings, status, commands and
folder layout; shortened root README and updated AGENTS organization guidance.

Attribution CLI default is --design focused: original baseline→two queues→pinned
→fresh return at default idle; prerequisite-matched legacy/BPF forwarding × idle
at two queues/pinned; full-package queue/affinity removals. 24 fresh setup groups,
450 ordinary runs. Explicit --design factorial retains 45 groups/1,215 runs.
Focused design does not estimate all interactions or original-profile idle pairs.
Each retained condition still measures all three workloads. Diagnostic policies
match selected setup policies. Recompute new effects within their contexts and
do not add conditional percentages or pool old cohorts. Unit plan() default stays
factorial for compatibility; CLI always records explicit design.

Validation: 192 tests (one optional skip), alias/canonical identity, standalone
agents, source-snapshot coverage, focused contrast coverage/counts, factorial
retention, legacy commands, CLI previews, docs links, cluster validate, Terraform
format and diff checks. No remote actions or result-folder mutations.

## Physical-host latency and wake-up control implemented — December 3

Added experiments/studies/host_baseline.py and analyze_host_baseline.py. Direct netperf
TCP_RR (explicit 1-byte request/response) binds experiment IPv4 addresses on both
physical hosts, validates physical route/NIC/MTU, and compares default/10us idle
policies in both directions. Default 60 ordinary 30s runs: 3 measurement periods,
2 directions, 5 pairs, 2 policies. These periods retain host boots and are not
independent rebuilds. Explicit audited --host-kernel required for primary.
Optional --address overrides, --temporary-addresses and --install-netperf expose
routine preparation. Dedicated foreground netservers/added addresses have bounded
SSH leases and cleanup records; no VM reset or existing bridge/offload/MTU changes.
CPU QoS helper accepts explicit physical targets without guest discovery.

--traces adds separate bounded physical-interface queue/scheduler observations
with adjacent untraced RR references and raw CPU-idle state counters. No VXLAN
function probes in this control; no direct hardware C-state exit-time or additive
latency budget claimed. Audits preserve physical host boots/kernels, NIC/CPU
policies, routes, counters, qdiscs and CPU snapshots. Analyzer exports successful
primary observations, equally weighted measurement-period summaries, idle pair
contrasts and separate trace/perturbation evidence. Rejects smoke and invalid
physical paths. Guide docs/experiments/host-baseline.md; README/TODO linked.
Validation: 10 baseline tests, 12 latency tests, full suite, CLI previews, compile,
cluster.sh validation, Terraform formatting and diff check. Live server binding,
netperf compatibility, trace attach and cleanup still require reservation smoke.
No remote setup, address installation or benchmark was run.

## Component attribution automation implemented — December 3

Implemented experiments/studies/attribution_study.py with original/legacy-prerequisite/
BPF host-VXLAN profiles, full one/two queue × original/pinned affinity contexts,
paired default/10us idle policies within each setup, all three workloads and
return-to-reference controls. Default 3 blocks × 3 profiles × 9 conditions ×
5 reps × 3 workloads = 1,215 ordinary invocations across 45 setup groups.
Smaller recorded --profiles selection supported. Source/config hashes, explicit
primary guest/host kernel requirements, invariant hardware checks, physical
path validation, service/runtime audits, PID affinity audits, shared lock,
resumable attempts and verified cleanup are retained. Separate --traces uses
existing four-machine scheduler/function/queue/KVM tracer with adjacent untraced
RR references; no cross-machine timestamp subtraction or additive latency budget.

Added analyze_attribution.py (accepted complete setups only; no smoke/trace
pooling; per-invocation, setup and per-block contrasts; equal-weight rebuild
contrast summary; matched idle pairs; diagnostic/trace/perturbation exports).
Raw diagnostics retained; no causal interpretation of TCP ratios. CPU-per-work
proxies remain qualified for window alignment. Added qdisc observations to active
diagnostic samples. queues.py now waits for live kubelet exec/Cilium status after
Node Ready, addressing cached Ready after reboot. Added kernel_guard.py for
installed Ubuntu kernel GRUB selection/restoration without installing kernels or
rebooting; explicit pin required per session, not an update-service policy.
Guide: docs/experiments/attribution-study.md. README/TODO linked and updated.
No SSH, deployment, kernel mutation or CloudLab run performed during implementation.
All live acceptance and final-report metric recomputation remain pending compute.
Validation: full suite 176 tests (175 passed, one optional skip), 12 targeted
attribution tests including analysis export, cluster.sh validate, Terraform fmt,
CLI dry runs, Python compilation and diff check. No live correctness claim.

## Baseline attribution TODO and new reservation — December 3

Added baseline bottleneck characterization to docs/todo.md: per-core/vhost load,
queue distribution/backlog/drops, Pod TCP indicators, supported scheduling/wake-up
measurements and separate traces. Each intervention should connect baseline
constraint, diagnostic/performance changes and reversal; do not sum inclusive
callback times. User reports compute reserved starting December 4, 2026 for
final-report metric recomputation. Endpoints/hardware/duration are not supplied;
no automatic start, deployment or schedule created. Added readiness, fixed-kernel,
new-cohort provenance and synchronized final artifact checks for that session.

## Optimization attribution plan expanded — December 3

Expanded docs/todo.md around the user's priority: explain the large latency and
throughput changes and motivate each optimization. Added motivation/evidence/gap
matrix, missing RR queue/affinity and matched forwarding-throughput controls,
paired idle-throughput tests, and forwarding×idle interaction at the earlier
two-queue/pinned reference. Preserve BPF prerequisite controls and conditional
affinity effects; no synthetic pooling or additive percentage claims. Added
package-removal and loaded-latency diagnostics, with queue-depth changes secondary
to evidence of backlog. Plan only; no live tests or automation implemented.

## Follow-up TODO started — December 3

Created [research follow-up TODO](todo.md) at the user's request. First item is
isolating one versus two VirtIO queue pairs for TCP_RR latency, with fixed
forwarding/idle/affinity policies, balanced repeated setup blocks, worker
readiness checks and restoration. Queue changes restart workers; do not claim
unchanged boots. This is planned work only, not a new implementation or run.

## CPU activity added to consolidated T14 — December 2

Added RR and Four Stream mean CPU columns, each host / guest busy-core
equivalents summed over the two endpoints in that role. One busy core is 100%
of one logical CPU, not whole-machine utilization. H equally weights rebuild
means; N averages five observations; A2 reads five passed Pod phase summaries
per workload and averages the two machines' busy_core_seconds / own active
window. All 14 measured rows have data; optimized native/bridge stays blank.
Host includes guest execution: do not add the two roles. These are CPU activity,
not CPU-per-work ratios. Updated generator, manuscript, Word and T14 CSV/MD.
Checked original H optimized-host CPU values against T16, row coverage, Word
XML, three paper-build tests and diff check. No remote actions.

## Consolidated attachment table — December 2

Expanded manuscript T14 in Section 4 to 15 rows: six H conditions (three
rebuilds), six N conditions (one completed block), historical A2 direct-1450
and bridge-1450 baselines, and an explicitly unmeasured optimized native/bridge
row. Cohort/repetition column and note distinguish between-rebuild SD from
within-setup invocation SD, guest MTUs and macvtap parents. No pooling. T27 is
explicitly the same N subset rather than additional observations. Section 7
identifies the H subset for the completed placement study. Updated build_paper.py
so regeneration preserves expanded T14; values read from accepted source
measurements. CSV and Markdown table exported in results/previous/paper-revision-20261202;
editable Word regenerated. Fifteen-row coverage checks, three paper-build unit
tests, Word XML validation and diff check passed.

## Attachment results moved to Section 4 — December 2

Moved T14 into Section 4 with explicit Cilium attachment analysis, followed by
the host bridge/macvtap comparison referencing T27, then local/no-tunnel controls.
Section 7 reuses T14 by reference for package and placement conclusions.
No observations duplicated or changed. Revised Word copy regenerated.

## Paper revised to grouped questions — December 2

Reorganized docs/paper-draft.md into native MTU/baseline placement, attachment
controls, paired tunnel-path latency, queue/affinity/guest-forwarding/idle
interventions, two combined-package collections, and discussion. Existing table
IDs retained. Added T27 generated from analyzer-validated passed block-1 cases
only (90 observations); mean and within-setup SD, not rebuild SD. Failed block-2
observations excluded. New artifact directory results/previous/paper-revision-20261202
contains editable paper-draft.docx, portable Markdown, prior manuscript and
selected observation/block-mean CSV/JSON. Historical artifacts remain intact.
Integrated helper/vhost traces in tunnel-path analysis, ip_forward execution
checks in guest-forwarding analysis, and TC shortcut as brief negative discussion.
Added CPU-window alignment and per-work proxy limitations. Updated paper-evidence
Word link and results-guide's obsolete unmeasured status. No live operations.

## December 2 requested repair — access still blocked

Retried both generated hypervisor SSH aliases concurrently with bounded connect
timeouts and unchanged host-key verification. Both ms0828 and ms0803 still time
out on TCP/22. No guest mutations or collection restart attempted. Asked the
user asynchronously whether the reservation is still active or expired/changed.
Verified all six passed block-1 cases each retain 15 successful observation
records (90 total). Repair pending access: inspect installed reference kernel
6.8.0-147 on worker-1, select/preserve it across worker reboots, verify the
full original hardware fingerprint, then resume existing study unchanged.
Do not reset fingerprint/reference to accept 6.8.0-151. If original kernel or
host boot invariants cannot be restored, retain old study and collect a new
separate cohort rather than pooling across changed kernels/hosts.

## December 2 later update — kernel drift stopped resumed block

Primary attempt 2 failed its unchanged hardware fingerprint before measurement:
worker-1 booted 6.8.0-151-generic rather than reference 6.8.0-147-generic.
A recursive comparison showed this is the only fingerprint difference; physical
host boots/kernels/policies, worker-2 kernel and guest resources matched.
Restoration passed. Study remains failed: block 1 six cases/90 invocations
complete, blocks 2 and 3 incomplete. Do not bypass the invariant or pool kernels.
Attempted live inspection to check /boot for the retained reference kernel;
node1 (ms0828) SSH now times out. No kernel or boot policy changes were applied,
and collection has not been restarted. Need restore original guest kernel and
pin its boot selection (or start a separate full study with fixed new kernels)
once host access returns. Investigate unattended upgrades as a possible cause;
not yet confirmed. Monitor exited on failure as designed.

## December 2 status and primary resume

Overnight primary stopped in block 2 optimized host-macvtap, first RR preflight:
API-server exec to worker-2 kubelet 10.74.0.21:10250 returned connection refused.
Six complete block-1 cases (90 primary invocations) passed; two additional
observations belong to the incomplete failed case and must not be pooled with
its replacement. Baseline restoration passed. Monitor recorded terminal failure.
Resumed sequence PID 3580701 using head_to_head.py --resume; no benchmark source
or settings changed. Block-02-host-vxlan-macvtap-optimized-attempt-2 confirmed
running, fresh setup. Launch script now selects --resume for an existing primary
manifest and skips passed orchestration steps. Original failures retained.
Five-minute monitor restart used local sandbox after escalated launch approval
timed out; inspect overnight-monitor.json for liveness on next query.

## Overnight monitoring authorized and started — December 1

The user superseded the earlier no-monitoring preference and requested overnight
monitoring. Started detached monitor PID `3255486`, script
`results/previous/new-trials-20261201/overnight_monitor.py`. It reads saved manifests every
300 seconds, records phase, completed cases and primary observations, errors,
and sequence-process liveness. State: `overnight-monitor.json`; timestamped
history: `overnight-monitor.jsonl`. Stops when sequence completes/fails or its
process stops. It does not restart experiments, modify results, or send external
notifications; investigate any recorded failure on the next requested review.
Primary collection was running at launch; all six smoke cases and smoke
restoration passed. The monitor is local background automation, not a promise
of an actively reasoning agent or proactive chat notification overnight.

## Trial failure repaired and sequence resumed — December 1

A requested one-time status check found deployment passed but initial native
setup failed on worker-2 SSH (`Connection closed by UNKNOWN port 65535`).
No smoke or primary measurements had started. All four guests subsequently
passed direct SSH and passwordless sudo checks using generated aliases; node2
VMs were running with matching DHCP leases. This is consistent with provisioning
DHCP discovery preceding SSH readiness, rather than a stale address or key.
Added a bounded `wait_for_connection` pre-task to reset-kubernetes.yml
(300-second timeout, 10-second connect timeout, 5-second retry interval).
Ansible syntax and diff checks passed; Python suite: 164 run, one optional skip.

Updated the ignored launch orchestrator to resume failed sequences, skip passed
steps and archive the previous manifest/error. Resumed PID `3138411` without
redeploying. One startup verification reported RUNNING, 1/4 orchestration steps
complete, phase initial-native-setup, executing the new SSH readiness gate.
Smoke and primary remain queued behind successful setup; their completion is
not claimed. Collection log retains the original error and a resume separator.
Status command remains `python3 experiments/controls/status.py --directory
results/previous/new-trials-20261201`. No continuous monitoring was started.

## New CloudLab trial sequence launched — December 1

At the user's request, changed deployment endpoints to
`node1=ms0828.utah.cloudlab.us` and `node2=ms0803.utah.cloudlab.us`.
Unpadded ms828/ms803 names did not resolve; the zero-padded names resolved and
SSH checks succeeded on both. Both expose management `eno1` and experiment
`eno1d1`. Existing SSH keys, VM topology and base direct attachments retained.
Local suite: 164 tests passed with one optional test skipped.

Started detached PID `3129789`, orchestrator
`results/previous/new-trials-20261201/launch.py`, log `collection.log`, status
`collection.json` in that directory. Sequence: deploy with automatic apply,
reset/setup direct-1450, development smoke for native-macvtap / host-vxlan /
host-vxlan-macvtap, then a separate primary collection with the same architectures.
Smoke and verified restoration must pass before primary starts. Primary has
three rebuild blocks × six baseline/optimized cells × five repetitions × three
workloads = 270 ordinary 30-second benchmark invocations. Separate results are
`results/previous/new-trials-20261201/smoke` and `.../primary`; never pool smoke data.
Provisioning/setup use the shared collection lock; study runners acquire their
own lock. A launch-scoped SSH wrapper skips a broken NixOS system SSH config
when no explicit -F config is supplied; generated SSH configs and host-key
verification remain in use. No system SSH files were modified.

**The user explicitly requested no monitoring.** Only launch was recorded;
deployment, smoke and primary outcomes have not been checked. Do not imply
measurements are underway or complete until requested status inspection.
Query the sequence with:

```bash
python3 experiments/controls/status.py --directory results/previous/new-trials-20261201
```

For detailed benchmark progress once primary exists:

```bash
python3 experiments/controls/status.py --directory results/previous/new-trials-20261201/primary
```

Or ask: “Query the new CloudLab trials on ms0828/ms0803 and report the current
phase, completed cases and any errors; do not start continuous monitoring.”

## Proposed presentation outline — December 1

The user requested staged content and speaking notes, explicitly no slideshow,
with each slide planned for one minute. Created `docs/presentation-outline.md`:
15 proposed slides /15minutes, organized as question/methodology, experiments
and measured takeaways, ending with pending controls and the scoped conclusion.
Every slide has separate on-slide content, speaking notes, evidence pointers
and author-facing status. Scripts contain113–122 words per slide, allowing brief
chart pauses at approximately120–130spoken words/minute; actual timing requires
rehearsal. Native full-package and host-macvtap controls are marked implemented
but unmeasured; custom guest full-package/equalCPU-budget and aligned-count/
matched-load CPU questions remain separately open. Completed observations are
not labeled invalid merely because extensions are pending. CPU-cost ratios are
qualified as approximate supporting proxies, not precise per-request savings.
Values checked against T04–T18 and corresponding source reports; all links and
15 note blocks were checked. No PPTX, rendered slide deck or new measurements
were created, and the manuscript/Word draft was not revised.

## Measurement metrics and interpretation for the paper — December 1

The user requested this reference after discussing CPU aggregation and the
limits of the derived efficiency metrics. These clarifications supersede any
earlier conversational wording suggesting that CPU µs/transaction was measured
directly or that its small SD established precise CPU savings. **The manuscript
and Word artifacts have not been revised to incorporate this discussion.** Only
this handoff is updated; use these qualifications when editing the paper.

### Raw observations, benchmark outputs and our calculations

| Category | What was retained | Interpretation |
|---|---|---|
| Raw system observations | Timestamped `/proc/stat` aggregate and per-logical-CPU counters, `clock_ticks`, Pod TCP counters, NIC counters and configuration snapshots | Cumulative counters/settings, not per-request CPU records |
| Benchmark-reported measurements | Original Cilium JSON/console: invocation throughput, RR transaction rate, mean/min/max latency and P50/P90/P99 | Netperf/Cilium already computes these summaries; we read their outputs rather than derive them from CPU samples |
| Our derived statistics | Counter deltas, CPU time/utilization/busy cores, TCP ratios, paired differences, percentage changes, run/rebuild means and SD | Each requires its stated scope, denominator and replication unit |
| Our approximate cost proxies | Whole-host CPU-seconds/application GB and CPU µs/RR transaction | Combine CPU sampling with a benchmark rate over a different window; not exact per-transaction CPU costs |

We saved CPU time-series data, not just one average utilization number. Each
sample includes the raw `/proc/stat` text and timestamps; phase `summary.json`
records `busy_core_seconds`, `observed_active_seconds`, per-core utilization
and the client activity window. The checked final-study run records
`clock_ticks=100`: exported CPU accounting units are 10 ms, not microsecond
request-level timing. Expressing a derived ratio in µs does not create
microsecond measurement resolution.

For transactions, the checked Cilium report retains **ops/s**, not an exact
completed transaction total or a log of individual transactions. For example,
4067.11 ops/s over the nominal 30 s implies about122,013 transactions, but that
is an estimate from the rate/duration, not an independently recorded count.
One RR transaction is a complete request/response exchange, not one packet.
Latency distributions are benchmark summaries, not saved per-request samples.

### CPU aggregation and units

For each physical host, busy CPU time sums the user, nice, system, IRQ and
softirq counter increments and divides by `clock_ticks`. Idle, iowait and steal
are excluded from this busy-time sum. Guest time is already included in Linux
user/nice accounting and must not be added again. Per-core records remain
available even when the paper shows aggregate values.

- **CPU-seconds:** accumulated busy time across logical CPUs. Over one wall
  second, four fully busy logical CPUs contribute4CPU-s; four at50% contribute
  2CPU-s. It is not elapsed time and not electrical energy.
- **Busy-core equivalents for one host:** its busy CPU-seconds divided by its
  own observed active seconds. A value of2 means two fully busy logical CPUs'
  worth of activity, not necessarily two particular CPUs.
- **Final-study host busy-core equivalents:** sum the independently normalized
  values for both physical hosts. Their observed windows can differ slightly;
  do not treat the result as two CPU-time totals collected over one perfectly
  synchronized common interval. Guest columns separately sum the two endpoint
  VMs. Physical-host accounting already includes VM execution, so **never add
  the host and guest columns together**.
- These are whole-machine observations, including applications, virtualization,
  networking, monitoring and background activity; they are not exclusive VXLAN
  processing costs. CPU time is also not an instruction/cycle count.

### Window alignment and cost formulas

CPU/TCP/softnet summaries use samples inside the client-observed active netperf
window to exclude setup/cleanup. Alignment uses local SSH-receive timestamps,
not hardware-synchronized clocks. One checked host accumulated52.46CPU-s over
26.663 observed active seconds inside a nominal30s benchmark. NIC counter
windows instead cover the whole invocation, including setup; retain that
different scope when discussing drops or physical traffic.

The final-study calculations are, per invocation:

```text
B = sum over both hosts (busy CPU-seconds / observed active seconds)
estimated host CPU µs/transaction = B / benchmark RR ops/s × 1,000,000
estimated host CPU-seconds/GB     = B / (benchmark Gb/s / 8)
```

GB is decimal application gigabytes. RR and throughput are separate workloads.
We normalize CPU time by its own observed duration; we do **not** simply divide
26.66s of CPU work by an inferred full30s transaction count. The remaining
assumption is that the full-invocation benchmark rate represents the interior
CPU windows. Changes in rate during a run, differently aligned host windows
and background activity can bias that proxy. The saved data do not quantify
that error or assign CPU time to individual requests.

T17 computes each invocation's ratio first, averages within each rebuild, then
weights the three rebuild means equally. It is not a ratio of the overall
averaged CPU/throughput columns. Its SD describes variation of those derived
rebuild estimates, **not measurement accuracy**:846±5µs/transaction does not
mean the true attributable CPU cost is known within5µs. A repeatable systematic
window/scope bias can remain. Earlier E queue/affinity CPU-s/GB proxies carry
similar alignment/scope limitations and remain their own collection block.

Higher busy-core utilization can accompany lower CPU cost per unit of work:
these are fixed-duration maximum-rate tests, not matched-rate tests. Optimized
host VXLAN processes more transactions/bytes each second and uses more CPU
each second. That can reduce estimated CPU-s/GB without reducing busy-core
equivalents. We did not measure utilization at an equal offered rate, nor power.

### How to use the results in the paper

Keep benchmark-reported throughput/latency and separately observed CPU activity
as principal results. Label CPU/transaction and CPU/GB **approximate whole-host
cost proxies**; prefer them as supporting/appendix observations rather than
proof of precise efficiency gains. Section5.2's throughput intervention/reversal
(5.664→6.427→5.665Gb/s) is unaffected by the CPU-window approximation. Its
10.647→9.825CPU-s/GB interpretation needs the proxy qualification.

TCP retransmissions/1000OutSegs use two Pod TCP counter deltas over the same
sampled interval, so they do not have the CPU-versus-benchmark-rate mismatch.
They still describe transport-counter scope, not a physical-packet loss rate.
Paired tunnel penalties subtract the matching pair's benchmark means; change
percentages use the specifically named reference, not one universal baseline.
P99/min/max averages summarize invocation statistics, not pooled transactions
or global extrema. `n four-stream` counts benchmark invocations, each with four
concurrent TCP streams; it does not count packets, transactions or streams.
Component-study SD is across the stated runs/pairs; final-study SD is across
three rebuild means after within-boot averaging. Do not pool these units.

Future stronger CPU-efficiency measurements would count completed work and
CPU time over the same explicit interval and include matched offered-load
comparisons. Those synchronized-count/matched-load tests are **not implemented
or measured** by the newly added native/macvtap controls.

Implementation references: [sampler](../experiments/tracing/diagnostic_agent.py),
[CPU window and counter reduction](../experiments/tracing/diagnostics.py),
[final-study CPU aggregation](../experiments/analysis/analyze_head_to_head.py),
[per-invocation cost and rebuild weighting](../experiments/paper/build_paper.py).
Example raw phase: `results/previous/vxlan-head-to-head-20261127T204024.237020Z/`
`block-01-host-vxlan-optimized-attempt-1/sample-01-rr/measurement/phases/`
`sample-01-pod-rr/`; host `samples.jsonl` files, `summary.json`, and child
`measurement/reports/` plus `console.log` preserve the inputs.

## Prepared locally: host VXLAN over macvtap — December 1

The user authorized adding this missing attachment experiment, without live
CloudLab access. Added optional `host-vxlan-macvtap-1450` baseline and
`host-vxlan-macvtap-bpf-1450` guest-BPF mode. Both use direct/macvtap over
`cs740hvx`, native Cilium guests, no `cs740br`, inner/guest/macvtap MTU1450,
physical MTU1500, VNI740/UDP4789. Baseline retains kube-proxy/original forwarding;
the BPF alias changes supported guest prerequisites. Original MODES and default
head-to-head six cells remain unchanged.

`head_to_head.py --architectures host-vxlan host-vxlan-macvtap` schedules a new
bridge-vs-macvtap host comparison with baseline/full optimized profiles:
3rebuilds ×4cells ×5repetitions ×3workloads =180 ordinary invocations. New analyzer
contrasts retain profile/block identity. Existing physical capture validation
is reused; live XML/link/FDB audits additionally prove actual macvtap parent,
managed MAC, mode, MTU, VNI/port/VTEP/flood peers, no bridge or guest tunnel.
Standalone runs require cross-host Pod-only traffic, valid native Pod CIDR,
matching live Native/Legacy or Native/BPF status, kube-proxy prerequisites and
RX activity on both host tunnels. Setup/run alone do not apply the full package.

Important lifecycle change: never delete a VXLAN parent with live macvtap
children. New `infrastructure/ansible/files/host-vxlan-device.py` preserves such
parents. Setup runs host tunnel preparation before Terraform and finalization
after VM attachment reconciliation. Bridge attachment is deferred until old
macvtap children detach; empty bridges/retained unused tunnels are removed only
after reconciliation. Underlay endpoint drift with live children fails closed;
restore the normal bridge mode first before changing underlay settings. Direct
interfaces continue to omit MTU XML; live macvtap MTU reconciliation uses the
VXLAN parent. Setup also rejects an active temporary path override.

Guides: docs/experiments/host-vxlan-macvtap-1450.md and
host-vxlan-macvtap-bpf-1450.md. Local suite:164 tests,163 passed/1 optional Jinja
skip; that Helm rendering test passed separately with Ansible's dependencies.
Changed playbooks pass syntax checks; host templates were rendered directly
for bridge/macvtap and1450/1500, peer arguments and bash syntax checked. Local
Ansible task execution could not start its RPC server in this environment, so
direct rendering was used. Cluster syntax, Terraform fmt and diff checks passed.
Dry-run setup/schedules performed no SSH or deployment. No CloudLab acceptance,
correctness smoke or performance measurement has occurred: live libvirt/kernel
stacking must still pass the documented smoke/path/restoration gates. Existing
results and base config remain untouched. No commit/push requested.

## Draft paper and supporting data appendix — December 1

The user authorized adding the supporting controls, building tables and writing
a comprehensive paper draft. Created `docs/paper-draft.md` (~6,800 words including
tables) around native MTU, baseline placement and architecture optimization.
Local output is `results/previous/paper-evidence-20261201/paper-draft/`: manuscript MD/DOCX,
data-appendix MD/DOCX,26 unique CSV/Markdown tables, sample-level CSV exports,
five figures, source selections and verified additional raw evidence. Main Word
draft has12 editable tables and5 embedded PNGs; appendix has26 editable tables.
DOCX ZIP/XML/relationship structure and document links were checked; no desktop
Word rendering was performed. The manuscript uses local evidence references;
publication literature/bibliography work remains distinct from these measurements.

New `experiments/paper/build_paper.py --output results/paper-draft-NEW` rebuilds tables
from accepted original measurements, copies supporting evidence with SHA-256
verification, updates marked table blocks in the manuscript while preserving
other prose, and writes the Word documents through standard-library OOXML in
`experiments/paper/paper_document.py`. Existing output directories are rejected.
Additional evidence includes full paired path/idle/tracing study, independent
original idle screening, bridge/same-host/1500-inner-MTU baselines, guest BPF
execution traces and TC shortcut correctness evidence.4020 additional copied
files total about1.99GiB; original sources and earlier curated folders remain
intact. `supporting-files.json` and `supporting-selection.json` index the copies.

T17 is a NEW derived whole-host CPU cost per transaction/GB table from existing
final-study observations, not a new benchmark: compute the cost ratio within
each invocation, average within boot, then weight the3 rebuild means equally.
Optimized host costs are846.129±5.135µs/transaction and9.442±0.147CPU-s/GB;
optimized Cilium/macvtap1134.377±59.302 and13.636±0.090. Host totals include guest
execution. Unit tests cover ratio-before-averaging, rebuild weighting and editable
Word table structure. Primary observations exclude trace/smoke timings; trace
and correctness tables are explicitly labeled. H's complete-package results
fill historical combined-package gaps only for its3 architectures; fully
optimized native/custom guest comparisons remain unmeasured.

No CloudLab access, reset, deployment or measurement occurred. Do not interpret
the new tables/prose as new experimental conditions. No commit/push requested.

## Organized paper evidence — December 1

The user requested separate folders for native MTU overhead, Cilium/custom
guest/hypervisor VXLAN, and further host-architecture optimizations. Created
`results/previous/paper-evidence-20261201/` with three numbered section indexes, selected
raw attempts, tables/figures, original collection manifests/source snapshots
and a SHA-256 file inventory. Original collections remain intact. The bundle
is approximately9.04GiB (18,920 copied files); measurements remain ignored.

`docs/paper-evidence.md` is the tracked entry point. `experiments/paper/export_paper.py`
recreates this fixed paper selection into a new results folder; `--dry-run`
prints the selection, `--plots` adds a native-only MTU chart. The actual bundle
includes that SVG/PNG chart and a native-only numeric report regenerated from
the two baseline attempts. Segment2 selects A2 only, not pooled A1+A2. Segment3
keeps queues/affinity, forwarding/idle, forwarding-only throughput and the
final combined-package study in separate subfolders. Configuration audits and
restoration evidence are retained; failed/smoke/profile/trace observations are
excluded. Final capture validation remains validation-only inside case copies.

Every copied file was verified against its original. Selection identities,
successful final-attempt statuses, section links and counts were checked.
No CloudLab access, reset, deployment or benchmark was attempted. Optimized
native remains unmeasured; no new performance observations were invented.

## Prepared locally: optimized tunnel-free native control — December 1

The user requested implementation without CloudLab access. Added optional
`direct-1450-bpf`: native routing over direct/macvtap, Pod MTU1450 and
guest/physical MTU1500, with the supported BPF guest services/forwarding profile.
It remains outside default MODES. `head_to_head.py --architectures native-macvtap`
collects fresh baseline/optimized cells with the full two-queue, NUMA-aware
vhost-affinity and10µs physical-host idle package. Existing default six cells
are unchanged. Explicit architecture selection can combine native with VXLAN
in a new study; resume cannot change the saved selection. Analyzer tables,
plots and same-block contrasts follow the recorded architectures.

Native path validation requires physical-egress TCP with original Pod IPs on
both hosts, no observed benchmark VXLAN/fragmentation, full-size traffic and
no guest/host VXLAN/Geneve devices. Native CIDR checks require both worker Pod
CIDRs inside the non-masqueraded routing range. Setup/run alone change guest
forwarding, not queues/affinity/idle: use the coordinator for the full package.

Guide: docs/experiments/direct-1450-bpf.md. All validation is local; no SSH,
reset, deployment or measurement was performed. Performance remains unknown.
The completed November primary collection and all earlier measurements remain
unchanged. Do not append new cases to that historical collection. No commit
or push was requested for this implementation.

## COMPLETED: primary VXLAN head-to-head — November 28

The user authorized the full primary comparison, supervision, master table,
charts, impact analysis and baseline restoration. This task is COMPLETE. No
collection remains active. Do not restart benchmarks or repeat the smoke.
No measurement source changed and no code/tests were added during this run.
All changes are local documentation commits; do not push.

- Primary root: `results/previous/vxlan-head-to-head-20261127T204024.237020Z/`.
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

- New coordinator: `experiments/studies/head_to_head.py`; three architectures × baseline/
  optimized profiles. Cilium macvtap, Cilium TAP/Linux bridge, native guest Cilium
  over hypervisor VXLAN. Original default eight modes remain unchanged.
- Baseline retains ordinary Cilium BPF/offloads and kube-proxy, one queue, broad
  vhost masks, default idle. Optimized adds supported guest BPF forwarding,
  kube-proxy replacement/BPF masquerading, two queues, vhost pinning and temporary
  physical-host 10 µs idle QoS. The physical-host custom TC shortcut is excluded.
- Full procedure and standalone mode links: `docs/experiments/vxlan-head-to-head.md`.
  Primary command: `python3 experiments/studies/head_to_head.py --background` (3 rebuild
  blocks × 6 cells × 5 repetitions × 3 workloads = 270 invocations, 30 seconds).
  CLI dry-run was checked; **no primary collection has started**.
- Development collection `results/previous/vxlan-head-to-head-20261126T001447.410947Z/`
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

- Latency study results/previous/host-latency-20261125T183320.140179Z/ passed49/49.
- Throughput results/previous/host-followup-workflow-20261125T194314.961685Z/throughput/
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
- Full collation: results/previous/impact-collation-20261125T230019.309151Z/.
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
`results/previous/host-latency-20261125T181639.324738Z/` (3 pairs,20sRR). Final mean:
default960.677±13.309µs versus10µs502.360±7.688µs; average P991600→978.667.
All three paired reductions positive434.86–473.41µs. Final baseline rebuild
passed. analysis/report.md has final plots/tables. Draft interpretation is in
docs/host-vxlan-latency-followup.md. No claim of advantage over equally tuned Cilium.

Full study ACTIVE: `results/previous/host-latency-20261125T183320.140179Z/`, PID1535012.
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
`results/previous/host-followup-workflow-20261125T194314.961685Z/`, durable PID1579300.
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

Primary code/guide: experiments/studies/host_latency_study.py,
experiments/analysis/analyze_host_latency.py, docs/experiments/host-latency-optimization.md.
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
  verified cleanup: results/previous/bpf-integration-smoke-20261125T171045.529636Z/.
- Actual collector passed guest Legacy, guest BPF, then original host baseline:
  results/previous/bpf-forwarding-validation-20261125T172708.253081Z/.
  Guest legacy selected successful attempt2; BPF successful attempt1. Both
  endpoint agents' structured JSON proves Native/Legacy vs Native/BPF. Custom
  routes validated and both tunnel receivers advanced (~4891/4892 vs7330/7340).
- Combined host BPF / diagnostics / trace wrapper passed:
  results/previous/integrated-host-bpf-trace-20261125T175202.363427Z/.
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
interruption use python3 experiments/datapaths/host_bypass.py --restore. Recovery refuses
live owners or changed program IDs; never flush unrelated filters/Cilium links.

## Completed optional BPF prototype (November 25)

User requested the CPU idle/optimization breakdown in its own file and a
noncritical prototype. Both are complete: `docs/vxlan-latency-and-optimization.md`
and `experiments/labs/vxlan_bpf_lab.py --host cs740-node1-jump`.
The prototype is restricted to four disposable namespaces, never real Cilium
devices. It models an L3 forwarding shortcut retaining Linux VXLAN, not a host
bridge replacement or completed Cilium integration. Private per-attachment maps
select static prefixes/ifindices/MACs and count redirects/fallbacks/drops.
It does not preserve Cilium policy/identity; do not deploy it to the cluster.

Final live correctness run passed:
`results/previous/vxlan-bpf-lab-20261125T164717.298390Z/report.json`.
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
Full results and graphs: `results/previous/latency-isolation-20261125T144819Z/analysis/report.md`.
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

Final audit: `results/previous/latency-isolation-20261125T144819Z/final-state-audit.json`.
Host-vxlan-1450 is restored; all nodes Ready, guest queues one, original CPU masks,
physical MTU 1500 and inner MTU 1450. No path override, benchmark namespace,
tracer/benchmark process or CPU latency request remains. Base config and keys
are preserved. bpftrace and dependencies were installed on hypervisors.

Initial local snapshot: 732a76d. Implementation commits: 2a87e38, 424f2ac,
9aceae5, 715c568. Final documentation snapshot follows these in local Git.
Nothing pushed. Live work is finished; reproduction guide is
`docs/experiments/latency-isolation.md`. Retain raw data and prior studies.

## Completed overnight study (November 25)

The authorized work is complete. `results/previous/extended-study-20261125T042706Z/collection.json`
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

The durable active study is `results/previous/extended-study-20261125T042706Z/`.
Inspect `collection.json` and `collection.log`; use `experiments/controls/status.py`.
It holds the shared collection lock. Do not run competing tests/resets.
Resume failed work with `./experiments/studies/study.py --resume DIR --background`.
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

`experiments/analysis/analyze_study.py DIR --output NEWDIR` produces the combined report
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
`./experiments/studies/study.py --resume results/previous/extended-study-20261125T042706Z --append-host-controls --background`.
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
`results/previous/host-vxlan-1450-diagnostics-20261125T042125.395833Z/`: 3.73845 Gb/s and
8855 retransmitted segments in the identified sender Pod namespace. This is a
short diagnostic observation, not a five-sample conclusion. It exposed the
previous host-namespace observability hole. Inspect new repeated data before
claiming a bottleneck. Original three-mode results remain unchanged.

`experiments/controls/queues.py` gracefully restarts workers and changes only the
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

- `experiments/controls/configure.py`: interactive hostnames/NIC settings, preserving
  existing key paths and VM settings in the local base config.
- `experiments/controls/setup.py MODE --reset`: mode-specific infrastructure and fresh
  cluster setup. Direct/macvtap MTU must not be specified in libvirt XML.
- `experiments/controls/run.py`: pinned Cilium CLI performance measurements. `--pod-only`
  excludes host-network controls for matched Pod workloads.
- `experiments/studies/collect.py --background`: all eight modes, logs, raw reports,
  metrics CSV, consistent endpoint pairs, shared lock, and resumable attempts.
- `experiments/controls/status.py --watch`: latest comparison/collection progress; exits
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
results/previous/matched-vxlan-native1450-20261125T005229Z/
```

At the last status check, native-1450 had completed successfully and the VXLAN
performance measurement was running after the cluster rebuilt successfully.
All four Kubernetes nodes were Ready. This is a status snapshot, not a claim
that the background job has now completed.

Inspect `comparison.json`, `collection.log`, and `pid` in that directory, or:

```bash
./experiments/controls/status.py --watch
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
