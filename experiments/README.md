# Experiment catalogue and workflow

Use the question-led launcher from the repository root:

```bash
python3 experiments/cli.py list
python3 experiments/cli.py plan final --smoke
```

`list` and `plan` are read-only. `plan final` previews the three recommended collection families; it does not queue or run them. `run` delegates to one collector, retaining its lock, source/config checks, saved attempts and restoration. `analyze` is read-only and requires a new output directory. Run and verify each collection separately before starting the next; background launch is not completion.

## Current collection families

| Command name | Question and grouped controls | Ordinary default runs | Existing evidence |
|---|---|---:|---|
| host-baseline | Direct physical-host RR, both directions, paired default/10 µs idle and optional wake-up diagnostics | 60 | New implementation; live smoke pending |
| placement | Native and custom guest VXLAN over macvtap/bridge, Cilium/macvtap, Cilium/bridge, host VXLAN/bridge and host VXLAN/macvtap, baseline/full package, cross-host and cross-VM same-host | 1,440 | Historical original three architectures have 3 blocks; extension has 1 block. The combined 8-architecture schedule is a new collection |
| isolation | Matched native/host VXLAN bridge: queue/affinity, legacy/BPF forwarding × idle, package removals and return control | 900 focused; 2,430 factorial | New implementation; live smoke pending |
| paths | Paired custom guest/host tunnel versus bypass with separate instrumentation and historical path × idle controls | See generated plan | Historical results exist; optional rerun |
| mtu | Native Pod MTU 1500 versus 1450 | Two mode attempts, each with five samples/workload by default | Historical measurements exist; optional refresh |

The default three-family total is 2,400 ordinary invocations (20 benchmark hours at 30 seconds each), plus 48 placement rebuilds, 48 isolation setup groups, validation and diagnostics. Isolation adds 486 mandatory RR/Single/Four diagnostic invocations (4 h 03 min); its focused benchmark total is 11 h 33 min. The final bundle therefore exceeds 24 benchmark hours before placement/physical traces or rebuild overhead. Select `placement --scopes cross-host` to reduce placement to 720 runs. All counts exclude setup, path-validation benchmarks and diagnostics. RR and throughput are separate workloads, not latency under saturation. The physical reference uses repeated periods on the same host boots; architecture/isolation setups include cluster rebuilds. These replication units are not interchangeable.

### Recommended pairing and reduced schedule

Use the **isolation** family instead of running the older bottleneck, forwarding-only throughput and idle collectors again to answer the same host-component questions. Every selected isolation condition collects RR, Single Stream and Four Stream, so it fills the missing metrics without another workload-specific study.

The default **focused** design is:

| Guest profile | Queues / affinity | Idle policies | Purpose |
|---|---|---|---|
| Original | 1 / original masks | Default | Baseline |
| Original | 2 / original masks | Default | Queue effect |
| Original | 2 / pinned | Default | Affinity effect; earlier high-throughput reference |
| Original | Return to 1 / original masks | Default | Reversal/control for drift |
| Prerequisite-matched legacy | 2 / pinned | Default and 10 µs | Forwarding control and idle pair |
| BPF | 2 / pinned | Default and 10 µs | Full package; forwarding × idle comparison |
| BPF | 1 / pinned | 10 µs | Remove extra queue capacity from package |
| BPF | 2 / original masks | 10 µs | Remove affinity from package |

Repeat all ten conditions on **both host VXLAN/bridge and native/bridge**. That is 2 datapaths × 10 conditions × 3 blocks × 5 repetitions × 3 workloads = **900 invocations in 48 fresh setup groups**. A single explicit `--datapaths host-vxlan-bridge` selection retains 450 / 24 groups. It deliberately does not estimate every interaction or repeat original-profile idle pairs. Use `--design factorial` for the larger matrix of all queue/affinity/idle combinations in all three guest profiles, with return controls. Do not interpret a context-specific effect as universal or add gains across contexts.

