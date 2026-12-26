import unittest
from datetime import datetime
import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location('m19inventory', Path(__file__).with_name('inventory.py'))
inv = importlib.util.module_from_spec(spec)
spec.loader.exec_module(inv)


class InventoryTest(unittest.TestCase):
    def setUp(self):
        names = [dict(Gruppe='a', Konto=k, Abschlüsse='1') for k in ('A', 'B')]
        self.m = [dict(x, ID=str(i), Befund='Zeitverlauf geprüft', **{
            'Stand Wien': '23.12.2026 10:00', 'Offene Positionen': '0',
            '2× Kosten ausgewiesen': 'ja', 'Intervalle > 0': '1',
            'Gleiche Intervalle (IDs)': ''}) for i, x in enumerate(names)]
        self.r = [dict(x, Start='22.12.2026 00:00', Stand='23.12.2026 10:00', Offen='0',
                       Währung='USDT', Kapital='1000', Handelskosten='1', Funding_erhalten='0',
                       DD='0', DD_Einheit='%', Stress_2x=str(i)) for i, x in enumerate(names)]
        self.p = [dict(i=0, j=1, exact=1, utc_hour=1, same_asset_side_ms=20,
                       opposite_asset_side_ms=0, identical=0)]

    def test_timezone(self):
        inv.guard(datetime.fromisoformat('2026-12-31T22:59:59+00:00'))
        with self.assertRaises(ValueError):
            inv.guard(datetime.fromisoformat('2026-12-31T23:00:00+00:00'))
        with self.assertRaises(ValueError):
            inv.stamp('01.01.2027 00:00')

    def test_key_join_and_zero_score(self):
        out, _, summary = inv.build(self.m, self.r[::-1], self.p)
        self.assertEqual([x['comparison_rank'] for x in out], [2, 1])
        self.assertEqual(summary['pairs_with_hits']['same_asset_side_ms'], 1)

    def test_missing_pair_or_duplicate(self):
        for p in ([], self.p * 2):
            with self.assertRaises(ValueError):
                inv.build(self.m, self.r, p)

    def test_incomplete(self):
        self.r[0]['Funding_erhalten'] = ''
        self.assertEqual(inv.build(self.m, self.r, self.p)[2]['ranked'], 0)

    def test_mismatch(self):
        self.m[0]['Gleiche Intervalle (IDs)'] = '1'
        with self.assertRaises(ValueError):
            inv.build(self.m, self.r, self.p)

    def test_duplicate_key(self):
        with self.assertRaises(ValueError):
            inv.build(self.m * 2, self.r, self.p)
