"""Strict, standard-library evaluation of frozen predictions and ground truth.

No predictions are sent back into the labeler. Abstentions/errors remain visible
and count as missed positives in end-to-end recall, never as true negatives.
"""

import argparse
from collections import Counter, defaultdict
import json
import math
from pathlib import Path
import statistics

from identity_labeler.io import read_dataset

TASK_CLASSES = ('allow', 'disclosure_needed', 'needs_review')
DECISIONS = (*TASK_CLASSES, 'insufficient_data')


def read_predictions(path):
    records = {}
    for number, line in enumerate(Path(path).read_text(encoding='utf-8').splitlines(), 1):
        if not line.strip():
            continue
        record = json.loads(line)
        key = record['post_id']
        if key in records:
            raise ValueError(f'Duplicate prediction: {key} (line {number})')
        if record.get('status') not in {'ok', 'error', 'insufficient_data'}:
            raise ValueError(f'Unknown status for {key}')
        decision = record.get('decision')
        if record['status'] == 'ok' and decision not in TASK_CLASSES:
            raise ValueError(f'Invalid successful decision for {key}')
        if record['status'] == 'insufficient_data' and decision != 'insufficient_data':
            raise ValueError(f'Invalid abstention for {key}')
        if record['status'] == 'error' and decision is not None:
            raise ValueError(f'Errors must have null decisions: {key}')
        expected_labels = {'allow': [], 'disclosure_needed': ['disclosure-needed'],
                           'needs_review': ['potential-impersonation'], 'insufficient_data': []}
        if record['status'] == 'error':
            if record.get('labels') is not None:
                raise ValueError(f'Errors must have null labels: {key}')
        elif record.get('labels') != expected_labels[decision]:
            raise ValueError(f'Labels disagree with decision: {key}')
        latency = record.get('latency_ms', 0)
        network = record.get('network_requests', 0)
        if not isinstance(latency, (int, float)) or not math.isfinite(latency) or latency < 0:
            raise ValueError(f'Invalid latency for {key}')
        if type(network) is not int or network < 0:
            raise ValueError(f'Invalid request count for {key}')
        records[key] = record
    return records


def _ratio(numerator, denominator):
    return numerator / denominator if denominator else None


def summarize(rows, predictions):
    if not rows:
        raise ValueError('Selected dataset is empty')
    urls = [r['URL'] for r in rows]
    if len(set(urls)) != len(urls):
        raise ValueError('Duplicate ground-truth URL')
    missing = set(urls) - predictions.keys()
    if missing:
        raise ValueError(f'{len(missing)} selected inputs have no predictions')
    if any(r['gold_decision'] not in DECISIONS for r in rows):
        raise ValueError('Unknown gold decision')
    counts, by_type, mistakes = Counter(), defaultdict(lambda: [0, 0]), []
    correct = covered = covered_correct = errors = abstentions = 0
    for row in rows:
        record = predictions[row['URL']]
        actual = record['decision'] if record['status'] != 'error' else 'error'
        gold = row['gold_decision']
        counts[gold, actual] += 1
        ok = gold == actual
        correct += ok
        covered += record['status'] == 'ok'
        covered_correct += ok and record['status'] == 'ok'
        errors += record['status'] == 'error'
        abstentions += record['status'] == 'insufficient_data'
        stats = by_type[row['case_type']]
        stats[0] += ok
        stats[1] += 1
        if not ok:
            reasons = record.get('reasons', [])
            cause = ('candidate_matching' if 'no_index_candidate' in reasons else
                     'data_requirements' if record['status'] == 'insufficient_data' else
                     'disclosure' if actual == 'disclosure_needed' else 'policy_or_signals')
            mistakes.append({'URL': row['URL'], 'case_type': row['case_type'],
                             'expected': gold, 'predicted': actual, 'reasons': reasons,
                             'diagnostic_group': cause,
                             'policy_reason': row.get('policy_reason') or row.get('notes', '')})
    per_class = {}
    for label in TASK_CLASSES:
        tp = counts[label, label]
        fp = sum(n for (g, p), n in counts.items() if p == label and g != label)
        fn = sum(n for (g, p), n in counts.items() if g == label and p != label)
        per_class[label] = {'support': tp + fn, 'tp': tp, 'fp': fp, 'fn': fn,
                            'abstentions_or_errors': counts[label, 'insufficient_data'] + counts[label, 'error'],
                            'precision': _ratio(tp, tp + fp), 'recall': _ratio(tp, tp + fn),
                            'f1': _ratio(2 * tp, 2 * tp + fp + fn)}
    latencies = sorted(predictions[u].get('latency_ms', 0) for u in urls)
    p95 = latencies[max(0, (95 * len(latencies) + 99) // 100 - 1)]
    return {'total': len(rows), 'correct': correct, 'exact_accuracy': correct / len(rows),
            'covered': covered, 'coverage': covered / len(rows),
            'selective_accuracy': _ratio(covered_correct, covered),
            'errors': errors, 'abstentions': abstentions, 'per_class': per_class,
            'confusion': {g: {p: counts[g, p] for p in (*DECISIONS, 'error')} for g in DECISIONS},
            'by_case_type': {k: {'correct': n[0], 'total': n[1]} for k, n in sorted(by_type.items())},
            'latency_ms': {'mean': statistics.mean(latencies), 'median': statistics.median(latencies), 'p95': p95},
            'network_requests': sum(predictions[u].get('network_requests', 0) for u in urls),
            'mistakes': mistakes,
            'metric_policy': 'Exact accuracy includes all selected cases. Selective accuracy uses status=ok only. '
                             'Per-class recall includes abstentions/errors as missed positives; undefined metrics are null.'}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data', type=Path, default=Path('data.csv'))
    parser.add_argument('--predictions', type=Path, required=True)
    parser.add_argument('--split', default='test')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args(argv)
    rows = [r for r in read_dataset(args.data) if args.split == 'all' or r.get('split') == args.split]
    result = summarize(rows, read_predictions(args.predictions))
    encoded = json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + '\n'
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(encoded, encoding='utf-8')
    print(encoded)


if __name__ == '__main__':
    main()