`placement` retains its own baseline and optimized host-reference observations because it answers a different architecture comparison. Isolation native/bridge uses guest/Pod MTU 1450, matching host VXLAN; placement native/bridge uses guest MTU 1500. They are distinct configurations. Those values are not merged with isolation data. Historical measurements remain accepted evidence; do not rerun every historical collector solely because it is listed. If hardware or kernels change, fresh results form a new cohort.

Native/VXLAN effects remain separate. `table-D-interactions.*` compares the matched optimization changes, and `datapath-gaps.*` reports VXLAN − native for each condition. These compare complete paths across fresh setups, not isolated encapsulation callbacks. The factorial design is eight queue/affinity/idle cells per guest profile **per datapath**, plus return controls: 2,430 runs / 90 setup groups (1,215 / 45 for one selected path).

## Commands

```bash
# Offline planning; options pass through to the named runner.
python3 experiments/cli.py plan isolation
python3 experiments/cli.py plan isolation --design factorial
python3 experiments/cli.py plan placement --smoke
python3 experiments/cli.py plan mtu

# LIVE smoke validation. Read each guide's prerequisites first.
python3 experiments/cli.py run host-baseline --smoke --temporary-addresses --background
python3 experiments/cli.py run placement --smoke --background
python3 experiments/cli.py run isolation --smoke --background

# LIVE primary examples. Replace kernel placeholders with audited versions.
python3 experiments/cli.py run host-baseline --host-kernel HOST_VERSION \
  --temporary-addresses --traces --background
python3 experiments/cli.py run placement --traces --background
python3 experiments/cli.py run isolation --guest-kernel GUEST_VERSION \
  --host-kernel HOST_VERSION --traces --background

# Watch only when requested. Always inspect restoration before switching study.
python3 experiments/controls/status.py --directory results/final/primary/STUDY
python3 experiments/cli.py run isolation --resume results/final/primary/STUDY --background
python3 experiments/cli.py analyze isolation results/final/primary/STUDY --output results/final/primary/STUDY/analysis
```

A smaller explicit architecture selection can override placement's eight-architecture default. Resume uses the immutable saved selection. `mtu` and `modes` use the mode collector and have no `--smoke` switch; reduced-duration development invocations must be separately labelled and excluded from paper evidence. Their analysis is `aggregate.py` on selected successful attempts, not a pooled collection tree.

Guides: [physical baseline](../docs/experiments/host-baseline.md), [placement](../docs/experiments/vxlan-head-to-head.md), [isolation](../docs/experiments/attribution-study.md), [paired paths](../docs/experiments/latency-isolation.md), [native MTU](../docs/experiments/direct-1450.md).

## Supporting and historical commands

- `modes`: original eight baseline modes, including the custom guest tunnel and local-VM/MTU controls. Add optional modes explicitly through `--modes` as documented.
- `legacy-bottleneck`: original mode rerun and queue/affinity collector. Keep for reproducing its original evidence.
- `legacy-forwarding`: original forwarding/idle study and its separate throughput collection. New host-only attribution uses `isolation`; historical guest/Cilium controls remain distinct evidence.
- `vxlan_bpf_lab.py`, `forwarding_trace.py` and `prototypes/`: optional TC correctness/path experiments, not extra primary performance samples. There is no demonstrated repeatable TC shortcut gain.
- `configure.py`, `setup.py`, `run.py`, `kernel_guard.py`, `queues.py`, `affinity.py`, `hypervisors.py`, `with_cpu_latency.py`: preparation, individual measurements and scoped controls. Do not run lock-owning controls concurrently with collectors.
- `build_paper.py` and `export_paper.py`: offline evidence/manuscript artifacts. They do not launch benchmarks.

The new runners do not implement saturation-loaded RR, queue-depth sweeps, true jumbo-frame tuning, offload-capable hardware comparisons, equal-budget fully tuned custom guest VXLAN or an additive per-transaction cross-VM latency timeline. These remain in [the TODO](../docs/todo.md).

## Directory layout

