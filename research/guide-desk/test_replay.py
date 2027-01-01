"""Reproduce the 1000 independent offline event sequences."""
import unittest
from desk import Request, Desk


class Replay(unittest.TestCase):
    def test_synthetic_orders(self):
        for i in range(1000):
            desk = Desk()
            key = ('trend', 'TEST', 1, i)
            order = Request('TEST', 1, i, 150, 145, .0001, .1, healthy=True)
            self.assertEqual(desk.submit(order), 'OK')
            if i % 4 == 0:
                self.assertEqual(desk.event(key, 0), 'unknown')
                self.assertEqual(desk.event(key, 1, 1, True), 'protected')
            elif i % 4 == 1:
                self.assertEqual(desk.event(key, 0, 1), 'unprotected')
                self.assertEqual(desk.event(key, 5, 1), 'close_required')
            elif i % 4 == 2:
                self.assertEqual(desk.event(key, 0, 1), 'unprotected')
                self.assertEqual(desk.event(key, 5, closed=True), 'closed')
            else:
                for _ in range(2):
                    self.assertEqual(desk.event(key, 0, 1, True), 'protected')
            self.assertNotEqual(desk.submit(order), 'OK')
            self.assertEqual(len(desk.orders), 1)
