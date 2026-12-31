"""Independent, forward-only spot accounts using identical executable book receipts."""
from collections import defaultdict
from fractions import Fraction

from top100_runner_audit import USD_STABLECOINS
from top100_runner_coverage import STEP, freeze, millis, positive
from top100_runner_equity import signed, valuation

# Freeze the launch taxonomy by canonical ID. Never infer a peg from its price.
DOLLAR_PEGS = USD_STABLECOINS | frozenset("""
united-stables falcon-finance open-usd usdd bfusd usdgo gho sofiusd usual-usd
gemini-dollar frax frax-usd liquity-usd crvusd usdb usd0 resolv-usr usdtb
""".split())
# Known floating cryptoassets only; tokenized commodities, pegs, funds and
# unclassified newcomers do not vote on market breadth.
FLOATING = frozenset("""
bitcoin ethereum binancecoin ripple solana tron hyperliquid zcash leo-token dogecoin
monero whitebit chainlink cardano stellar bitcoin-cash near litecoin canton-network
avalanche-2 sui uniswap the-open-network hedera-hashgraph shiba-inu crypto-com-chain
bittensor quant-network okb pepe aave ethena memecore venice-token htx-dao just
ondo-finance aster-2 sky polkadot algorand morpho bitget-token internet-computer
pump-fun mantle worldcoin-wld gatechain-token ethereum-classic arbitrum kaspa
polygon-ecosystem-token jupiter-exchange-solana kucoin-shares render-token pi-network
cosmos nexo beldex injective-protocol lighter xdce-crowd-sale layerzero pancakeswap-token
""".split())
MIN_PEERS = 20
ARMS = ('original', 'noUsdPegs', 'noUsdPegsAndBreadth')


def snapshot(discovery, series, revision, now, history=None):
    seen = millis(discovery['observedAt'])
    end = seen // STEP * STEP
    members = freeze(discovery, now, revision)['assets']
    votes = {}
    if history is None:
        history = {}
    for asset, member in members.items():
        data = series.get(asset, {})
        if (asset not in FLOATING or not member['symbol'] or member['symbol'] != data.get('symbol')
                or member['exchange'] != data.get('exchange') or data.get('quote') != 'USDT'):
            continue
        # Discovery can retain fewer bars than one hour. Preserve the observed
        # closes across runs without bridging different venues or instruments.
        key = '|'.join((asset, member['exchange'], member['symbol']))
        prices = history.setdefault(key, {})
        for t, _, close, *_ in data.get('bars', []):
            if end-14*STEP <= t <= end-STEP and positive(close):
                prices.setdefault(str(t), close)
        first, last = prices.get(str(end-13*STEP)), prices.get(str(end-STEP))
        if first and last:
            votes[asset] = last > first
    for key in list(history):
        prices = history[key]
        for t in list(prices):
            if int(t) < end-14*STEP:
                del prices[t]
        if not prices:
            del history[key]
    return dict(observedAt=now, end=end, sourceRevision=revision, votes=votes)


def gate(snapshots, asset, detected):
    for snap in reversed(snapshots):
        if snap['observedAt'] < detected and 0 <= detected-snap['end'] <= 2*STEP:
            votes = [v for k, v in snap['votes'].items() if k != asset]
            count, up = len(votes), sum(votes)
            reason = ('insufficient_coverage' if count < MIN_PEERS else
                      'passed' if 2*up > count else 'no_majority')
            return dict(reason=reason, peers=count, rising=up, end=snap['end'],
                        observedAt=snap['observedAt'], sourceRevision=snap['sourceRevision'])
    return dict(reason='no_contemporaneous_snapshot')


def summarize(account):
    mark = valuation(account)
    equity = mark['liquidationEquityUSDT']
    peak = Fraction(account.get('peakUSDT', '1000'))
    drawdown = Fraction(account.get('observedMaxDrawdownUSDT', '0'))
    without_best = best = None
    if equity is not None:
        total = Fraction(equity)
        peak = max(peak, total)
        drawdown = max(drawdown, peak-total)
        by_asset = defaultdict(Fraction)
        for t in account['closed']:
            by_asset[t['asset']] += Fraction(t['netPnlUSDT'])
        for symbol, p in account['positions'].items():
            by_asset[p['asset']] += Fraction(mark['marks'][symbol]['netUSDT']) - Fraction(p['costUSDT'])
        if by_asset:
            best = max(sorted(by_asset), key=by_asset.get)
        without_best = signed(total-1000-(by_asset[best] if best else 0))
    else:
        account['missingValuations'] = account.get('missingValuations', 0)+1
    account.update(peakUSDT=signed(peak), observedMaxDrawdownUSDT=signed(drawdown))
    return dict(**mark, closed=len(account['closed']), open=len(account['positions']),
                netUSDT=signed(Fraction(equity)-1000) if equity is not None else None,
                bestAsset=best, netExBestAssetUSDT=without_best,
                observedMaxDrawdownUSDT=signed(drawdown), missingValuations=account.get('missingValuations',0))


