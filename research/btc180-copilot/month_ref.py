"""Independent leave-one-month-out PnL sums for January through November."""

from math import fsum


def omit(rows):
    return {
        month: fsum(pnl for row_month, pnl in rows if row_month != month)
        for month in range(1, 12)
    }
