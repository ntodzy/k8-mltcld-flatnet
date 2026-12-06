# Three-section paper evidence

The [proposed presentation outline](presentation-outline.md) stages the question,
methodology, experiments and takeaways as15 one-minute slides, each with on-slide
content, speaking notes and author-facing completeness markers. It is a prose
outline only; no slideshow was created. The outline predates the newly measured single-block native/macvtap results; use revised manuscript T27 for those values.

Start with the [draft manuscript](paper-draft.md), organized around the three
segments below. The local [Word draft](../results/previous/paper-revision-20261202/paper-draft.docx)
contains editable prose/tables and embedded figures. The
[data appendix](../results/previous/paper-evidence-20261201/paper-draft/data-appendix.md)
and [Word appendix](../results/previous/paper-evidence-20261201/paper-draft/data-appendix.docx)
contain 26 tables plus links to CSV and invocation-level data.

The selected measurements and analyses are organized in the local
[paper-evidence folder](../results/previous/paper-evidence-20261201/README.md).
This is a curated copy: original collections and their failure/retry history
remain intact. Raw measurements stay under ignored `results/`.

| Paper segment | Selected evidence |
|---|---|
| [1. Native-mode MTU overhead](../results/previous/paper-evidence-20261201/01-native-mtu/README.md) | `native` versus `direct-1450` from the monitored baseline rerun; native-only report, SVG/PNG chart, sample-level data and complete raw attempts |
| [2. VXLAN placement](../results/previous/paper-evidence-20261201/02-vxlan-placement/README.md) | Cilium `vxlan`, custom `vm-vxlan-1450`, and `host-vxlan-1450`, at matched inner/physical MTUs and baseline settings |
| [3. Hypervisor-architecture optimization](../results/previous/paper-evidence-20261201/03-hypervisor-optimizations/README.md) | Separate queue/affinity interventions and reversals, guest forwarding/physical idle controls, default-idle throughput validation, and final combined-package head-to-head |

Each subsection includes `selection.json` with the original cohort, complete
step record, selected successful attempt and copied location. Original raw
Cilium JSON, console logs, configuration, placement and guest/hypervisor
diagnostics are preserved. The bundle's `files.json` records original and copy
paths, sizes and matching SHA-256 digests; `provenance/` retains complete
original collection manifests and archived measurement source when available.

The narrative is **native reference → placement tradeoffs → targeted tuning →
combined-package validation**. Segment 2 includes custom guest VXLAN. The final
combined-package study in segment 3 compares Cilium/macvtap, Cilium/bridge and
host VXLAN; it does not include custom `vm-vxlan-1450`. Preserve that distinction.
Guest forwarding acts inside VMs, while affinity and idle policy act on physical
hosts. These are optimizations of the host-VXLAN architecture, not exclusively
hypervisor code changes.

Keep cohorts, forwarding profiles, policies, pairs and rebuilds distinct. Do
not pool earlier component measurements with the final three-rebuild study.
Smokes, profiles and instrumented traces are excluded from performance
observations; capture-validation artifacts retained inside final case copies
remain validation-only. The optimized tunnel-free native control is implemented
but unmeasured and contributes no performance data to this bundle.

## Recreate the selection

The [paper draft folder](../results/previous/paper-evidence-20261201/paper-draft/README.md)
adds copied paired tunnel/bypass studies, bridge/same-host/larger-MTU baselines,
forwarding traces, original idle screening and TC correctness evidence. Its
supporting evidence has a separate source selection and verified file inventory.
Diagnostic traces and correctness smokes remain separate from performance
estimates. The original three-section bundle remains intact.

Rebuild the prose/tables/Word documents and supporting evidence into a new
folder with `python3 experiments/paper/build_paper.py --output results/paper-draft-NEW`.
This refreshes marked table blocks in `docs/paper-draft.md` from saved measurements
and preserves prose outside those blocks. It performs no remote actions and
uses the Python standard library for Word output. The extra CPU-per-work table
is newly derived from existing invocations, with ratios computed before
within-boot averaging and equal weighting of rebuild means.

Run from the repository root. The exporter reads local results and never
connects to CloudLab. Existing output directories are rejected.

```bash
python3 experiments/paper/export_paper.py --dry-run
python3 experiments/paper/export_paper.py --output results/paper-evidence-NEW

# Optional native-only MTU chart; original cohort figures are copied regardless.
python3 experiments/paper/export_paper.py --output results/paper-evidence-WITH-PLOTS --plots
```

Plotting requires the [analysis environment](experiments/aggregation.md).
The exporter validates study acceptance, copies selected attempts, preserves
source records and verifies every copied file against its original. It keeps
raw observations/diagnostics rather than just the rounded paper values.
No benchmark or deployment is run by this process.
