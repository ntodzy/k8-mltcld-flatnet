# Physical hypervisor latency and wake-up baseline

`experiments/studies/host_baseline.py` runs TCP_RR directly between the two physical hypervisors on their experiment interfaces. No Pod, VM, VirtIO queue, bridge or VXLAN is in the selected packet path. This provides a physical-host networking reference and tests whether the idle-policy effect exists before adding the VM/tunnel architecture.

The benchmark is netperf TCP_RR with an explicit one-byte request and one-byte response. It retains the complete console/CSV and command, mean/min/max, P50/P90/P99 and transaction rate. This matches the small RR application workload used by Cilium perf, but is a separate standalone implementation/invocation cohort. It is application transaction latency, not one-way wire latency or a direct hardware C-state exit-time measurement.

## Prepare

Run from the repository root, after deployment has generated the host aliases and experiment-underlay inventory. Existing config/keys are reused. The two experiment IPv4 addresses default to the generated VTEP addresses; their use here does not imply VXLAN is traversed. Override them through `--address node1=IP/PREFIX --address node2=IP/PREFIX` if necessary. Hostnames and physical interfaces come from the deployment config.

The test requires an up, unbridged physical experiment NIC at MTU 1500 and route lookups that select it in both directions. It refuses an address assigned to another interface. It never removes or modifies existing interface addresses, routes, MTU, bridge ports or offloads. If a generated experiment address is not currently assigned, `--temporary-addresses` explicitly permits a leased addition, removed at cleanup. Choose experiment addresses reserved for these hosts; this is not an automatic address-allocation service. Do not use management addresses.

Both hosts need compatible `netperf` and `netserver` binaries. `--install-netperf` explicitly installs the Ubuntu netperf package via apt; it does not remove that package afterward. If the package/source is unavailable, provision the tool before collection rather than substituting another benchmark silently. Versions are saved. The default private netserver control port is 12874 (`--port` changes it); dynamic TCP_RR data ports must also be permitted by the existing experiment network. No firewall rules are added.

## Preview and collect

```bash
# Local schedule preview: no SSH, installation, address mutation or output creation.
python3 experiments/studies/host_baseline.py --dry-run

# LIVE development validation, four 3-second RR runs; never primary evidence.
python3 experiments/studies/host_baseline.py --smoke --temporary-addresses \
  --install-netperf --background

# LIVE primary; replace HOST_VERSION with the audited running host kernel.
python3 experiments/studies/host_baseline.py --host-kernel HOST_VERSION \
  --temporary-addresses --traces --background
```

The default primary plan is three measurement blocks × both directions × five pairs × default/10 µs idle policy = **60 ordinary 30-second RR invocations**. Policy order reverses by pair; direction order reverses by block. Every comparison constrains both physical hosts together, retaining their boots and network configuration. These are measurement blocks on the same host boots, not independent hardware rebuilds. This test does not measure bulk throughput or latency under saturation.

The default idle case uses a scoped default holder; the 10 µs case restricts eligible idle states on both hosts. Both effective policy and restoration are verified. Raw per-CPU idle-state usage/residency observations before and after each holder are retained. CPU/interrupt/softnet observations, interface counters, routes and qdiscs are recorded. Host kernel/boot, physical attachment, MTU and NIC/CPU policies are audited throughout. A matching host-kernel flag is required for primary execution; mismatches stop collection.

Host background activity and existing VMs are not stopped automatically. Keep their conditions fixed and interpret this as the physical-host path under that environment, not an idle, exclusive-machine or precise virtualization-cost subtraction.

## Wake-up diagnostics

With `--traces`, separate diagnostic runs follow ordinary collection, in both directions under both idle policies. Each instrumented 30-second RR run has a bounded 15-second scheduler/queue trace and adjacent untraced 30-second references. Physical-baseline traces omit VXLAN function probes and focus on netperf/netserver wake-up-to-running and off-CPU intervals plus physical-interface queue handoffs. All timestamps stay within each machine's clock domain. The trace starts before the remote benchmark begins, so its active window overlaps only part of the RR invocation.

These observations test whether idle policy changes transaction latency and whether task runnable delays accompany it. They do not directly measure hardware wake-up time, isolate interrupt delivery from all other processing, or produce an additive transaction-latency budget. Device queue timing is not exact-flow filtered. Diagnostic and ordinary performance remain separate; trace/reference differences also contain normal variation.

## Cleanup, status and analysis

Foreground netservers and any added experiment addresses belong to bounded SSH leases. EOF, termination or lease expiry stops the managed server process group and removes only its added address. The default lease is four hours; `--lease-seconds` can select 60–43200 seconds. Each per-run idle holder has its own shorter fallback. Cleanup verification is saved; no unrelated netserver is killed to free a busy port.

The coordinator uses the shared collection lock and refuses active temporary path/forwarding overrides. It can run before or after the VM study, but never concurrently. It preserves retry history and exact source/config hashes. Resume retains matching host boots, kernels and policies; a new reservation/host boot requires a new collection.

```bash
python3 experiments/controls/status.py --directory results/final/primary/host-baseline-TIMESTAMP
python3 experiments/studies/host_baseline.py --resume results/final/primary/host-baseline-TIMESTAMP --background
python3 experiments/analysis/analyze_host_baseline.py results/final/primary/host-baseline-TIMESTAMP \
  --output results/final/primary/host-baseline-TIMESTAMP/analysis
# Only explicitly interim, accepted successful attempts:
python3 experiments/analysis/analyze_host_baseline.py results/final/primary/host-baseline-TIMESTAMP \
  --partial --output results/final/primary/host-baseline-TIMESTAMP/analysis-interim
```

The report exports invocation metrics, measurement-block means/SD, equally weighted block summaries, paired idle differences, kernel diagnostic observations and trace/reference comparisons. P99 averages invocation P99s. Smoke, failed attempts and diagnostics are excluded from primary statistics. An interrupted collection's unpaired successful RR observation can be displayed in interim condition summaries; only complete default/10 µs pairs enter paired differences.

Implemented and tested locally only. Live server binding, address cleanup, netperf output compatibility, tracing availability and policy restoration still require a smoke run on the new reservation.

The analyzer emits [Table E](../final-report-tables.md) as well. Physical-host traces intentionally omit VXLAN functions, so those cells are unavailable; scheduler wake-up and queue observations remain in kernel-observations exports. A missing function observation is not zero cost.
