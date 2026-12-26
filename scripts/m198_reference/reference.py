"""Prüfreferenz M19.78 für den ALGO-Paperkandidaten (reine Offline-Forschung).

Nur Standardbibliothek, keine Datenzugriffe. b[0] ist die erste Minute ab Signal.
"""
import unittest

VARIANTS = ("oi", "both", "accel", "turn", "price_exit", "oi_exit")
_FIELDS = ("open", "high", "low", "close", "volume")


def _validate(b, oi, breadth):
    if len(b) < 481:
        raise ValueError("mindestens 481 Minuten erforderlich")
    for bar in b:
        for f in _FIELDS:
            if f not in bar:
                raise ValueError("Feld fehlt: " + f)
    if len(oi) != 6 or any(not v > 0 for v in oi):
        raise ValueError("oi braucht 6 positive Werte")
    if isinstance(breadth, bool) or not isinstance(breadth, int) or not 0 <= breadth <= 5:
        raise ValueError("breadth muss int 0..5 sein")


def independent(b, oi, breadth):
    """Liefert die Exit-Offsets (Minuten) je Variante."""
    _validate(b, oi, breadth)

    def c(k):
        return b[k - 1]["close"]

    entry = b[5]["open"]
    base = c(240) > entry and c(240) > c(210) and oi[2] > oi[0]
    out = {"oi": 480 if base else 240}

    def gated(cond):
        return 480 if base and cond else 240

    out["both"] = gated(breadth >= 3)
    out["accel"] = gated(oi[2] / oi[1] > oi[1] / oi[0])
    out["turn"] = gated(oi[1] <= oi[0] and oi[2] > oi[1])

    if not base:
        out["price_exit"] = 240
        out["oi_exit"] = 240
        return out

    out["price_exit"] = 480
    for k in (300, 360, 420):
        if c(k) < entry or c(k) <= c(k - 30):
            out["price_exit"] = k
            break

    out["oi_exit"] = 480
    for j, k in ((3, 300), (4, 360), (5, 420)):
        if oi[j] < oi[j - 1]:
            out["oi_exit"] = k
            break
    return out


def _bars(n=481, price=100.0, overrides=None, entry=None):
    """Flache Serie; overrides: {k: close von c(k)}, d.h. Bar k-1."""
    bars = [{"open": price, "high": price, "low": price, "close": price, "volume": 1.0}
            for _ in range(n)]
    if entry is not None:
        bars[5]["open"] = float(entry)
    for k, v in (overrides or {}).items():
        bars[k - 1]["close"] = float(v)
    return bars


GOOD_OI = [100.0, 101.0, 105.0, 106.0, 107.0, 108.0]


def _up(extra=None):
    ov = {210: 100.0, 240: 110.0}
    ov.update(extra or {})
    return _bars(overrides=ov, entry=100.0)