```text
experiments/
  cli.py                 question-led launcher
  catalogue.py           study names, paired groups and runner/analyzer mappings
  studies/               collectors and experiment orchestration
  analysis/              read-only metric aggregation and contrasts
  controls/              config/setup/run, queues, affinity, kernel guard, agents
  tracing/               samplers, bounded tracers and forwarding diagnostics
  datapaths/             attachment and tunnel/bypass validation helpers
  shared/                paths, SSH access and CPU policy leases
  paper/                 evidence export and manuscript/Word generation
  labs/                  optional BPF laboratory runner
  prototypes/            standalone prototype source retained in place
  tests/                 local regression tests; not scientific measurements
```

Use grouped script paths or `python3 -m experiments.GROUP.MODULE`. The final workflow has no flat-script aliases, import mapping or compatibility loader. Remote agents are sent from standalone implementation sources and do not require this package remotely. Source snapshots include canonical implementations; historical primary collections cannot resume with this changed source layout.

```text
results/
  previous/              earlier measurements and prototype runs; immutable evidence
    archive-index.json   old → archived paths and manifest hashes
  final/
    primary/             fresh primary placement / isolation / physical studies
    smoke/               new development checks; never primary evidence
    supporting/          new optional mode, MTU and tunnel/bypass collections
    manual/              individual runs, controls and lab diagnostics
```

Earlier raw manifests retain their original paths as provenance. Maintained report references point to the archive. No historical samples are copied into fresh final means. The three final family runners reject primary/smoke output directories outside their respective roots. Optional/manual paths are supporting evidence and need explicit quality selection for paper use.

### Cross-VM same-host control

Placement batches worker-1 → worker-2 (cross-host) and worker-3 → worker-2 (same physical host, distinct Kubernetes VMs) within each rebuilt architecture/profile. Scope order reverses by sample/block; workload order rotates. All three worker experiment NICs get the selected queues and affinity, with recorded mappings and restoration. The same-host control requires an excluded physical-NIC capture and hardware TX-byte check proving benchmark traffic stays off-link. Failures reject the case. It does not replace a same-Kubernetes-node Pod test.

Both scopes measure RR, Single Stream, Four Stream and endpoint CPU. Table B1 uses two physical hosts / two guests; B2 uses one physical host / two guests. No scope pooling. Host VXLAN may switch between local VMs without encapsulation; Cilium/custom guest VXLAN may retain encapsulation. Thus B2 tests the local architecture path, not pure VXLAN callback overhead. Keep the separate physical-host reference (A) and cross-host component attribution (C/D).

## Final tables

[All final table definitions](../docs/final-report-tables.md) include custom guest VXLAN and distinguish inclusive callback means from measured end-to-end RR. Placement supports separate --traces diagnostic runs. Placement, isolation and physical-baseline analyzers export table-E.md/.csv/.json; counts and exact symbols are retained. Historical Table E is explicitly separate from future full-package traces.


The isolation report also includes **Table F**, connecting each optimization to configuration proof, machine/thread activity, TCP/NIC/softirq counters and idle-policy/restoration evidence. Numerical evidence is exported to evidence-*.csv/.json with condition and source identities; unsupported counters remain unavailable. See the [measurement scopes and interpretation limits](../docs/final-report-tables.md#f-configuration-proof-and-diagnostic-evidence-for-each-optimization).


Isolation diagnostics are mandatory for RR, Single Stream and Four Stream, with untraced references around each instrumented run. Bulk uses a bounded five-second queue/scheduler profile rather than full function-duration probing. Table E4 preserves throughput workload labels and trace perturbation; it never supplies an RR aggregate for a bulk observation. See [mandatory diagnostic coverage and cost](../docs/experiments/attribution-study.md#mandatory-rr-and-throughput-diagnostics).

The [distributed final study](../docs/experiments/distributed.md) runs complete
blocks on independent two-host reservations with isolated state and a validated
multi-testbed aggregator. Use `experiments/studies/distributed.py` for preparation,
launch/resume and status; `experiments/analysis/analyze_distributed.py` combines
accepted samples and matched block contrasts.
