import copy
import json
from pathlib import Path
import unittest

from registry import _unique_fields, load_registry, validate


class RegistryTests(unittest.TestCase):
    def setUp(self):
        self.registry = load_registry()
        self.entries = self.registry['entries']
        self.reviews = json.loads(Path(__file__).with_name('review.json').read_text(encoding='utf-8'))

    def test_leads_and_distinct_units(self):
        indexed = {r['source']: r for r in self.entries}
        self.assertEqual(set(indexed), {3157, 3159})
        self.assertEqual(self.registry['scope'], 'partial')
        for source, lead, kind, decision, unit, count in (
                (3157, 3153, 'monitoring', 'hold', 'closed_pairs', 8),
                (3159, 3158, 'synthetic', 'reject', 'synthetic_cases', 72)):
            row = indexed[source]
            self.assertEqual((row['lead_issue'], row['kind'], row['decision']), (lead, kind, decision))
            self.assertEqual((row['coverage']['unit'], row['coverage']['count']), (unit, count))
            self.assertEqual(len(row['variants']), 1)
            for key in ('commit', 'input_commit'):
                self.assertRegex(row[key], r'^[0-9a-f]{40}$')
        validate(self.registry, list(reversed(self.reviews)))

    def test_both_lists_require_complete_one_to_one_mapping(self):
        for rows in (self.entries, self.reviews):
            original = rows[:]
            a, b = rows
            for invalid in ([a], [b, b], [a, b, b], [a, dict(b, source=3161)],
                            [a, dict(b, source=True)], [a, None]):
                rows[:] = invalid
                with self.assertRaises(ValueError):
                    validate(self.registry, self.reviews)
            rows[:] = original

    def test_reject_swapped_pins_and_wrong_counts(self):
        a, b = self.entries
        for key in ('lead_issue', 'commit', 'input_commit', 'coverage'):
            a[key], b[key] = b[key], a[key]
            with self.assertRaises(ValueError):
                validate(self.registry, self.reviews)
            a[key], b[key] = b[key], a[key]
        a['lead_issue'] = b['lead_issue']
        with self.assertRaises(ValueError):
            validate(self.registry, self.reviews)

    def test_no_invented_variants_or_approvals(self):
        for key, value in (('reason', ' '), ('costs', None), ('controls', []),
                           ('variants', ['a', 'b']), ('commit', 'f'*40), ('execution', True)):
            registry = copy.deepcopy(self.registry)
            registry['entries'][0][key] = value
            with self.assertRaises(ValueError):
                validate(registry, self.reviews)
        with self.assertRaises(ValueError):
            validate(dict(self.registry, scope='complete'), self.reviews)
        a = self.entries[0]
        a['variants'] = [' ' + a['controls'][0].upper()]
        with self.assertRaises(ValueError):
            validate(self.registry, self.reviews)

    def test_review_drift_and_promotion(self):
        a, b = sorted(self.reviews, key=lambda row: row['source'])
        for key, value in (('decision', 'reject'), ('kind', 'synthetic'), ('rule', 'unrelated'),
                           ('gap', ''), ('finding', None), ('execution', True)):
            with self.assertRaises(ValueError):
                validate(self.registry, [dict(a, **{key: value}), b])
        first = next(row for row in self.entries if row['source'] == a['source'])
        a['decision'] = first['decision'] = 'activate'
        with self.assertRaises(ValueError):
            validate(self.registry, self.reviews)

    def test_duplicate_json_key(self):
        with self.assertRaises(ValueError):
            json.loads('{"lead_issue": 3153, "lead_issue": 3158}', object_pairs_hook=_unique_fields)
