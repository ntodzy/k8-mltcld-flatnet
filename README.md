# CS740 networking research

Compare Cilium VXLAN, native routing, and custom VXLAN tunnels across Kubernetes
VMs on two CloudLab hypervisors. The example topology has one controller and
one worker on host 1, and two workers on host 2.

## Configure the CloudLab hosts

```bash
./experiments/controls/configure.py
```

Enter the hostnames and experiment NICs when prompted; press Enter to keep
existing values. The wizard updates `infrastructure/config.json` and preserves
SSH keys and VM settings. No Ansible or Terraform edits are needed.
See [configuration options](docs/configuration.md) for command-line flags.

## Experiments

Start with the [experiment catalogue and directory guide](experiments/README.md):

```bash
python3 experiments/cli.py list
python3 experiments/cli.py plan final --smoke
```

The recommended families are physical **host-baseline**, architecture
**placement**, and component **isolation**. The focused isolation design combines
queue/affinity controls, forwarding × idle pairs and package removals on both host VXLAN/bridge and a matched native/bridge control:
900 ordinary invocations; `--design factorial` enables all combinations in 2,430 runs.
Isolation includes separate RR/Single/Four Stream queue/scheduler diagnostics and
adjacent untraced references automatically; these add time and stay outside primary means.
Placement batches cross-host and cross-VM same-host controls in each rebuilt
configuration (1,440 ordinary invocations). Prior evidence is under
`results/previous/`; new primary and smoke runs go under `results/final/`.
Plans are offline; live smoke and restoration checks precede primary collection.
[Paired path controls](docs/experiments/latency-isolation.md), native MTU and the
historical studies remain separate reproducible evidence.

Implementation files are grouped under `experiments/studies`, `analysis`,
`controls`, `tracing`, `datapaths`, `shared`, `paper` and `labs`. Use the grouped
paths or `python3 -m experiments.GROUP.MODULE`; flat compatibility scripts were removed. For an individual experiment:

```bash
# Removes cluster state, reboots guests, and rebuilds native routing.
python3 experiments/controls/setup.py native --reset
python3 experiments/controls/run.py native --client worker-1 --server worker-2
```

See the [runner guide](docs/experiments/runner.md) for Cilium reports and measurement
scope, and the [catalogue](experiments/README.md) for paired controls, status,
resume and analysis. All collectors share a lock; never run them concurrently.
New physical-baseline and attribution automation is locally tested and awaits
live verification. Historical results retain their own configurations and source
snapshots; do not resume a primary study with changed sources.

## References

- [Draft paper with editable Word manuscript and full data appendix](docs/paper-draft.md)
- [Paper evidence organized into MTU, VXLAN placement and optimization](docs/paper-evidence.md)
- [Latest primary VXLAN head-to-head: master table, charts and impact analysis](docs/vxlan-head-to-head-impact-report.md)
- [Completed study results and methodology](report.md)
- [Which result folders to use: baseline, BPF, idle and throughput](docs/results-guide.md)
- [Collated charts and measured impact of each experiment](docs/experiment-impact-report.md)
- [VXLAN packet paths and bypass options](docs/vxlan-datapath-and-bypass.md)
- [Collect CPU, queue, offload, and TCP diagnostics](docs/experiments/diagnostics.md)
- [Aggregate attempts into tables and graphs](docs/experiments/aggregation.md)
- [Host VXLAN bottleneck study and complete rerun](docs/experiments/bottleneck-study.md)
- [Paired tunnel latency isolation and kernel timing](docs/experiments/latency-isolation.md)
- [CPU idle effects and optional VXLAN BPF prototype](docs/vxlan-latency-and-optimization.md)
- [Host and guest BPF forwarding experiment comparison](docs/experiments/bpf-forwarding.md)
- [Hypervisor setup and NIC tuning](docs/hypervisors.md)
- [Infrastructure deployment and networking](docs/infrastructure.md)
- [Research abstract and schedule](docs/project-plan.md)
- [Troubleshooting](TROUBLESHOOTING.md)

The deployment controller needs Python 3.10+, Bash, OpenSSH, jq, Ansible Core,
and Terraform 1.5+ (1.7+ for mock-provider tests). The scripts assume the VMs
have already been provisioned with `infrastructure/deploy.sh apply` and that
`infrastructure/config.json` retains the original direct experiment NIC
attachments. The original custom VXLAN modes with inner MTU 1500 require a CloudLab LAN
supporting MTU 1550; the new inner-MTU-1450 modes use a 1500-byte underlay.
