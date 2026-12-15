import copy
import unittest
from unittest.mock import patch

import btc_regime_hybrid as hybrid
import btc_transition_windows as w


class TransitionTests(unittest.TestCase):
    def books(self):
        return {k:hybrid.ledger() for k in w.ARMS}

    def test_from_known_switch_only_carrying_existing_marks(self):
        books = self.books()
        books['hybrid']['compound']['equity'] = 1050
        books['shortOnly'].update(position={'open':True}, sign=-1)
        study = w.new_study(0)
        w.start_if_switched(study, 0, -1, books)
        self.assertEqual(study['windows'], [])
        w.start_if_switched(study, w.HOUR, 0, books)
        window, = study['windows']
        self.assertEqual(window['transition'], 'bearToNeutral')
        self.assertEqual(window['arms']['shortOnly']['startingSide'], -1)
        self.assertEqual(window['arms']['hybrid']['startingSide'], 0)
        for i in range(1,25):
            books['hybrid']['compound']['equity'] = 1070 if i == 1 else 1040
            books['shortOnly']['compound']['equity'] = 1020
            w.mark(study, (i+1)*w.HOUR, books)
        self.assertEqual(window['status'], 'complete')
        self.assertEqual(window['netDifferenceUSDT'], -30)
        self.assertAlmostEqual(window['drawdownDifferencePp'], 100*30/1070)
        self.assertEqual(window['arms']['hybrid']['maxDrawdownUSDT'], 30)

    def test_new_switch_at_boundary_but_churn_inside_is_skipped(self):
        books, study = self.books(), w.new_study(0)
        w.start_if_switched(study, 0, -1, books)
        for i in range(1,26):
            direction = 0 if i in (1,25) else 1
            w.start_if_switched(study, i*w.HOUR, direction, books)
            w.mark(study,(i+1)*w.HOUR,books)
        result = w.report(study,final=True)
        self.assertEqual([x['status'] for x in result['windows']], ['complete','censored'])
        self.assertEqual(result['summary']['completed'], 1)
        self.assertEqual(result['summary']['overlapsSkipped'], 1)
        self.assertEqual(result['summary']['sumNetDifferenceUSDT'], 0)

    def test_catchup_retry_and_legacy_forward_cursor(self):
        bars = {i*w.HOUR:(100,102,98,100) for i in range(-720, 30)}
        def regime(bars,t):
            return {'direction': -1 if t < w.HOUR else 0}
        with patch.object(hybrid,'regime',side_effect=regime):
            full = hybrid.replay(bars, {}, 0, 30*w.HOUR, keep_books=True)
            partial = hybrid.replay(bars, {}, 0, 5*w.HOUR, keep_books=True)
            self.assertEqual(partial['transitions']['summary']['pending'], 1)
            part = hybrid.replay(bars, {}, 0, 30*w.HOUR, prior=copy.deepcopy(partial), keep_books=True)
            self.assertEqual(full,part)
            del partial['transitions']
            legacy = hybrid.replay(bars, {}, 0, 30*w.HOUR, prior=partial, keep_books=True)
            self.assertEqual(legacy['transitions']['observedFrom'], 5*w.HOUR)
            self.assertIsNone(legacy['transitions']['summary']['sumNetDifferenceUSDT'])
            self.assertEqual(legacy['accounts'],full['accounts'])