def scan_coverage(discovery, events, decisions, revision):
    """Use the published scanner verdict; a persistent breakout can span many scans."""
    at = millis(discovery['observedAt'])
    rows = {a['id']: a for a in discovery['assets'] if 1 <= a['rank'] <= 100}
    okx = {}
    for asset, row in rows.items():
        market = (row.get('intervals') or {}).get('market') or {}
        if (row.get('candidateStatus') == 'market_verified' and market.get('exchange') == 'okx'
                and market.get('quote') == 'USDT' and market.get('base')
                and market.get('symbol') == market['base']+'-USDT'):
            okx[asset] = row
    fresh = set()
    for asset, row in okx.items():
        metrics = row.get('metrics') or {}
        volume = metrics.get('volume24hUsd')
        if (row.get('fresh') is True and positive(metrics.get('priceUsd'))
                and (positive(volume) or type(volume) in (float, int) and volume == 0)):
            fresh.add(asset)
    matched = {e['eventId'] for e in events if e['id'] in okx and e['type']=='breakout'
               and 1 <= e['rank'] <= 100 and millis(e['detectedAt']) == at}
    selected = [decisions.get(key, {}) for key in matched]
    return dict(observedAt=at, sourceRevision=revision, top100Observed=len(rows),
                verifiedOkxUsdt=len(okx), freshPriceAnd24hVolume=len(fresh),
                ruleEvaluated=sum(row.get('emerging') in ('not_observed','watchlist_liquidity_unknown')
                                  for row in okx.values()),
                breakoutCondition=sum(row.get('emerging')=='watchlist_liquidity_unknown' for row in okx.values()),
                newBreakoutEvents=len(matched), originalDecisions=sum(bool(d) for d in selected),
                entryProbeStarted=sum(d.get('entryProbeStarted') is True for d in selected),
                entryBookReturned=sum(d.get('entryBookReturned') is True for d in selected),
                executableQuote=sum('firstExecutableQuote' in d for d in selected),
                paperEntries=sum(d.get('status')=='paper_entry' for d in selected))


