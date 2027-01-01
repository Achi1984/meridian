"""Offline reference statistics for chronologically ordered closed trades."""


def stats(nets):
    """Return net, net excluding the top three trades, loss streak and drawdown."""
    equity = peak = 1000.0
    drawdown = 0.0
    streak = longest = 0
    for net in nets:
        equity += net
        peak = max(peak, equity)
        drawdown = max(drawdown, (peak - equity) / peak)
        streak = streak + 1 if net < 0 else 0
        longest = max(longest, streak)

    return sum(nets), sum(sorted(nets)[:-3]), longest, drawdown
