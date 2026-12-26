"""Independent synthetic coverage of M19.129/130 switch and exposure rules."""
import unittest
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from switch130 import simulate

H = 3_600_000
DAY = H*24
T = int(datetime(2026,1,6,tzinfo=timezone.utc).timestamp()*1000)
LOCK = int(datetime(2027,1,1,tzinfo=ZoneInfo('Europe/Vienna')).timestamp()*1000)


def long(t=T, end=None, recovery=True):
    return t, (t+H if end is None else end), .012, .008, .10, recovery


def short(t=T, end=None):
    return t, (t+H if end is None else end), -.023, -.027


class SwitchSynthetic(unittest.TestCase):
    def assert_budget(self, audit, bp):
        for ts in sorted({r['entry'] for r in audit}):
            active = [r for r in audit if r['entry']<=ts<r['exit']]
            self.assertEqual(len(set(r['side'] for r in active)),len(active))
            equity = next(r['equity'] for r in active if r['entry']==ts)
            for r in active:
                self.assertGreater(r['notional'],0)
            self.assertLessEqual(sum(r['notional']*(1+bp/10000) for r in active),
                                 min(equity,1000)+1e-8)

    def test_switch_gates(self):
        for phase in ('bull','sideways','bear'):
            for recovery in (True,False):
                expected = (['short'] if phase=='bear' else
                            ['long'] if phase=='bull' or recovery else [])
                with self.subTest(phase=phase,recovery=recovery):
                    _,audit = simulate([long(recovery=recovery)],[short()],{T:phase},7,'switch')
                    self.assertEqual([r['side'] for r in audit],expected)
                    self.assert_budget(audit,7)

    def test_dynamic_targets(self):
        for phase,fraction in [('bull',.75),('sideways',.5),('bear',.25)]:
            for recovery in (True,False):
                for bp in (7,14):
                    with self.subTest(phase=phase,recovery=recovery,bp=bp):
                        _,rows = simulate([long(recovery=recovery)],[short()],{T:phase},bp,'dynamic')
                        self.assert_budget(rows,bp)
                        actual = {r['side']:r['notional'] for r in rows}
                        self.assertEqual('long' in actual,phase=='bull' or recovery)
                        self.assertAlmostEqual(actual['short']*(1+bp/10000),
                                               1000*(1-fraction),delta=1.1)
                        if 'long' in actual:
                            self.assertAlmostEqual(actual['long']*(1+bp/10000),
                                                   1000*fraction,delta=1.1)

    def test_switch_keeps_existing_position_across_midnight(self):
        end = T+DAY+H
        _,rows = simulate([long(T+DAY-H,end)], [short(T+DAY),short(end)],
                          {T:'bull',T+DAY:'bear'},7,'switch')
        self.assertEqual([(r['entry'],r['exit'],r['side']) for r in rows],
                         [(T+DAY-H,end,'long'),(end,end+H,'short')])

    def test_dynamic_clips_new_side_after_phase_shift(self):
        end = T+DAY+2*H
        _,rows = simulate([long(T+DAY-H,end)],[short(T+DAY)],
                          {T:'bull',T+DAY:'bear'},14,'dynamic')
        self.assertEqual(rows[0]['exit'],end)
        self.assertEqual(rows[0]['phase'],'bull')
        self.assertGreaterEqual(rows[0]['notional'],748)
        self.assertEqual(len(rows),2)
        self.assertEqual(rows[1]['phase'],'bear')
        self.assertLess(rows[1]['notional'],252)
        self.assert_budget(rows,14)

    def test_realized_cash_before_reentry(self):
        ts = T+H
        for bp in (7,14):
            trades,rows = simulate([], [short(T),short(ts)], {T:'bear'},bp,'switch')
            self.assertEqual(len(rows),2)
            result = rows[0]['notional']*(-.023 if bp==7 else -.027)
            self.assertAlmostEqual(next(p for at,p in trades if at==ts),result)
            self.assertAlmostEqual(rows[1]['equity'],1000+result)
            self.assert_budget(rows,bp)

    def test_no_pyramiding(self):
        for mode in ('switch','dynamic'):
            _,rows = simulate([long(T,T+3*H),long(T+H),long(T+3*H)],[],
                              {T:'bull'},7,mode)
            self.assertEqual([r['entry'] for r in rows],[T,T+3*H])
            self.assert_budget(rows,7)

    def test_year_gate(self):
        for mode in ('switch','dynamic'):
            for entry in (LOCK-H,LOCK):
                for longs,shorts in (([long(entry)],[]),([],[short(entry)])):
                    with self.assertRaises(ValueError):
                        simulate(longs,shorts,{entry//DAY*DAY:'bull' if longs else 'bear'},7,mode)
