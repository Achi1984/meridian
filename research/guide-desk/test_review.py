"""Independent boundary checks for the in-memory simulation, no market data."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from decimal import Decimal
import unittest

from desk import Desk, Request


BASE = Request('BTCUSDT', 1, 123, 150, 145, .0001, .1, healthy=True)
KEY = ('trend', 'BTCUSDT', 1, 123)


class Review(unittest.TestCase):
    def test_rounding_and_cost(self):
        desk = Desk()
        self.assertEqual(desk.submit(BASE), 'OK')
        order = desk.orders[KEY]
        self.assertEqual(order['qty'], Decimal('4.7'))
        self.assertEqual(order['risk'], Decimal('24.628'))
        self.assertLessEqual(order['risk'], 25)

    def test_boundary_rejections(self):
        for config in (dict(day=-100), dict(week=-250), dict(equity=4500),
                       dict(age=91), dict(errors=3), dict(equity=-1),
                       dict(age=-1), dict(day=float('nan'))):
            with self.subTest(config=config):
                desk = Desk(**config)
                self.assertNotEqual(desk.submit(BASE), 'OK')
                self.assertFalse(desk.orders)
        for changes in (dict(entry=0), dict(stop=150), dict(stop=0),
                        dict(stop=147.6), dict(spread=.0005), dict(leverage=3.1),
                        dict(healthy=False), dict(factor=1.1), dict(side=True),
                        dict(symbol='btcUsdt'), dict(step=float('inf'))):
            with self.subTest(changes=changes):
                self.assertNotEqual(Desk().submit(replace(BASE, **changes)), 'OK')

    def test_simultaneous_signals(self):
        desk = Desk()
        with ThreadPoolExecutor(8) as pool:
            self.assertEqual(list(pool.map(desk.submit, [BASE]*16)).count('OK'), 1)
            others = [replace(BASE, symbol=f'S{i}', side=-1, stop=155) for i in range(8)]
            self.assertEqual(list(pool.map(desk.submit, others)).count('OK'), 2)
        self.assertLessEqual(sum(o['risk'] for o in desk.orders.values()), 75)

    def test_occupancy_and_replay(self):
        desk = Desk()
        desk.submit(BASE)
        self.assertNotEqual(desk.submit(replace(BASE, lane='flush')), 'OK')
        self.assertEqual(desk.event(KEY, 1, filled=1, protected=True), 'protected')
        self.assertEqual(desk.event(KEY, 2, closed=True), 'closed')
        self.assertNotEqual(desk.submit(BASE), 'OK')
        self.assertEqual(desk.submit(replace(BASE, bar=124)), 'OK')

    def test_delayed_close_acknowledgement(self):
        desk = Desk()
        desk.submit(BASE)
        self.assertEqual(desk.event(KEY, 0, filled=1), 'unprotected')
        self.assertTrue(desk.paused)
        self.assertEqual(desk.event(KEY, 4, filled=2), 'unprotected')
        self.assertEqual(desk.event(KEY, 5, filled=2), 'close_required')
        self.assertEqual(desk.event(KEY, 6, closed=True), 'closed')
        self.assertEqual(desk.event(KEY, 7, filled=1), 'closed')

    def test_ambiguous_events_pause(self):
        for now, fill in ((2, 'bad'), (0, 1), (2, 0), (2, 5)):
            with self.subTest(now=now, fill=fill):
                desk = Desk()
                desk.submit(BASE)
                desk.event(KEY, 1, filled=1, protected=True)
                with self.assertRaises(ValueError):
                    desk.event(KEY, now, filled=fill)
                self.assertTrue(desk.paused)
                self.assertNotEqual(desk.submit(replace(BASE, symbol='ETHUSDT')), 'OK')
