"""Display checks for paired ETF results, without market data."""
import unittest

from multiasset_scorecard import render


def report(trend, hold, gap, leader):
    def account(pnl):
        return dict(netLiquidationUsd=1000 + pnl, netPnlUsd=pnl,
                    maxCloseDrawdownPct=abs(pnl) / 10)

    pending = gap is None
    return render(dict(
        status='pending' if pending else 'in_progress',
        pairedSessions=0 if pending else 1,
        scheduledForwardStart='2026-12-07', scheduledForwardEnd='2027-01-08',
        marketDataThrough='2026-12-04' if pending else '2026-12-07',
        generatedAt='2026-12-08T10:17:00+00:00',
        accounts=dict(trendVolCapped=account(trend), holdVolCapped=account(hold)),
        trendMinusHoldUsd=gap, leader=leader))


class ETFScorecardDisplay(unittest.TestCase):
    def test_relative_lead_preserves_both_losses(self):
        text = report(-3.1256, -8.25, 5.1244, 'trendVolCapped')
        self.assertIn('| Trend mit Volatilitätsgrenze | 996.87 | -3.13 |', text)
        self.assertIn('| Halten mit Volatilitätsgrenze | 991.75 | -8.25 |', text)
        self.assertIn('Der Trend liegt um 5.1244 USD vor Halten.', text)

    def test_trailing_amount_is_unsigned(self):
        text = report(-8.25, -3.1256, -5.1244, 'holdVolCapped')
        self.assertIn('Der Trend liegt um 5.1244 USD hinter Halten.', text)

    def test_missing_comparison_is_distinct_from_tie(self):
        pending = report(0, 0, None, None)
        tied = report(-2, -2, 0, 'tie')
        self.assertNotIn('Gleichstand', pending)
        self.assertIn('Gleichstand beim Netto-PnL.', tied)
        for text in (pending, tied):
            self.assertNotIn('Der Trend liegt um', text)
