"""Paired, offline Person 2 experiments; original benchmark and gold stay unchanged."""
import argparse
from collections import Counter
import json
from pathlib import Path
import platform
import sys
import tempfile
import time
import tracemalloc

from evaluate import read_predictions, summarize
from identity_labeler.advanced import AdvancedDetector
from identity_labeler.engine import PolicyEngine
from identity_labeler.io import read_dataset
from identity_labeler.models import Post
from identity_labeler.runner import run_batch
from identity_labeler.signals import BaselineDetector
from policy_proposal_labeler import AutomatedLabeler
from run_experiment import extract_baseline, execute, fingerprint

ROOT = Path(__file__).resolve().parent
VARIANTS = {'v2': None, 'advanced': {}, 'without_image': {'image': False},
            'without_post_context': {'post_context': False}, 'without_history': {'history': False}}


def make_labeler(options):
    labeler = AutomatedLabeler(None, ROOT / 'config')
    if options is not None:
        labeler.engine.detectors += (AdvancedDetector(**options),)
    return labeler


def signal_counts(records):
    return dict(sorted(Counter(s['code'] for record in records.values()
                               for pair in record['pairs'] for s in pair['signals']).items()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args()
    out = args.output_dir.resolve()
    if out.exists() and any(out.iterdir()):
        parser.error('Use a fresh output directory to preserve evidence.')
    out.mkdir(parents=True, exist_ok=True)
    rows = read_dataset(ROOT / 'data.csv')
    selected = [r for r in rows if r['split'] == 'test']
    source = [ROOT / 'policy_proposal_labeler.py', ROOT / 'evaluate.py',
              ROOT / 'run_experiment.py', Path(__file__), ROOT / 'tests/test_advanced.py',
              *sorted((ROOT / 'identity_labeler').glob('*.py'))]
    inputs = [ROOT / 'data.csv', ROOT / 'config/snapshots.json', ROOT / 'config/protected_identities.json',
              ROOT / 'experiments/baseline_v1/source.zip']
    paths = [*source, *inputs]
    hashes = {str(p.relative_to(ROOT)): fingerprint(p) for p in paths}
    result = {'scope': 'Inspected synthetic development benchmark; authored regressions are not independent validation.',
              'python': sys.version, 'platform': platform.platform(), 'sha256': hashes,
              'benchmark': {}, 'authored_regressions': {}}
    # Original v1 is executed from the verified source archive, not reconstructed.
    with tempfile.TemporaryDirectory() as tmp:
        frozen = Path(tmp) / 'v1'
        extract_baseline(frozen)
        execute(frozen, ROOT / 'data.csv', ROOT / 'config', out / 'v1.jsonl')
    v1 = read_predictions(out / 'v1.jsonl')
    result['benchmark']['v1'] = summarize(selected, v1)
    # Preserve all 172 predictions; score only the same 156 selected rows.
    for name, options in VARIANTS.items():
        labeler = make_labeler(options)
        run_batch(labeler, rows, out / f'{name}.jsonl')
        records = read_predictions(out / f'{name}.jsonl')
        metrics = summarize(selected, records)
        metrics['pair_signal_counts'] = signal_counts({r['URL']: records[r['URL']] for r in selected})
        result['benchmark'][name] = metrics
    baseline = read_predictions(out / 'v2.jsonl')
    advanced = read_predictions(out / 'advanced.jsonl')
    result['decision_changes_v2_to_advanced'] = [
        {'url': r['URL'], 'gold': r['gold_decision'], 'v2': baseline[r['URL']]['decision'],
         'advanced': advanced[r['URL']]['decision']}
        for r in selected if baseline[r['URL']]['decision'] != advanced[r['URL']]['decision']]
    # Repeat latency separately; avoid tracemalloc in timed runs.
    for name in ('v2', 'advanced'):
        times = []
        for _ in range(3):
            labeler = make_labeler(VARIANTS[name])
            start = time.perf_counter()
            for row in selected:
                labeler.explain_post(row['URL']).to_dict()
            times.append((time.perf_counter() - start) * 1000 / len(selected))
        tracemalloc.start()
        labeler = make_labeler(VARIANTS[name])
        with tempfile.TemporaryDirectory() as tmp:
            run_batch(labeler, selected, Path(tmp) / 'trace.jsonl')
        _, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        result['benchmark'][name]['repeated_mean_ms_per_post'] = times
        result['benchmark'][name]['peak_python_traced_bytes'] = peak
    # Import authored tests only here, not in any detector or live code path.
    sys.path.insert(0, str(ROOT / 'tests'))
    from test_advanced import REFERENCE, scenarios
    for name, options in VARIANTS.items():
        detectors = [BaselineDetector()]
        if options is not None:
            detectors.append(AdvancedDetector(**options))
        engine = PolicyEngine([REFERENCE], detectors)
        details = []
        for case, author, text, gold in scenarios():
            prediction = engine.evaluate(Post(case, text, author))
            details.append({'case': case, 'gold': gold, 'predicted': prediction.decision,
                            'signals': sorted({s.code for p in prediction.pairs for s in p.signals})})
        result['authored_regressions'][name] = {'correct': sum(d['gold'] == d['predicted'] for d in details),
                                                 'total': len(details), 'cases': details}
    if any(fingerprint(p) != hashes[str(p.relative_to(ROOT))] for p in paths):
        raise RuntimeError('Inputs or source changed during experiment.')
    (out / 'results.json').write_text(json.dumps(result, indent=2, allow_nan=False) + '\n')
    for name, metrics in result['benchmark'].items():
        print(f"{name}: {metrics['correct']}/{metrics['total']}; review recall {metrics['per_class']['needs_review']['recall']:.1%}; errors {metrics['errors']}")
    for name, metrics in result['authored_regressions'].items():
        print(f"Authored {name}: {metrics['correct']}/{metrics['total']}")
    print(f"Evidence saved to {out}")


if __name__ == '__main__':
    main()
