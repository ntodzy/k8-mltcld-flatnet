# Distributed final study

Each testbed owns an isolated source checkout, deployment config, generated SSH
inventory, Terraform state, collection lock and result tree. The workspaces are
under an ignored orchestration campaign directory. Existing SSH credentials are
reused; the main deployment configuration is preserved.

Assignments retain global block IDs: current hosts run block 1; ms0934/ms0923 run
block 2; ms1041/ms1025 run block 3. Every block contains both native and host
isolation paths and all selected architecture/profile comparisons. Testbed and
block are confounded, so causal contrasts are matched within each bed/block
before summarizing across beds. Different physical-host hardware, NIC policy and
software observations remain visible in each collection and hardware audit.

Order per bed: isolation, placement diagnostics (block 1 only), missing placement
architectures, then historical placement repetitions. The two new beds can
proceed to placement while block 1 is tracing; collection is serial within each
bed and parallel across beds. Three repetitions last 30 seconds each, sharing
VM state within a case. Independent blocks/configurations rebuild. No pilots
are scheduled. Failed cases retain attempts and require verified cleanup before
resume. Completed parent cases are excluded from their assigned block's new
plan and remain in the read-only parent collection.

```bash
python3 experiments/studies/distributed.py prepare \
  --directory results/final/orchestration/distributed-20261205 \
  --parent results/final/primary/final-placement-k151
python3 experiments/studies/distributed.py run \
  --directory results/final/orchestration/distributed-20261205
python3 experiments/studies/distributed.py status \
  --directory results/final/orchestration/distributed-20261205
```

`prepare` refuses running parent collectors and unverified restoration. Optional
`--cluster1 HOST HOST --cluster2 HOST HOST` selects different reservations.
`run --testbeds cluster1` runs/resumes one bed. Per-bed JSON status, controller
logs and hardware audits live beside campaign.json. Inner collector manifests
remain authoritative for sample acceptance and restoration.

```bash
python3 experiments/analysis/analyze_distributed.py \
  results/final/orchestration/distributed-20261205/campaign.json \
  --partial --output results/final/orchestration/distributed-20261205/analysis-interim-1
```

Use a fresh output directory each time. Omit `--partial` for completed shards.
The aggregator validates original raw results through the existing study loaders,
accepts only passed cases/attempts, rejects duplicate scientific sample IDs,
checks kernel consistency, preserves actual repetition counts (including five
in completed parent cases), and exports primary observations, within-block means,
within-bed contrasts, equally weighted contrast summaries and separate traces.
It never counts mirrored nested reports as additional samples, combines CPU
counters across duplicate per-core rows, pools absolute rates across machines,
or adds nested kernel callback times to application latency. Missing placement
cells and source manifests are explicit JSON artifacts. Interim isolation
coverage is described by per-shard status/source manifests.

Deployment and collection modify the reserved hosts. Security-update policies
remain enabled; new guests finish their configured security updates before reset
and kernel audit. Host kernel 6.8.0-149-generic and guest 6.8.0-151-generic are
required by this campaign. Drift stops a shard rather than silently changing its
cohort. Retain all campaign workspaces until final analysis is complete.
