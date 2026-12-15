"""Fixed earlier calendar-year replays of the ETF policies declared in December 2026."""
from datetime import date

from multiasset_trend import COST, SYMBOLS, prices, replay


YEARS = tuple(range(2020, 2025))
POLICIES = (
    ('trend', 'trend', COST, {}),
    ('trendVolCapped', 'trend', COST, {'vol_cap': .15}),
    ('trendHalfEntry', 'trend', COST, {'entry_fraction': .5}),
    ('hold', 'hold', COST, {}),
    ('holdVolCapped', 'hold', COST, {'vol_cap': .15}),
    ('holdHalfEntry', 'hold', COST, {'entry_fraction': .5}),
    ('cash', 'cash', COST, {}),
    ('trendVolCappedDoubleCosts', 'trend', 2*COST, {'vol_cap': .15}),
)


def annual_replays(market, sessions, years=YEARS):
    results = {}
    for year in years:
        start, end = date(year, 1, 1), date(year, 12, 31)
        if not any(start <= d <= end for d in sessions):
            raise ValueError(f'no sessions for {year}')
        accounts = {}
        for label, policy, cost, sizing in POLICIES:
            account = replay(market, sessions, start, end, policy, cost, **sizing)
            account['modeledTrades'] = len(account.pop('fills'))
            accounts[label] = account
        results[str(year)] = accounts
    return results


def report():
    import pandas_market_calendars as mcal
    from intermarket_context import fetch_chart
    from multiasset_trend import LOOKBACK

    start, end = date(YEARS[0], 1, 1), date(YEARS[-1], 12, 31)
    nyse = mcal.get_calendar('NYSE')
    warmup = nyse.valid_days(f'{YEARS[0]-1}-10-01', f'{YEARS[0]-1}-12-31')
    evaluated = nyse.valid_days(start, end)
    sessions = [s.date() for s in warmup[-(LOOKBACK+1):].append(evaluated)]
    market = {s: prices(fetch_chart(s, interval='1d', span='10y'), s, sessions) for s in SYMBOLS}
    return dict(mode='retrospective independent annual ETF replays', years=YEARS,
                startUsdPerPolicyPerYear=1000, symbols=SYMBOLS,
                source='Yahoo Finance daily distribution-adjusted prices',
                warmupStart=str(sessions[0]), annual=annual_replays(market, sessions))


if __name__ == '__main__':
    import json
    print(json.dumps(report(), allow_nan=False))
