"""M19.90–92 independent Decimal oracle. Synthetic fixtures, no network or data access."""
from decimal import Decimal as D
import unittest

MINUTE = 60_000
Q = MINUTE * 15
LOCK = 1798758000000
FEE = D("0.0007")


def amount(x):
    v = D(str(x))
    if not v.is_finite():
        raise ValueError("nonfinite")
    return v


def timing(t, now, quote):
    if max(t, now, quote) >= LOCK:
        raise ValueError("locked")
    if t % Q or not 0 <= now - t < Q or not 0 <= now - quote <= 10_000:
        raise ValueError("invalid clock")
    if now < t + 5 * MINUTE:
        return "wait"
    if quote < t + 5 * MINUTE or now >= t + 6 * MINUTE:
        return "missed"
    return "year lock" if t + 540 * MINUTE >= LOCK else "eligible"


def shortfall(side, fill, qty, at, market):
    """Market tuples (ledger last, quote time, bid, ask) from the fill observation."""
    if at >= LOCK:
        raise ValueError("locked")
    if market is None:
        return None
    last, quote, bid, ask = market
    if max(last, quote) >= LOCK:
        raise ValueError("locked")
    if last != at or not 0 <= at - quote <= 10_000:
        return None
    bid, ask, qty, fill = map(amount, (bid, ask, qty, fill))
    if not 0 < bid < ask or min(fill, qty) <= 0:
        raise ValueError("invalid market")
    delta, ref = {"buy": (fill - ask, ask), "sell": (bid - fill, bid)}[side]
    return {"usdt": qty * delta, "bp": 10000 * delta / ref}


def audit(qty, buy, sell, funding_events):
    qty, buy, sell = map(amount, (qty, buy, sell))
    if min(qty, buy, sell) <= 0:
        raise ValueError("invalid fill")
    fees = qty * FEE * (buy + sell)
    funding = -qty * sum((amount(mark) * amount(rate) for mark, rate in funding_events), D(0))
    return fees, funding, qty * (sell - buy) - fees + funding


class Oracle(unittest.TestCase):
    t = 1798314300000

    def test_roundtrip(self):
        self.assertEqual(audit(100, 1, 1, []), (D('.14'), 0, D('-.14')))

    def test_both_funding_signs_and_asymmetric_fees(self):
        self.assertEqual(audit(100, 1, 2, [(2,'.001'), (1,'-.001')]),
                         (D('.21'), D('-.1'), D('99.69')))

    def test_shortfall(self):
        at = self.t + 310000
        m = at, at - 200, 1, 1.01
        self.assertEqual(shortfall('buy', 1.0201, 100, at, m), {'usdt': D('1.01'), 'bp': 100})
        self.assertEqual(shortfall('sell', .99, 100, at, m), {'usdt': 1, 'bp': 100})
        self.assertIsNone(shortfall('buy', 1.02, 100, at, None))
        self.assertIsNone(shortfall('sell', .99, 100, at+1, m))
        self.assertIsNone(shortfall('sell', .99, 100, at, (at,at-10001,1,1.01)))

    def test_window(self):
        for delay, age, status in [(299999,0,'wait'),(300000,1,'missed'),(300000,0,'eligible'),
                                   (359999,10000,'eligible'),(360000,0,'missed')]:
            self.assertEqual(timing(self.t,self.t+delay,self.t+delay-age),status)
        with self.assertRaises(ValueError):
            timing(self.t,self.t+320000,self.t+309999)

    def test_lock(self):
        t = LOCK - 540*MINUTE
        self.assertEqual(timing(t,t+300000,t+300000),'year lock')
        with self.assertRaises(ValueError):
            timing(LOCK,LOCK,LOCK)


if __name__ == '__main__':
    unittest.main()
