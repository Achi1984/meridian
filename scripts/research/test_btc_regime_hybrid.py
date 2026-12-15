import copy
import unittest
from unittest.mock import patch

import btc_regime_hybrid as m
import btc_compound_paper as original


class HybridTest(unittest.TestCase):
    def test_completed_bars_and_neutral_band(self):
        for factor, expected in ((1.2, 1), (.8, -1), (1.001, 0)):
            bars = {i*m.HOUR: (0, 0, 0, factor*100 if i >= -168 else 100)
                    for i in range(-720, 0)}
            self.assertEqual(m.regime(bars, 0)['direction'], expected)
            bars[0] = (1, 20000, 1, 20000)
            self.assertEqual(m.regime(bars, 0)['direction'], expected)

    def test_identical_trade_for_matching_policies_and_cash_on_flip(self):
        bars = {0:(100, 103, 99, 102), m.HOUR:(105, 150, 100, 140)}
        books = {k:m.ledger() for k in m.POLICIES}
        with patch.object(original, 'setup', return_value=(90, 'entry')), patch.object(original, 'trail', return_value=90):
            for k, bot in books.items():
                m.advance(bot, k, bars, 0, 1, 0, [1])
            q = books['hybrid']['position']['qty']['compound']
            for k in ('longOnly', 'ungated'):
                self.assertEqual(books[k], books['hybrid'])
            self.assertIsNone(books['shortOnly']['position'])
            for k, bot in books.items():
                m.advance(bot, k, bars, m.HOUR, 0, .001, [])
        self.assertIsNone(books['hybrid']['position'])
        trade, = books['hybrid']['trades']
        self.assertAlmostEqual(trade['funding']['compound'], -q*105*.001)
        self.assertAlmostEqual(trade['exit'], 105*(1-original.SLIP))
        self.assertEqual(trade['side'], 1)
        self.assertGreater(trade['fees']['compound'], 0)
        self.assertIsNotNone(books['ungated']['position'])
        self.assertEqual(m.summary(books['hybrid'])['regimeExits'], 1)

    def test_bearish_short_symmetric_controls(self):
        bars = {0:(100, 101, 96, 97)}
        with patch.object(original, 'setup', return_value=(105, 'entry')), patch.object(original, 'trail', return_value=105):
            books = {k:m.ledger() for k in m.POLICIES}
            for k, bot in books.items():
                m.advance(bot,k,bars,0,-1,0,[-1])
            self.assertEqual(books['hybrid'], books['shortOnly'])
            self.assertEqual(books['hybrid'], books['ungated'])
            self.assertIsNone(books['longOnly']['position'])

    def test_incremental_replay_equivalent_including_funding_and_retry(self):
        bars = {i*m.HOUR:(100,102,98,100) for i in range(-720, 5)}
        rates = {m.HOUR: .001}
        full = m.replay(bars, rates, 0, 5*m.HOUR, keep_books=True)
        a = m.replay(bars, rates, 0, m.HOUR, keep_books=True)
        part = m.replay(bars, rates, 0, 5*m.HOUR, prior=a, keep_books=True)
        self.assertEqual(full, part)
        retry = m.replay(bars, rates, 0, 5*m.HOUR, prior=copy.deepcopy(part), keep_books=True)
        self.assertEqual(retry, full)
