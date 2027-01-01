def exclude(rows):
    """Reinvest returns after excluding each year in turn."""
    result = {}
    for year in {row[0] for row in rows}:
        capital = double_capital = peak = 150.0
        drawdown = 0.0
        for trade_year, net, double in rows:
            if trade_year == year:
                continue
            capital *= 1 + net
            double_capital *= 1 + double
            peak = max(peak, capital)
            drawdown = max(drawdown, (peak - capital) / peak)
        result[year] = (capital, double_capital, drawdown)
    return result

