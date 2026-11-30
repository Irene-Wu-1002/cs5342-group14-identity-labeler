"""Check paired deltas, dataset boundaries, and honest historical imports."""

import contextlib
import copy
import io
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest

from track_iterations import ROOT, compare_versions, dataset_signature, record


class IterationTests(unittest.TestCase):
    def test_equal_accuracy_can_hide_both_improvement_and_regression(self):
        rows = [{'URL': 'a', 'gold_decision': 'allow', 'case_type': 'negative'},
                {'URL': 'b', 'gold_decision': 'needs_review', 'case_type': 'positive'}]
        def pred(decision):
            return {'decision': decision, 'status': 'ok', 'labels': [], 'reasons': []}
        before = {'a': pred('allow'), 'b': pred('allow')}
        after = {'a': pred('needs_review'), 'b': pred('needs_review')}
        metrics = {'exact_accuracy': .5, 'per_class': {'needs_review': {'precision': .5, 'recall': .5, 'f1': .5}}}
        previous = {'version': 0, 'evaluation_signature': {'data': 'same'}, 'metrics': metrics}
        current = {**previous, 'version': 1, 'rows': rows}
        delta, changes = compare_versions(previous, current, before, after)
        self.assertEqual(delta['accuracy_delta_pp'], 0)
        self.assertEqual(delta['improved'], 1)
        self.assertEqual(delta['regressed'], 1)
        self.assertEqual(len(changes), 2)

    def test_changed_gold_or_inputs_are_not_a_direct_gain(self):
        rows = [{'URL': 'a', 'gold_decision': 'allow', 'case_type': 'negative'}]
        changed = copy.deepcopy(rows)
        changed[0]['gold_decision'] = 'needs_review'
        self.assertNotEqual(dataset_signature(rows), dataset_signature(changed))
        self.assertEqual(dataset_signature(rows), dataset_signature(list(reversed(rows))))
        delta, changes = compare_versions({'evaluation_signature': {'inputs': 'old'}},
                                         {'evaluation_signature': {'inputs': 'new'}}, {}, {})
        self.assertFalse(delta['comparable'])
        self.assertEqual(changes, [])

    def test_historical_import_preserves_source_gap_and_adjacent_counts(self):
        notes = {'title': 'Historical evidence test', 'original_name': 'test',
                 'motivation': 'Verify preserved historical evidence.',
                 'policy_changes': ['No new policy change; importing evidence.'],
                 'implementation_changes': ['No new model change.'],
                 'limitations': ['Synthetic development data.'], 'presentation_note': 'Development results only.'}
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            notes_path = tmp / 'notes.json'
            notes_path.write_text(json.dumps(notes))
            args = SimpleNamespace(notes=notes_path, from_run=ROOT / 'experiments/results/benchmark_v2',
                                   side='baseline', data=ROOT / 'data.csv', input_dir=ROOT / 'config',
                                   store=tmp / 'versions', log=tmp / 'log.md', split='test')
            with contextlib.redirect_stdout(io.StringIO()):
                record(args)
                args.side = 'current'
                record(args)
            first = json.loads((args.store / 'v0/record.json').read_text())
            second = json.loads((args.store / 'v1/record.json').read_text())
            self.assertEqual(first['metrics']['correct'], 129)
            self.assertEqual(second['metrics']['correct'], 156)
            self.assertEqual(second['delta']['improved'], 27)
            self.assertEqual(second['delta']['regressed'], 0)
            self.assertTrue((args.store / 'v0/source.zip').exists())
            self.assertFalse((args.store / 'v1/source.zip').exists())
            self.assertIn('cannot be rerun independently', second['source_status'])
            self.assertIn('Version 1', args.log.read_text())


if __name__ == '__main__':
    unittest.main()
