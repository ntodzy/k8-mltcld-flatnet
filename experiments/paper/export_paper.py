#!/usr/bin/env python3
"""Package the paper's existing evidence into three sections; no remote actions."""

# Allow grouped scripts to be invoked directly as well as with python -m.
import sys as _sys
from pathlib import Path as _Path
if __package__ in (None, ""):
    _sys.path.insert(0, str(_Path(__file__).resolve().parents[2]))
import argparse
import csv
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'experiments'))
from experiments.analysis import aggregate as aggregate
from experiments.shared.common import save_json

STUDIES = {
    'baseline': 'previous/extended-study-20261125T042706Z',
    'latency': 'previous/host-latency-20261125T183320.140179Z',
    'throughput': 'previous/host-followup-workflow-20261125T194314.961685Z/throughput',
    'combined': 'previous/vxlan-head-to-head-20261127T204024.237020Z',
}


def selected_step(state, name):
    step = next(s for s in state['plan'] if s['name'] == name)
    if step['status'] != 'passed' or not step['attempts'] or step['attempts'][-1]['status'] != 'passed':
        raise ValueError('Only final successful attempts may be selected: '+name)
    attempt = Path(step['attempts'][-1]['directory'])
    if attempt.is_absolute() or len(attempt.parts) != 1 or attempt.name in ('.', '..'):
        raise ValueError('Unsafe attempt directory')
    if step.get('profile') is True or step.get('trace') or 'instrumented' in name:
        raise ValueError('Instrumented performance is excluded: '+name)
    return step


