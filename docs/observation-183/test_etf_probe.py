from unittest import TestCase
from etf_probe import example, reconciled, OPEN, END


class ETFProbe(TestCase):
    def test_exact_fixture(self):
        self.assertTrue(reconciled(example()))

    def test_reject(self):
        for name, patch in (
            ("missing_close", lambda p: p["auctions"].pop()),
            ("duplicate_open", lambda p: p["auctions"].append(p["auctions"][0])),
            ("wrong_listing", lambda p: p["auctions"][0].update(venue="DUMMY_B")),
            ("adjusted_plus_cash", lambda p: p["auctions"][0].update(adjusted=True)),
            ("unsupported_day", lambda p: p["auctions"][0]["clock"].update(event=END+1)),
            ("unsettled_claim", lambda p: p["actions"].pop(0)),
            ("duplicate_cash", lambda p: p["actions"].append(p["actions"][0])),
            ("announcement_only", lambda p: p["actions"][0]["clock"].update(published=OPEN)),
            ("missing_confirmation", lambda p: p["actions"][0].pop("receipt")),
            ("phantom_cash", lambda p: p["actions"][0].update(credited=99_000_000)),
            ("unknown_time", lambda p: p["actions"][0]["clock"].pop("stored")),
            ("wrong_split", lambda p: p["actions"][1].update(after=40)),
            ("missing_split", lambda p: p["actions"].pop()),
            ("missing_fill", lambda p: p.pop("reinvestment")),
            ("early_fill", lambda p: p["reinvestment"].update(when=OPEN)),
            ("lost_residual", lambda p: p["reinvestment"].update(residual=0)),
            ("missing_costs", lambda p: p["reinvestment"].update(fee=0)),
        ):
            with self.subTest(case=name):
                packet = example()
                patch(packet)
                self.assertFalse(reconciled(packet))