class ReferenceTest(unittest.TestCase):
    def test_base_true(self):
        r = independent(_up(), GOOD_OI, 0)
        self.assertEqual(r["oi"], 480)

    def test_base_each_condition_fails(self):
        self.assertEqual(independent(_up({240: 100.0}), GOOD_OI, 5)["oi"], 240)  # nicht > entry
        self.assertEqual(independent(_up({210: 110.0}), GOOD_OI, 5)["oi"], 240)  # nicht > c(210)
        self.assertEqual(independent(_up(), [100, 101, 100, 106, 107, 108], 5)["oi"], 240)
        b = _bars(overrides={210: 90.0, 240: 99.0}, entry=100.0)
        self.assertEqual(independent(b, GOOD_OI, 5)["oi"], 240)

    def test_entry_is_bar5_open(self):
        b = _bars(overrides={210: 100.0, 240: 110.0}, entry=110.0)
        self.assertEqual(independent(b, GOOD_OI, 0)["oi"], 240)

    def test_both(self):
        self.assertEqual(independent(_up(), GOOD_OI, 3)["both"], 480)
        self.assertEqual(independent(_up(), GOOD_OI, 2)["both"], 240)
        self.assertEqual(independent(_up({240: 100.0}), GOOD_OI, 5)["both"], 240)

    def test_accel(self):
        # 105/101 > 101/100
        self.assertEqual(independent(_up(), GOOD_OI, 0)["accel"], 480)
        # 102/101 < 101/100 -> 240, oi[2]>oi[0] bleibt wahr
        r = independent(_up(), [100, 101, 102, 106, 107, 108], 0)
        self.assertEqual((r["oi"], r["accel"]), (480, 240))
        # strikt: Gleichheit zählt nicht
        r = independent(_up(), [1, 2, 4, 5, 6, 7], 0)
        self.assertEqual(r["accel"], 240)

    def test_turn(self):
        r = independent(_up(), [100, 99, 105, 106, 107, 108], 0)
        self.assertEqual(r["turn"], 480)
        self.assertEqual(independent(_up(), [100, 100, 105, 106, 107, 108], 0)["turn"], 480)
        self.assertEqual(independent(_up(), GOOD_OI, 0)["turn"], 240)  # oi[1]>oi[0]
        self.assertEqual(independent(_up(), [100, 99, 99.5, 1, 1, 1], 0)["turn"], 240)

    def test_price_exit_none(self):
        ov = {300: 111, 330: 100, 360: 112, 390: 100, 420: 113, 450: 100}
        self.assertEqual(independent(_up(ov), GOOD_OI, 0)["price_exit"], 480)

    def test_price_exit_first_trigger(self):
        self.assertEqual(independent(_up({300: 99.0}), GOOD_OI, 0)["price_exit"], 300)  # < entry
        ov = {270: 114, 300: 115, 330: 120, 360: 118, 390: 120, 420: 121}
        self.assertEqual(independent(_up(ov), GOOD_OI, 0)["price_exit"], 360)  # c(k)<=c(k-30)
        ov = {270: 105, 300: 106, 330: 107, 360: 108, 390: 109, 420: 105}
        self.assertEqual(independent(_up(ov), GOOD_OI, 0)["price_exit"], 420)

    def test_price_exit_equal_counts(self):
        ov = {270: 110, 300: 110, 330: 111, 360: 112, 390: 113, 420: 114}
        self.assertEqual(independent(_up(ov), GOOD_OI, 0)["price_exit"], 300)

    def test_price_exit_needs_oi(self):
        self.assertEqual(independent(_up({300: 50}), [100, 101, 100, 1, 1, 1], 0)["price_exit"], 240)

    def test_oi_exit(self):
        self.assertEqual(independent(_up(), GOOD_OI, 0)["oi_exit"], 480)
        self.assertEqual(independent(_up(), [100, 101, 105, 104, 107, 108], 0)["oi_exit"], 300)
        self.assertEqual(independent(_up(), [100, 101, 105, 106, 105, 108], 0)["oi_exit"], 360)
        self.assertEqual(independent(_up(), [100, 101, 105, 106, 107, 106], 0)["oi_exit"], 420)
        # gleich zählt nicht
        self.assertEqual(independent(_up(), [100, 101, 105, 105, 105, 105], 0)["oi_exit"], 480)
        self.assertEqual(independent(_up({240: 100.0}), [100, 101, 105, 1, 1, 1], 0)["oi_exit"], 240)

    def test_all_240_if_oi_240(self):
        r = independent(_up({240: 100.0}), GOOD_OI, 5)
        self.assertEqual(set(r), set(VARIANTS))
        self.assertTrue(all(v == 240 for v in r.values()))

    def test_types_and_keys(self):
        r = independent(_up(), GOOD_OI, 5)
        self.assertEqual(set(r), set(VARIANTS))
        self.assertTrue(all(type(v) is int for v in r.values()))

    def test_longer_input_ok_and_validation(self):
        b = _up()
        b += _bars(n=20)
        self.assertEqual(independent(b, GOOD_OI, 0)["oi"], 480)
        with self.assertRaises(ValueError):
            independent(_bars(n=480), GOOD_OI, 0)
        with self.assertRaises(ValueError):
            independent(_up(), GOOD_OI[:5], 0)
        with self.assertRaises(ValueError):
            independent(_up(), [0] + GOOD_OI[1:], 0)
        with self.assertRaises(ValueError):
            independent(_up(), GOOD_OI, 6)
        with self.assertRaises(ValueError):
            independent(_up(), GOOD_OI, -1)


if __name__ == "__main__":
    unittest.main()