def design(states):
    def named(key, names):
        return [(key, selected_step(states[key], n)) for n in names]
    def ordinary(key):
        return [(key, selected_step(states[key], s['name'])) for s in states[key]['plan']
                if s.get('kind') == 'measurement' and not s.get('profile') and not s.get('trace')
                and 'instrumented' not in s['name']]
    return [
        dict(path='01-native-mtu', title='1. MTU overhead in native routing',
             selection=named('baseline', ['native-baseline', 'direct-1450-baseline']),
             controls=named('baseline', ['setup-native', 'setup-direct-1450']),
             charts=[],
             text='Compare native (Pod MTU 1500) with direct-1450 (Pod MTU 1450). Both use direct/macvtap, '
                  'guest/physical MTU 1500 and no VXLAN. These are unchanged-settings, five-sample baseline measurements. '
                  'Four-stream application throughput was 8.858 versus 8.312 Gb/s (about 6.2% lower at MTU 1450). '
                  'The latency samples vary substantially; avoid a precise latency claim from this sequence. '
                  'These are observed no-tunnel references, not optimized ceilings. '
                  'Do not substitute bridge-1450: it also changes the attachment.'),
        dict(path='02-vxlan-placement', title='2. Cilium versus custom guest versus hypervisor VXLAN',
             selection=named('baseline', ['vxlan-baseline', 'vm-vxlan-1450-baseline', 'host-1450-final-baseline']),
             controls=named('baseline', ['setup-vxlan', 'setup-vm-vxlan-1450', 'restore-host-1450']),
             charts=[('baseline', 'analysis/matched-vxlan', 'original-analysis')],
             text='Use the A2 monitored rerun: vxlan, vm-vxlan-1450 and host-vxlan-1450, each with '
                  'Pod/inner MTU 1450 and physical MTU 1500. All retain baseline forwarding, one queue, '
                  'broad vhost masks and default idle policy. Five observations per workload are repetitions '
                  'within each configuration, not independent rebuilds. Guest VXLAN here means the custom '
                  'Linux per-VM tunnel; Cilium is a separate row. Host placement improves single-stream '
                  'throughput but has lower four-stream throughput than custom guest VXLAN and higher '
                  'mean latency. Attachment and forwarding paths differ; this is not isolated encapsulation cost.'),
        dict(path='03-hypervisor-optimizations/01-queues-and-affinity', title='3a. Queue parallelism and vhost affinity',
             selection=named('baseline', ['host-1450-baseline', 'host-1450-two-queues', 'host-1450-restored',
                 'host-1450-two-queues-repeat', 'host-1450-pinned', 'host-1450-unpinned',
                 'vxlan-one-queue-control', 'vxlan-two-queue-control', 'vxlan-restored-queue-control',
                 'vm-vxlan-1450-one-queue-control', 'vm-vxlan-1450-two-queue-control',
                 'vm-vxlan-1450-restored-queue-control']),
             controls=named('baseline', ['enable-two-queues', 'restore-one-queue', 'enable-final-two-queues',
                 'pin-vhost-cores', 'restore-vhost-affinity', 'restore-final-queues',
                 'vxlan-enable-two-queues', 'vxlan-restore-one-queue',
                 'vm-vxlan-1450-enable-two-queues', 'vm-vxlan-1450-restore-one-queue']),
             charts=[('baseline', 'analysis/'+n, n) for n in
                     ('queue-control', 'affinity-control', 'cilium-queue-control', 'vm-queue-control')],
             text='Retain each intervention and its reversal. Host queues: 4.013 → 5.601 → 3.854 Gb/s. '
                  'A separate two-queue affinity block: 5.664 → 6.427 → 5.665 Gb/s. '
                  'Guest and Cilium queue controls are supporting comparisons; only host VXLAN received '
                  'the affinity intervention. These use the older guest-forwarding profile at default idle. '
                  'Do not describe 6.427 Gb/s as the later combined BPF/idle package or an equal-tuning '
                  'host-versus-custom-guest ranking. Separate controls have different sample counts. '
                  'No matching latency observations accompanied these queue/affinity interventions.'),
        dict(path='03-hypervisor-optimizations/02-forwarding-and-idle', title='3b. Guest forwarding and physical-host idle policy',
             selection=ordinary('latency'),
             controls=[('latency', selected_step(states['latency'], s['name'])) for s in states['latency']['plan']
                       if s.get('kind') == 'setup'],
             charts=[('latency', 'analysis', 'original-analysis')],
             text='Keep B2 default-idle forwarding results and C paired default/10µs idle controls distinct. '
                  'The guest forwarding optimization runs inside Kubernetes VMs while the physical host '
                  'retains its Linux bridge/VXLAN path. The matched host legacy/BPF profiles share '
                  'kube-proxy replacement and BPF masquerading prerequisites. The idle intervention is '
                  'applied to both physical hypervisors; pair only the same mode/workload/pair number. '
                  'Guest VXLAN and Cilium references are retained as controls. Instrumented traces are excluded. '
                  'These are latency measurements; they do not establish idle-tuned throughput or power savings.'),
        dict(path='03-hypervisor-optimizations/03-forwarding-throughput', title='3c. Forwarding-profile throughput validation',
             selection=ordinary('throughput'),
             controls=[('throughput', selected_step(states['throughput'], s['name'])) for s in states['throughput']['plan']
                       if s.get('kind') == 'setup'], charts=[],
             text='Five single-stream and five four-stream runs each for host BPF forwarding, custom guest '
                  'BPF forwarding and the original Cilium reference. These use default idle, one queue '
                  'and broad vhost masks. They check throughput tradeoffs of the forwarding configurations; '
                  'they must not be combined with the roughly 400µs idle-constrained latency as one measured '
                  'configuration. There is no fresh prerequisite-matched legacy throughput control.'),
        dict(path='03-hypervisor-optimizations/04-combined-package', title='3d. Final combined-package validation',
             selection=[('combined', selected_step(states['combined'], s['name'])) for s in states['combined']['plan']],
             controls=[], charts=[('combined', 'analysis-primary', 'original-analysis')],
             text='Final November 27–28 study: three architectures × baseline/optimized × three independent '
                  'rebuild blocks × five repetitions × three workloads = 270 ordinary invocations. '
                  'Architectures are Cilium/macvtap, Cilium/bridge and host VXLAN. The package combines '
                  'supported BPF guest services/forwarding, two queues, NUMA-aware vhost pinning and 10µs '
                  'physical-host idle QoS. It excludes the custom host TC shortcut and retains kernel VXLAN. '
                  'This study does NOT include custom vm-vxlan-1450 or fully optimized tunnel-free native routing. '
                  'Average repetitions within each boot, then weight rebuild means equally. '
                  'Full case copies retain path-validation captures as validation-only evidence; those '
                  'capture benchmarks are excluded from performance estimates.'),
    ]