def update(study, discovery, series, events, revision, now, clock, fetch, advance, retired=()):
    start = study.setdefault('startedAt', now)
    study.setdefault('rules', dict(initialCashUSDT='1000', minPeers=MIN_PEERS,
        intervalMinutes=60, maxSignalDataAgeMinutes=10, majority='strict; signal asset excluded',
        excludedUsdPegs=sorted(DOLLAR_PEGS), floatingPeerIds=sorted(FLOATING)))
    history = study.setdefault('snapshots', [])
    history[:] = [s for s in history if now-s['end'] <= 5*STEP]
    if 0 <= now-millis(discovery['observedAt']) <= 2*STEP:
        history.append(snapshot(discovery, series, revision, now, study.setdefault('priceHistory', {})))
    accounts = study.setdefault('accounts', {})
    # Each symbol has one book (or failure) and one actual receipt time for the
    # whole comparison round. Slower processing of later arms cannot change a fill.
    receipts = {}
    receipt_at = [now]
    def shared(symbol):
        if symbol not in receipts:
            try:
                pair = fetch(symbol)
            except (OSError, ValueError, IndexError, KeyError, TypeError) as exc:
                pair = exc
            receipts[symbol] = pair, clock()
        pair, receipt_at[0] = receipts[symbol]
        if isinstance(pair, Exception):
            raise pair
        return pair

    summaries = {}
    eligible = [e for e in events if e['type']=='breakout' and 1 <= e['rank'] <= 100
                and start <= millis(e['detectedAt']) <= now]
    for arm in ARMS:
        if arm in retired and arm in accounts:
            continue  # frozen ledger: no new decision, no booking, no new valuation
        account = accounts.setdefault(arm, dict(startedAt=start, cashUSDT='1000', positions={},
                                                 closed=[], decisions={}, feeBpsPerSide='20'))
        accepted = []
        for e in eligible:
            key, asset, at = e['eventId'], e['id'], millis(e['detectedAt'])
            if key in account['decisions']:
                continue
            reason = None
            if arm != ARMS[0] and asset in DOLLAR_PEGS:
                reason = 'usd_peg'
            elif arm == ARMS[2]:
                vote = gate(history, asset, at)
                study.setdefault('breadthDecisions', {})[key] = vote
                if vote['reason'] != 'passed':
                    reason = vote['reason']
            if reason:
                account['decisions'][key] = dict(asset=asset, detectedAt=at, status='skipped', reason=reason)
            else:
                accepted.append(e)
        receipt_at[0] = now
        advance(account, accepted, now, shared, lambda: receipt_at[0], series)
        summaries[arm] = account
    cohort = advance_v2(study, eligible, now, shared, lambda: receipt_at[0], series, advance)
    end = clock()
    fees = advance_v2(study, eligible, now, shared, lambda: receipt_at[0], series, advance, fees=True)
    fees['asOf'] = clock()
    for acc in fees['accounts'].values():
        acc['asOf'] = fees['asOf']
    fees['summary'] = {k:summarize(a) for k,a in fees['accounts'].items()}
    for acc in cohort['accounts'].values():
        acc['asOf'] = end
    cohort['summary'] = {k:summarize(a) for k,a in cohort['accounts'].items()}
    for acc in summaries.values():
        acc['asOf'] = end
    study.update(asOf=end, sourceRevision=revision)
    study.setdefault('summary', {}).update({k:summarize(a) for k,a in summaries.items()})
    scans = study.setdefault('okxScanCoverage', [])
    scan = scan_coverage(discovery, events, accounts['original']['decisions'], revision)
    if not scans or scan['observedAt'] > scans[-1]['observedAt']:
        scans.append(scan)
        del scans[:-288]


# New cohort, separate from the original three accounts. No replay of older signals.
V2 = {'control': (False, None), 'breadth60': (True, None),
      'cost50': (False, 50), 'combined': (True, 50)}


FEE_ARMS = {'lowFee': (False, 50), 'lowFeeStrict': (False, 30), 'makerEntry': (False, 30)}


def advance_v2(study, events, now, fetch, receipt_time, series, advance, *, fees=False):
    if fees:
        cohort = study.setdefault('runnerFees', dict(startedAt=now, accounts={},
            rules=dict(minPeers=MIN_PEERS, initialUSDT=1000, slots=5, ticketUSDT=100,
                       makerEntryBps=8, takerBps=10, makerTTLms=600000,
                       maxRoundTripBps={k:v[1] for k,v in FEE_ARMS.items()})))
    else:
        cohort = study.setdefault('runnerV2', dict(startedAt=now, accounts={},
        rules=dict(minPeers=MIN_PEERS, strongBreadthPct=60, maxRoundTripBps=50,
                   feeBpsPerSide=20, initialUSDT=1000, slots=5, ticketUSDT=100)))
    start = cohort['startedAt']
    for name, (strong, limit) in (FEE_ARMS if fees else V2).items():
        state = cohort['accounts'].setdefault(name, dict(startedAt=start, cashUSDT='1000',
            positions={}, closed=[], decisions={}, feeBpsPerSide='20'))
        options = {}
        if fees:
            state.pop('feeBpsPerSide', None)
            state.update(entryFeeBps=8 if name == 'makerEntry' else 10, exitFeeBps=10)
            options = dict(taker_bps='10', maker=name == 'makerEntry')
        accepted = []
        for event in events:
            key, asset = event['eventId'], event['id']
            at = millis(event['detectedAt'])
            if at < start or key in state['decisions']:
                continue
            vote = study.get('breadthDecisions', {}).get(key, {})
            reason = None
            if asset in DOLLAR_PEGS:
                reason = 'usd_peg'
            elif vote.get('reason') != 'passed':
                reason = vote.get('reason', 'missing_vote')
            elif strong and 5*vote['rising'] < 3*vote['peers']:
                reason = 'breadth_below_60pct'
            if reason:
                state['decisions'][key] = dict(asset=asset, detectedAt=at,
                                               status='skipped', reason=reason)
            else:
                accepted.append(event)
        advance(state, accepted, now, fetch, receipt_time, series, cost_limit_bps=limit, chronological=True, **options)
    return cohort
