import json, unittest
from datetime import date
from unittest import mock
import numpy as np, pandas as pd
import collect91, replay91
from replay91 import decide, plain, split, squeeze_exit, to_event, replay, shift


def case(coin='AAAUSDT', age=30, day='2026-03-31', price=100., path=None, **kw):
    first = shift(day, -age)
    daily = {shift(first, i): [price, 1000.] for i in range(age)}
    path = path or [price] * 121
    x = dict(coin=coin, first=first, age=age, day=day, daily=daily, bars=[[p, p, p, p] for p in path],
             rates=[[h, 8, 0., price] for h in range(-24, 121, 8)], okx=None, oi=[None] * 120)
    x.update(kw); return x


def known(*xs, cls='crypto'):
    return {(x['coin'], x['first']): cls for x in xs}


class ForwardTest(unittest.TestCase):
    def test_2027_is_locked(self):
        off = dict(released=False, start=None)
        self.assertRaises(PermissionError, collect91.allowed, date(2027, 1, 1), off)
        self.assertRaises(PermissionError, collect91.allowed, date(2027, 1, 1), dict(released=True, start='2027-02-01'))
        self.assertIsNone(collect91.allowed(date(2027, 2, 1), dict(released=True, start='2027-02-01')))
        self.assertFalse(json.load(open('config.json'))['released'])

    def test_lock_covers_every_event(self):
        off = dict(released=False, start=None); d = dict(first_entry='2026-01-01', last_month='2026-11', events=[dict(day='2026-05-01')])
        replay91.check_lock(d, off)
        self.assertRaises(PermissionError, replay91.check_lock, dict(d, events=[dict(day='2027-01-05')]), off)
        self.assertRaises(PermissionError, replay91.check_lock, dict(d, last_month='2027-01'), off)
        on = dict(released=True, start='2027-02-01')
        self.assertRaises(PermissionError, replay91.check_lock, dict(d, first_entry='2027-02-01', last_month='2027-03', events=[dict(day='2027-01-20')]), on)

    def test_frozen_engine(self):
        self.assertEqual(replay91.engine_hash(), json.load(open('config.json'))['engine_sha256'])

    def test_unknown_or_stock_contracts_never_trade(self):
        x = case(); self.assertEqual(decide(x, {})[0], 'unclassified')
        self.assertEqual(decide(x, known(x, cls='other'))[0], 'other')

    def test_missing_input_blocks(self):
        x = case(); del x['daily'][shift(x['day'], -3)]
        self.assertEqual(decide(x, known(x))[0], 'missing_price')
        x = case(rates=[]); self.assertEqual(decide(x, known(x))[0], 'missing_funding')

    def test_sides_and_volume_filter(self):
        x = case(); self.assertEqual(decide(x, known(x))[:2], ('signal', -1))
        x['daily'][shift(x['day'], -1)][0] = 101.; self.assertEqual(decide(x, known(x))[1], 1)
        x = case(age=7); x['daily'][shift(x['day'], -2)][1] = 999.
        self.assertEqual(decide(x, known(x))[0], 'volume_filter')

    def test_guard_needs_different_okx_start(self):
        path = [100.] * 10 + [106.] * 111; oi = [1000. - h for h in range(120)]
        x = case(path=path, oi=oi); self.assertEqual(decide(x, known(x))[3], 120)
        x['okx'] = x['first']; self.assertEqual(decide(x, known(x))[3], 120)
        x['okx'] = 'earlier'; self.assertEqual(decide(x, known(x))[3], 11)
        x['okx'] = x['day']; self.assertEqual(decide(x, known(x))[3], 120)

    def test_partial_exits_and_gap_through_stop(self):
        x = case(path=[100.] + [89.] * 5 + [79.] * 115)
        a, b = (f(to_event(x, -1, 1., 120), 0, 0)['net'] for f in (plain, split))
        self.assertAlmostEqual(a, .21); self.assertAlmostEqual(b, (.11 + .21 + .21) / 3)
        x = case(path=[100.] * 5 + [130.] * 116)
        self.assertAlmostEqual(plain(to_event(x, -1, 1., 120), 0, 0)['net'], -.30)

    def test_delisting_closes_at_last_open(self):
        x = case(path=[100.] * 40 + [95.] * 81); x['bars'][50:] = [None] * 71
        r = plain(to_event(x, -1, 1., 120), 0, 0)
        self.assertEqual((r['reason'], r['hour']), ('data_end', 50)); self.assertAlmostEqual(r['net'], .05)
        # A gap right after the entry neither removes the trade nor a stop seen in the first bar.
        x['bars'][1:] = [None] * 120
        r = plain(to_event(x, -1, 1., 120), 0, 0); self.assertEqual((r['reason'], r['hour']), ('data_end', 1))
        x['bars'][0] = [100., 115., 100., 101.]
        r = split(to_event(x, -1, 1., 120), 0, 0); self.assertEqual((r['reason'], r['hour']), ('stop', 0)); self.assertAlmostEqual(r['net'], -.10)

    def test_replay_is_idempotent_and_rejects_duplicates(self):
        xs = [case(f'{c}USDT') for c in 'ABCDEF']; k = known(*xs)
        a, b = replay(dict(events=xs), k), replay(dict(events=xs), k)
        pd.testing.assert_frame_equal(a[1]['71']['normal'][0], b[1]['71']['normal'][0])
        self.assertEqual(len(a[1]['70']['normal'][0]), 4)
        self.assertRaises(ValueError, replay, dict(events=xs + xs[:1]), k)

    def test_calendar_covers_2028(self):
        x = case(day='2028-12-20'); self.assertEqual(len(replay(dict(events=[x]), known(x))[1]['70']['normal'][0]), 1)

    def test_rehearsal_matches_archive(self):
        new = pd.read_csv('rehearsal/signals.csv').query("status=='signal'").set_index(['coin', 'day'])
        gone = pd.read_csv('removed.csv').query("sample=='core'"); gone = set(zip(gone.coin, gone.day))
        old = pd.read_csv('../m1575/signals.csv').query("day>='2026'")
        old = [r for r in old.itertuples() if (r.coin, r.day) not in gone]
        self.assertGreater(len(old), 50)
        for r in old:
            self.assertEqual((new.side[r.coin, r.day], new.guard[r.coin, r.day]), (r.side, r.guard), r.coin)


if __name__ == '__main__':
    unittest.main()
