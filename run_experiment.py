"""Reproduce baseline-v1/current comparisons on identical, fingerprinted inputs.

Example:
    python3 run_experiment.py --output-dir experiments/results/benchmark
    python3 run_experiment.py --data calibration/cases.csv --split calibration --output-dir experiments/results/calibration

The current benchmark has informed development; it is not a fresh held-out test.
The reconstructed calibration list is pending comparison with the team's list.
"""

import argparse
import csv
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tempfile
import zipfile

from evaluate import read_predictions, summarize
from identity_labeler.io import read_dataset

ROOT = Path(__file__).resolve().parent


def fingerprint(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def extract_baseline(destination):
    saved = ROOT / 'experiments' / 'baseline_v1'
    manifest = json.loads((saved / 'manifest.json').read_text())
    with zipfile.ZipFile(saved / 'source.zip') as archive:
        expected = {name: sha for name, sha in manifest['files'].items() if name.endswith('.py')}
        if set(archive.namelist()) != set(expected):
            raise ValueError('Baseline archive file list differs from its manifest')
        for name, sha in expected.items():
            if Path(name).is_absolute() or '..' in Path(name).parts:
                raise ValueError('Invalid baseline member path')
            data = archive.read(name)
            if hashlib.sha256(data).hexdigest() != sha:
                raise ValueError(f'Baseline source hash mismatch: {name}')
            path = destination / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
    return manifest


def execute(code_dir, data, inputs, output):
    command = [sys.executable, str(code_dir / 'policy_proposal_labeler.py'),
               '--data', str(data), '--input-dir', str(inputs), '--output', str(output)]
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1')
    env.pop('PYTHONPATH', None)
    completed = subprocess.run(command, cwd=code_dir, capture_output=True, text=True, env=env)
    if completed.returncode not in {0, 1}:
        raise RuntimeError(f'Labeler failed: {completed.stderr.strip()}')
    return {'exit_code': completed.returncode, 'summary': json.loads(completed.stdout)}


def measure_memory(code_dir, data, inputs):
    # Separate process/pass: tracemalloc overhead cannot contaminate predictions'
    # latency measurements. Imports are excluded; parsing, inference and JSONL
    # serialization are included. This is Python-traced peak memory, not RSS.
    worker = '''
import sys, json, tracemalloc, tempfile
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from policy_proposal_labeler import AutomatedLabeler
from identity_labeler.io import read_dataset
from identity_labeler.runner import run_batch
tracemalloc.start()
labeler = AutomatedLabeler(None, sys.argv[3])
rows = read_dataset(sys.argv[2])
with tempfile.TemporaryDirectory() as tmp:
    run_batch(labeler, rows, Path(tmp) / 'memory.jsonl')
current, peak = tracemalloc.get_traced_memory()
print(json.dumps({'peak_python_traced_bytes': peak}))
'''
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1')
    env.pop('PYTHONPATH', None)
    completed = subprocess.run([sys.executable, '-c', worker, str(code_dir), str(data), str(inputs)],
                               cwd=code_dir, capture_output=True, text=True, check=True, env=env)
    return json.loads(completed.stdout)


def pct(value):
    return 'n/a' if value is None else f'{value:.1%}'


def write_report(result, out):
    b, c = result['baseline'], result['current']
    lines = ['# Baseline-v1 / policy-v2 comparison', '',
             result['evaluation_use'], '',
             f"Selected cases: {c['total']}; data SHA-256: `{result['manifest']['data_sha256']}`.", '',
             '| Metric | Baseline v1 | Current v2 |', '|---|---:|---:|',
             f"| Exact decisions | {b['correct']}/{b['total']} | {c['correct']}/{c['total']} |",
             f"| Exact accuracy | {pct(b['exact_accuracy'])} | {pct(c['exact_accuracy'])} |",
             f"| Coverage | {pct(b['coverage'])} | {pct(c['coverage'])} |",
             f"| Abstentions | {b['abstentions']} | {c['abstentions']} |",
             f"| Errors | {b['errors']} | {c['errors']} |"]
    for label in ('needs_review', 'disclosure_needed', 'allow'):
        for metric in ('precision', 'recall', 'f1'):
            lines.append(f"| {label}: {metric} | {pct(b['per_class'][label][metric])} | {pct(c['per_class'][label][metric])} |")
    lines += ['', '## Resource measurements', '',
              'Offline snapshots only. Latencies are one untraced pass after loading, including per-record '
              'explanation serialization; initialization and output-file writing are excluded. '
              'Memory uses a separate tracemalloc pass including input parsing, inference and output serialization, '
              'excluding imports. This is not process RSS or a live-API benchmark. Timing is descriptive, not a stable speed claim.', '',
              '| Measurement | Baseline v1 | Current v2 |', '|---|---:|---:|']
    for metric in ('mean', 'median', 'p95'):
        lines.append(f"| {metric} latency (ms) | {b['latency_ms'][metric]:.3f} | {c['latency_ms'][metric]:.3f} |")
    lines += [f"| Network requests | {b['network_requests']} | {c['network_requests']} |",
              f"| Peak Python-traced bytes | {b['memory']['peak_python_traced_bytes']} | {c['memory']['peak_python_traced_bytes']} |", '',
              '## Changed decisions', '', '| Case type | Gold | Baseline | Current | Effect |', '|---|---|---|---|---|']
    for change in result['changes']:
        lines.append('| ' + ' | '.join(str(change[k]).replace('|', '/') for k in
                                      ('case_type', 'gold', 'baseline', 'current', 'effect')) + ' |')
    lines += ['', '## Remaining mismatches', '']
    if not c['mistakes']:
        lines.append('None on this development benchmark. This does not establish generalization or production accuracy.')
    for mistake in c['mistakes']:
        lines += [f"- `{mistake['case_type']}`: gold `{mistake['expected']}`, predicted `{mistake['predicted']}`; "
                  f"reasons: {', '.join(mistake['reasons'])}. Input: `{mistake['URL']}`"]
    lines += ['', '## Interpretation and next steps', '',
              '- Calibration cases are development fixtures, not independent validation.',
              '- Synthetic benchmark precision reflects the designed class mix, not platform prevalence.',
              '- Gold annotations and source data are unchanged. Team annotation/adjudication evidence remains separate.',
              '- Full/partial disclosure priority is preserved. Contradictory disclosure/official claims need a separate policy decision.',
              '- Avatar and identity-history metadata are preserved, but no image/history detector is claimed.',
              '- Validate the candidate calibration list against the actual team-confirmed 20 cases.',
              '- Before deployment claims, obtain independently annotated, previously unused cases and language/role false-positive audits.', '',
              'Metric definitions: ' + c['metric_policy'], '']
    (out / 'comparison.md').write_text('\n'.join(lines), encoding='utf-8')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--data', type=Path, default=ROOT / 'data.csv')
    parser.add_argument('--input-dir', type=Path, default=ROOT / 'config')
    parser.add_argument('--split', default='test')
    parser.add_argument('--output-dir', type=Path, default=ROOT / 'experiments/results/benchmark')
    args = parser.parse_args(argv)
    args.data, args.input_dir, out = args.data.resolve(), args.input_dir.resolve(), args.output_dir.resolve()
    if not (args.input_dir / 'snapshots.json').exists():
        parser.error('Comparison requires offline snapshots for reproducible identical inputs')
    rows = [r for r in read_dataset(args.data) if args.split == 'all' or r.get('split') == args.split]
    if not rows:
        parser.error('Selected split is empty')
    # Original outputs remain untouched; each experiment has a dedicated directory.
    if out.exists() and any(out.iterdir()):
        parser.error('Output directory is nonempty; choose a new directory to preserve prior evidence')
    out.mkdir(parents=True, exist_ok=True)
    source_paths = [ROOT / 'policy_proposal_labeler.py', *sorted((ROOT / 'identity_labeler').glob('*.py')),
                    Path(__file__), ROOT / 'evaluate.py']
    before = {str(p.relative_to(ROOT)): fingerprint(p) for p in source_paths}
    manifest = {'started_at_utc': datetime.now(timezone.utc).isoformat(),
                'data_file': str(args.data), 'data_sha256': fingerprint(args.data),
                'split': args.split, 'selected_urls_sha256': hashlib.sha256('\n'.join(r['URL'] for r in rows).encode()).hexdigest(),
                'inputs': {p.name: fingerprint(p) for p in (args.input_dir / 'snapshots.json', args.input_dir / 'protected_identities.json')},
                'current_source': before, 'python': sys.version, 'platform': platform.platform(),
                'machine': platform.machine(), 'processor': platform.processor(), 'mode': 'offline'}
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        frozen = tmp / 'baseline'
        frozen_manifest = extract_baseline(frozen)
        manifest['baseline_archive_sha256'] = fingerprint(ROOT / 'experiments/baseline_v1/source.zip')
        manifest['baseline_source'] = {k: v for k, v in frozen_manifest['files'].items() if k.endswith('.py')}
        data = tmp / 'selected.csv'
        with data.open('w', encoding='utf-8', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        results, predictions = {}, {}
        for label, code_dir in (('baseline', frozen), ('current', ROOT)):
            path = out / f'{label}.jsonl'
            run = execute(code_dir, data, args.input_dir, path)
            predictions[label] = read_predictions(path)
            if set(predictions[label]) != {r['URL'] for r in rows}:
                raise ValueError('Prediction URLs differ from selected inputs')
            results[label] = summarize(rows, predictions[label])
            results[label]['run'] = run
            results[label]['memory'] = measure_memory(code_dir, data, args.input_dir)
    # Fail if inputs or implementation changed during the paired experiment.
    if before != {str(p.relative_to(ROOT)): fingerprint(p) for p in source_paths}:
        raise RuntimeError('Source changed during experiment; discard this run')
    if manifest['data_sha256'] != fingerprint(args.data) or manifest['inputs'] != {
            p.name: fingerprint(p) for p in (args.input_dir / 'snapshots.json', args.input_dir / 'protected_identities.json')}:
        raise RuntimeError('Inputs changed during experiment; discard this run')
    changes = []
    case_rows = []
    for row in rows:
        b, c = (predictions[k][row['URL']] for k in ('baseline', 'current'))
        bg, cg = b['decision'] == row['gold_decision'], c['decision'] == row['gold_decision']
        effect = 'improved' if cg and not bg else 'regressed' if bg and not cg else 'changed_error'
        item = {'case_id': row.get('case_id', ''), 'URL': row['URL'], 'case_type': row['case_type'],
                'gold': row['gold_decision'], 'baseline': b['decision'], 'current': c['decision'],
                'baseline_status': b['status'], 'current_status': c['status'],
                'effect': effect if b['decision'] != c['decision'] else 'unchanged',
                'current_reasons': ';'.join(c.get('reasons', [])),
                'approval_status': row.get('approval_status', 'original-generated-gold; human-adjudication-not-verified')}
        case_rows.append(item)
        if b['decision'] != c['decision']:
            changes.append(item)
    manifest['completed_at_utc'] = datetime.now(timezone.utc).isoformat()
    result = {**results, 'changes': changes, 'manifest': manifest,
              'evaluation_use': 'Development comparison only. The original benchmark has been inspected and used for improvements. '
                                'Candidate calibration cases are reconstructed from existing gold; team-list matching is pending.'}
    (out / 'comparison.json').write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf-8')
    (out / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
    with (out / 'case_results.csv').open('w', encoding='utf-8', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(case_rows[0]))
        writer.writeheader()
        writer.writerows(case_rows)
    write_report(result, out)
    print(json.dumps({'output_dir': str(out), 'cases': len(rows),
                      'baseline_correct': results['baseline']['correct'], 'current_correct': results['current']['correct'],
                      'improvements': sum(c['effect'] == 'improved' for c in changes),
                      'regressions': sum(c['effect'] == 'regressed' for c in changes)}, indent=2))


if __name__ == '__main__':
    main()