class Export:
    def __init__(self, output):
        self.output = output
        self.files = []
        self.copied = {}

    def copy(self, source, target):
        if source.is_symlink():
            raise ValueError('Refusing a symlink in evidence: '+str(source))
        if source.is_dir():
            target.mkdir(parents=True, exist_ok=True)
            for path in sorted(source.iterdir()):
                self.copy(path, target/path.name)
            return
        target.parent.mkdir(parents=True, exist_ok=True)
        before = source.stat()
        shutil.copy2(source, target)
        with source.open('rb') as stream:
            digest = hashlib.file_digest(stream, 'sha256').hexdigest()
        with target.open('rb') as stream:
            actual = hashlib.file_digest(stream, 'sha256').hexdigest()
        after = source.stat()
        if digest != actual or (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
            raise ValueError('Source changed or copy failed verification: '+str(source))
        self.files.append(dict(source=str(source.relative_to(ROOT)), copy=str(target.relative_to(self.output)),
                               bytes=after.st_size, sha256=digest))

    def attempt(self, key, step, group):
        source = ROOT/'results'/STUDIES[key]/step['attempts'][-1]['directory']
        if source not in self.copied:
            dest = self.output/group/'measurements'/key/source.name
            self.copy(source, dest)
            self.copied[source] = dest
        return source, self.copied[source]


def write_csv(path, rows):
    fields = list(dict.fromkeys(k for r in rows for k in r))
    with path.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def native_analysis(output, plots=False):
    """Summarize only the two no-tunnel native MTU measurements."""
    directory = output/'01-native-mtu'
    rows = list(csv.DictReader((directory/'performance-observations.csv').open()))
    for row in rows:
        row['value'] = float(row['value'])
    stats = aggregate.aggregate(rows)
    dest = directory/'analysis'
    dest.mkdir(exist_ok=True)
    write_csv(dest/'native-performance.csv', stats)
    metrics = [('TCP_RR', 'mean', 1, 'Mean RR (µs)'), ('TCP_RR', 'p99', 1, 'P99 RR (µs)'),
               ('TCP_STREAM', 'throughput', .001, 'Single stream (Gb/s)'),
               ('TCP_STREAM_MULTI', 'throughput', .001, 'Four streams (Gb/s)')]
    modes = ('native', 'direct-1450')
    def entry(mode, test, metric):
        return next(r for r in stats if r['mode'] == mode and r['test'] == test and r['metric'] == metric)
    lines = ['# Native-mode MTU comparison', '',
             'Five 30-second observations per workload/configuration; one collection sequence, '
             'not independent randomized rebuilds. Values are mean ± sample SD. '
             'Both cases have guest/physical MTU 1500 and no tunnel; Pod MTU is 1500 versus 1450.', '',
             '| Mode | Mean RR µs | P99 RR µs | Single Gb/s | Four Gb/s |',
             '|---|---:|---:|---:|---:|']
    for mode in modes:
        cells = []
        for test, metric, scale, _ in metrics:
            r = entry(mode, test, metric)
            cells.append(f'{r["mean"]*scale:.3f} ± {r["stdev"]*scale:.3f}')
        lines.append('| '+mode+' | '+' | '.join(cells)+' |')
    before = entry('native', 'TCP_STREAM_MULTI', 'throughput')['mean']
    after = entry('direct-1450', 'TCP_STREAM_MULTI', 'throughput')['mean']
    lines.extend(['', f'Four-stream throughput changed by {100*(after/before-1):+.2f}% at Pod MTU 1450. '
                  'Latency varied substantially; do not interpret these point means as a precise MTU latency effect. '
                  'These baseline observations are not a fully optimized native ceiling.', '',
                  '[Performance statistics](native-performance.csv) · '
                  '[Individual observations](../performance-observations.csv) · '
                  '[Exact selected sources](../selection.json)'])
    if plots:
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        fig, axes = plt.subplots(2, 2, figsize=(10, 7))
        for ax, (test, metric, scale, title) in zip(axes.flat, metrics):
            for x, mode in enumerate(modes):
                r = entry(mode, test, metric)
                values = [v['value']*scale for v in rows if v['mode'] == mode and v['test'] == test and v['metric'] == metric]
                ax.scatter([x]*len(values), values, alpha=.6, s=22, color='#147d92')
                ax.errorbar(x, r['mean']*scale, yerr=r['stdev']*scale, fmt='s', color='#333333', capsize=5)
            ax.set_xticks(range(2), ['Pod MTU 1500', 'Pod MTU 1450'])
            ax.set_title(title)
            ax.set_ylim(bottom=0)
            ax.grid(axis='y', alpha=.2)
        fig.suptitle('Native routing: MTU control\nPoints: five invocations; squares/error bars: mean ± sample SD')
        fig.tight_layout()
        for extension in ('svg', 'png'):
            fig.savefig(dest/('native-mtu.'+extension), dpi=160)
        plt.close(fig)
        lines.extend(['', '![Native MTU control](native-mtu.svg)'])
    (dest/'report.md').write_text('\n'.join(lines)+'\n')


def run(output, states, groups, plots=False):
    # Use the study-specific acceptance rules before copying any evidence.
    from experiments.analysis.analyze_head_to_head import load as load_combined
    from experiments.analysis.analyze_host_latency import load as load_latency
    combined_state, combined_rows = load_combined(ROOT/'results'/STUDIES['combined'])
    if combined_state.get('smoke') or combined_state.get('quality') != 'primary' or len(combined_rows) != 270:
        raise ValueError('Expected the completed 270-invocation primary head-to-head')
    for key in ('latency', 'throughput'):
        load_latency(ROOT/'results'/STUDIES[key])
    output.mkdir(parents=True, exist_ok=False)
    exporter = Export(output)
    exporter.copy(Path(__file__).resolve(), output/'provenance'/'export_paper.py')
    manifest = dict(status='building', created_utc=datetime.now(timezone.utc).isoformat(),
                    purpose='Three-section paper evidence; selected copies of existing measurements',
                    no_remote_operations=True, groups=[], cohorts=STUDIES)
    save_json(output/'bundle.json', manifest)
    for key, path in STUDIES.items():
        source = ROOT/'results'/path
        dest = output/'provenance'/key
        exporter.copy(source/'collection.json', dest/'original-collection.json')
        for name in ('source', 'source-revision-1', 'source-revision-2', 'final-state-audit.json'):
            if (source/name).exists():
                exporter.copy(source/name, dest/name)
    for group in groups:
        print('Packaging '+group['path'], flush=True)
        dest = output/group['path']
        dest.mkdir(parents=True, exist_ok=True)
        selection, observations = [], []
        for role in ('selection', 'controls'):
            for key, step in group[role]:
                source, copied = exporter.attempt(key, step, group['path'])
                record = dict(cohort=key, role='performance' if role == 'selection' else 'configuration-audit',
                              step=step, original=str(source.relative_to(ROOT)),
                              copy=str(copied.relative_to(output)))
                selection.append(record)
                if role == 'selection' and key != 'combined':
                    info, rows, warnings = aggregate.load_attempt(source/'measurement')
                    if info['metadata'].get('profile') or info['metadata'].get('instrumented'):
                        raise ValueError('Instrumented measurement cannot enter performance selection')
                    for row in rows:
                        if row['domain'] != 'performance':
                            continue
                        observations.append({**row, 'cohort':key, 'step':step['name'],
                            'pair':step.get('pair'), 'cpu_latency_us':step.get('cpu_latency_us'),
                            'bundle_attempt':record['copy']})
        save_json(dest/'selection.json', selection)
        if observations:
            write_csv(dest/'performance-observations.csv', observations)
            write_csv(dest/'performance-summary.csv', aggregate.aggregate(observations))
        for key, relative, target in group['charts']:
            exporter.copy(ROOT/'results'/STUDIES[key]/relative, dest/target)
        if group['path'].endswith('04-combined-package'):
            exporter.copy(ROOT/'results'/STUDIES['combined']/'supervision', dest/'validation-and-restoration')
        if group['path'].endswith('03-forwarding-throughput'):
            figures = ROOT/'results'/Path(STUDIES['throughput']).parent/'paper-analysis-complete'
            for extension in ('svg', 'png'):
                exporter.copy(figures/('D-throughput.'+extension), dest/'figures'/('throughput.'+extension))
        links = '\n'.join('- ['+r['step']['name']+']('+os.path.relpath(output/r['copy'], dest)+') — '+r['role']
                          for r in selection)
        text = '# '+group['title']+'\n\n'+group['text']+'\n\n'
        text += 'See `selection.json` for exact original cohort, step, selected successful attempt, pair/policy and copy location. '
        text += 'Raw Cilium JSON, console output, parameters, routes, placement and diagnostics are retained in the attempt copies. '
        text += 'Use canonical diagnostic phase reports once; top-level mirrored reports are not additional samples.\n\n'
        if observations:
            text += '[Performance observations](performance-observations.csv) · [Per-attempt summary](performance-summary.csv)\n\n'
        for _, _, target in group['charts']:
            report = 'report.md' if (dest/target/'report.md').exists() else 'summary.md'
            text += '['+target+']('+target+'/'+report+')\n\n'
        if group['path'].endswith('03-forwarding-throughput'):
            text += '![Default-idle forwarding throughput](figures/throughput.svg)\n\n'
        text += '## Selected attempts and audits\n\n'+links+'\n'
        (dest/'README.md').write_text(text)
        manifest['groups'].append(dict(path=group['path'], performance_attempts=len(group['selection']),
                                       audit_attempts=len(group['controls']), observations=len(observations)))
        save_json(output/'bundle.json', manifest)
    exporter.copy(ROOT/'report.md', output/'context'/'report-original.md')
    for name in ('experiment-impact-report.md', 'vxlan-head-to-head-impact-report.md', 'results-guide.md'):
        exporter.copy(ROOT/'docs'/name, output/'context'/name)
    native_analysis(output, plots=plots)
    native_index = output/'01-native-mtu/README.md'
    with native_index.open('a') as stream:
        stream.write('\n[Native-only MTU report](analysis/report.md)\n')
    save_json(output/'files.json', exporter.files)
    manifest.update(status='passed', copied_files=len(exporter.files), copied_bytes=sum(f['bytes'] for f in exporter.files),
                    original_sources_preserved=True, verification='SHA-256 of every original file and copied file matched')
    save_json(output/'bundle.json', manifest)
    (output/'03-hypervisor-optimizations/README.md').write_text('''# 3. Optimizing the hypervisor VXLAN architecture

Read the subfolders in order. Guest forwarding changes happen inside VMs; queues
span the guest/backend interface; affinity and idle QoS act on physical hosts.
These are distinct interventions, not all hypervisor-only code changes.

1. [Queue and affinity interventions, controls and reversals](01-queues-and-affinity/README.md)
2. [Guest BPF forwarding and paired physical-host idle policy](02-forwarding-and-idle/README.md)
3. [Default-idle forwarding-profile throughput validation](03-forwarding-throughput/README.md)
4. [Final combined-package study across independent rebuilds](04-combined-package/README.md)

Keep these cohorts separate. The final study compares host VXLAN against Cilium
VXLAN, not the custom per-VM VXLAN mode. The raw hypervisor TC shortcut's short
smokes/traces did not establish a meaningful speedup and are not primary evidence
in this bundle. No experiment used a DPDK/AF_XDP kernel-bypass datapath.
''')
    (output/'README.md').write_text('''# Selected paper experiments and measurements

1. [MTU overhead in native routing](01-native-mtu/README.md)
2. [VXLAN: Cilium versus custom guest versus hypervisor](02-vxlan-placement/README.md)
3. [Further optimizations of the hypervisor VXLAN architecture](03-hypervisor-optimizations/README.md)

This is a curated copy of existing successful measurements, not a new collection.
Original result directories remain intact. Each section includes selected raw
attempts and a selection manifest; baseline/component sections also include
performance observations and per-attempt summaries. Original figures and analysis
are retained where their cohort matches the section. Section 1's regenerated
report contains only the two native-mode attempts.

`bundle.json` lists cohorts and counts. `files.json` records the original path,
copy path, byte size and SHA-256 of every copied file. `provenance/` retains full
original collection manifests (including excluded failure history) and archived
measurement source when available. These full manifests are context, not a claim
that every original step was selected. `context/` holds original report snapshots;
their original relative links/source paths are historical and may point outside
this bundle. Use the numbered section indexes for links to the selected copies.

Selection rules: successful final attempts only; retain phase/sample, pair,
policy and rebuild identity; never count mirrored reports twice. Profiles,
smokes and instrumented traces are excluded from performance observations.
The final combined-package case copies retain capture-validation artifacts,
which remain separate from the 270 ordinary workload invocations.

Do not pool older component studies with the final three-rebuild study. The
three-mode placement comparison includes custom vm-vxlan-1450; the final study
does not. Native at full optimization is implemented but UNMEASURED and has no
performance observations here. No live SSH, setup, reset or benchmark was run.

Measurements remain under ignored `results/` and must not be committed. This
bundle contains deployment details and raw diagnostics; it is local paper
working material, not a prepared public-data release.
''')
    print('Verified bundle: '+str(output), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--dry-run', action='store_true')
    parser.add_argument('--plots', action='store_true', help='Also generate the native-only MTU chart (requires Matplotlib)')
    args = parser.parse_args()
    states = {key:json.loads((ROOT/'results'/value/'collection.json').read_text()) for key,value in STUDIES.items()}
    if any(s['status'] != 'passed' for s in states.values()):
        raise ValueError('All selected source collections must be complete and successful')
    groups = design(states)
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    output = (args.output or ROOT/'results'/('paper-evidence-'+stamp)).resolve()
    if output.exists():
        raise ValueError('Output must be new')
    if not output.is_relative_to(ROOT/'results'):
        raise ValueError('Keep measurement exports under ignored results/')
    for path in STUDIES.values():
        if output.is_relative_to(ROOT/'results'/path):
            raise ValueError('Do not put an export inside an original study')
    if args.dry_run:
        print(json.dumps(dict(output=str(output), groups=[dict(path=g['path'],
            performance_steps=[s['name'] for _,s in g['selection']], audit_steps=[s['name'] for _,s in g['controls']])
            for g in groups]), indent=2))
        return
    if args.plots:
        import matplotlib.pyplot  # Verify plotting dependencies before copying.
    run(output, states, groups, plots=args.plots)


if __name__ == '__main__':
    main()
