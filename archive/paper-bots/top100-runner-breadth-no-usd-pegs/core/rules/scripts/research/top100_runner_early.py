"""Prospective 15m acceleration alarm versus the logged breakout on identical frozen members."""
from collections import Counter
from datetime import datetime, timezone
from math import isfinite

from top100_runner_coverage import STEP, freeze, millis, positive, update_window
from top100_runner_equity import valuation

PROTOCOL = 'top100-acceleration-v1'
RULE = ('Latest 3 completed five-minute bars gain >=3% from first open, final close above '
        'every close in the preceding 12 bars, and 3-bar quote volume >=2x the preceding '
        '12-bar mean 3-bar volume. One warning per member per frozen 24h window.')


def measured(bars, end):
    """Use only the 15 contiguous completed candles ending at end; never fill a gap."""
    start = end - 15*STEP
    sample = [b for b in bars if type(b[0]) is int and start <= b[0] < end]
    if ([b[0] for b in sample] != list(range(start, end, STEP))
            or any(len(b) < 4 or not positive(b[1]) or not positive(b[2])
                   or type(b[3]) not in (int,float) or not isfinite(b[3]) or b[3]<0 for b in sample)):
        return None
    history, recent = sample[:-3], sample[-3:]
    usual = sum(b[3] for b in history)/4
    if usual <= 0:
        return None
    gain = (recent[-1][2]/recent[0][1]-1)*100
    volume = sum(b[3] for b in recent)/usual
    ceiling = max(b[2] for b in history)
    return dict(passRule=recent[-1][2] >= recent[0][1]*1.03 and recent[-1][2] > ceiling and volume >= 2,
                barEnd=end, referenceClose=recent[-1][2], gain15mPct=gain,
                relativeQuoteVolume=volume, priorHourMaxClose=ceiling)


def same_market(member, series):
    return (member['symbol'] and series.get('quote') == 'USDT'
            and (member['exchange'], member['symbol']) == (series.get('exchange'),series.get('symbol')))


def missing_reason(asset, member, series, source, latest, end):
    if not member['symbol']:
        if asset == 'tether':
            return 'usdtSelfPair'
        market = (latest.get('intervals') or {}).get('market') or {}
        if latest.get('fresh') is True and market.get('symbol'):
            return 'newMappingAfterFreeze'
        cached = source['observations'].get('markets',{}).get(asset,{})
        return 'noCurrentIdentityAttestation' if cached.get('checkedAt') else 'identityNotChecked'
    if not same_market(member,series):
        return 'missingFrozenMarketSeries'
    bars = [b for b in series.get('bars',[]) if end-15*STEP <= b[0] < end]
    if [b[0] for b in bars] != list(range(end-15*STEP,end,STEP)):
        return 'incomplete15BarPanel'
    if all(len(b)>=4 and b[3]==0 for b in bars[:-3]):
        return 'zeroPriorQuoteVolume'
    return 'invalidPriceOrVolume'


def reference_diagnostic(active, source):
    """Replay the STRK example on archived bars, without inventing a publication time or fills."""
    if not active:
        return None
    rows = [r for r in active['runners'] if r['asset']=='starknet']
    if not rows:
        return None
    row = rows[0]
    series = source['observations']['series'].get('starknet', {})
    if not same_market(row, series):
        return None
    start, crossed = active['startAt'], row['firstObservedThresholdAt']
    probes = []
    missing = 0
    for end in range(start+STEP, crossed+STEP, STEP):
        m = measured(series['bars'], end)
        if m is None:
            missing += 1
        elif m['passRule']:
            probes.append(m)
    first = probes[0] if probes else None
    return dict(scope='historical_STRK_example_selected_after_outcome', startAt=start,
                firstObserved20At=crossed, originalObservedSignalAt=row['firstSignalAt'],
                originalMoveAtSignalPct=row['moveAtSignalPct'], idealQualifyingBar=first,
                missingTestWindows=missing, usableAsForwardResult=False)


def compare(window, now):
    start, end = window['startAt'], window['endAt']
    expected = max(0,(min(now,end)-start)//STEP)
    counts = {arm:Counter() for arm in ('breakout','early')}
    details = []
    for asset, member in window['assets'].items():
        closes = member['closes']
        base = member.get('startPrice')
        crossed = next((i for i in range(expected) if base and str(i) in closes
                        and closes[str(i)] >= 1.20*base), None)
        threshold_at = start + (crossed+1)*STEP if crossed is not None else None
        complete = bool(now>=end and base and len(closes)==288)
        warning = member.get('earlyWarning')
        first_gap = next((i for i in range(expected) if str(i) not in closes), None)
        row = dict(asset=asset, rank=member['rank'], symbol=member['symbol'], exchange=member['exchange'],
                   firstMissingCloseAt=start+(first_gap+1)*STEP if first_gap is not None else None,
                   completePriceWindow=complete, breakoutEventId=(member.get('firstBreakoutEventId') if member.get('boundSignalAt')
                                    == member['firstSignalAt'] else None),
                   thresholdAt=threshold_at, breakoutAt=member['firstSignalAt'],
                   earlyAt=warning['observedAt'] if warning else None,
                   observedCloses=len(closes), expectedCloses=expected)
        for arm, at in [('breakout',row['breakoutAt']),('early',row['earlyAt'])]:
            if at is None:
                outcome = 'runnerWithoutRecordedAlarm' if crossed is not None else 'noRecordedAlarm'
            elif threshold_at is not None:
                # A missing earlier close might already have crossed the 20% line.
                prefix = min((at-start)//STEP, crossed)
                prefix_known = all(str(i) in closes for i in range(prefix))
                outcome = ('atOrAfter20' if at >= threshold_at else
                           'before20' if prefix_known else 'timingUnknown')
            elif complete:
                outcome = 'falseAlarmNo20'
            else:
                outcome = 'pendingOrIncomplete'
            row[arm+'Outcome'] = outcome
            counts[arm][outcome] += 1
        if crossed is not None or any(row[k] is not None for k in ('earlyAt','breakoutAt')):
            details.append(row)
    members = window['assets']
    return dict(startAt=start,endAt=end,registrationAt=window['registeredAt'],source=window['rankRevision'],
                members=len(members), unmapped=sum(not m['symbol'] for m in members.values()),
                expectedPriceBars=expected*len(members), observedPriceBars=sum(len(m['closes']) for m in members.values()),
                freshRulePanels=sum(m.get('evaluatedPanels',0) for m in members.values()),
                breakout=dict(counts['breakout']),early=dict(counts['early']), signalsAndRunners=details)


def update(study, source, discovery, events, revision, now, clock, fetch, advance, coverage):
    study.setdefault('protocol', PROTOCOL)
    if study['protocol'] != PROTOCOL:
        raise ValueError('incompatible early-warning protocol')
    account = study.setdefault('account',dict(startedAt=now, cashUSDT='1000',
                               positions={}, closed=[], decisions={}, feeBpsPerSide='20'))
    if 'historicalDiagnostic' not in study:
        diagnostic = reference_diagnostic(coverage.get('active'),source)
        if diagnostic:
            study['historicalDiagnostic'] = dict(diagnostic, sourceRevision=revision)
    window = study.get('active')
    candidates = []
    scan = dict(at=now, sourceAt=millis(discovery['observedAt']), sourceRevision=revision,
                eligiblePanels=0, missingOrUnmapped=0, duplicatePanels=0, warnings=0,
                exclusions={}, missingMembers={}, pendingMappings={}, marketsByVenue={},
                okxEligibleMarkets=0, scanOnlyMarkets=0,
                status='awaitingFreshRanks' if not window else 'outsideForwardWindow')
    if window:
        members = window['assets']
        venues = Counter(m['exchange'] for m in members.values() if m['symbol'])
        scan.update(marketsByVenue=dict(venues), okxEligibleMarkets=venues['okx'],
                    scanOnlyMarkets=sum(n for v,n in venues.items() if v != 'okx'))
        comparable = []
        for e in events:
            m = members.get(e.get('id'))
            market = e.get('market') or {}
            if (m and m['symbol'] and market.get('symbol') == m['symbol']
                    and market.get('exchange') == m['exchange'] and market.get('quote') == 'USDT'):
                comparable.append(e)
        update_window(window,source,comparable,now)
        # Bind the earliest recorded signal to the exact archived order intent. Older
        # active cohorts acquire the ID from the same signed-off market/time match.
        for event in comparable:
            member = members[event['id']]
            if (event.get('type') == 'breakout' and 1 <= event['rank'] <= 100
                    and event.get('eventId') and member['firstSignalAt'] == millis(event['detectedAt'])):
                at = member['firstSignalAt']
                if member.get('boundSignalAt') != at or event['eventId'] < member['firstBreakoutEventId']:
                    member.update(boundSignalAt=at, firstBreakoutEventId=event['eventId'])
        # Decide at actual observation time, never timestamp a reconstructed historical alert.
        bar_end = now//STEP*STEP
        if (window['startAt'] < bar_end <= now < window['endAt']
                and 0 <= now-scan['sourceAt'] <= 2*STEP):
            scan['status'] = 'observed'
            current_assets = {a['id']:a for a in discovery['assets']}
            for asset, m in members.items():
                series = source['observations']['series'].get(asset,{})
                if m.get('lastPanel',0) >= bar_end:
                    scan['duplicatePanels'] += 1
                    continue
                panel = measured(series['bars'], bar_end) if same_market(m, series) else None
                if panel is None:
                    scan['missingOrUnmapped'] += 1
                    latest = current_assets.get(asset,{})
                    reason = missing_reason(asset,m,series,source,latest,bar_end)
                    scan['exclusions'][reason] = scan['exclusions'].get(reason,0)+1
                    scan['missingMembers'][asset] = reason
                    if reason == 'newMappingAfterFreeze':
                        market = latest['intervals']['market']
                        scan['pendingMappings'][asset] = dict(exchange=market['exchange'],
                            symbol=market['symbol'], identitySource=market.get('identitySource'),
                            observedAt=market.get('observedAt'), activates='next_rank_freeze')
                    continue
                scan['eligiblePanels'] += 1
                m['lastPanel'] = bar_end
                m['evaluatedPanels'] = m.get('evaluatedPanels',0)+1
                if not panel['passRule'] or 'earlyWarning' in m:
                    continue
                scan['warnings'] += 1
                m['earlyWarning'] = dict(panel, observedAt=now, source=revision)
                symbol = m['symbol']
                base = symbol.removesuffix('-USDT') if m['exchange'] in ('okx','kucoin') else symbol.removesuffix('USDT')
                candidates.append(dict(eventId=f"early:{window['startAt']}:{asset}",
                                  type='breakout', id=asset, rank=m['rank'], marketStatus='verified',
                                  detectedAt=datetime.fromtimestamp(now/1000,timezone.utc).isoformat(),
                                  market=dict(exchange=m['exchange'],symbol=symbol,base=base,quote='USDT')))
        if now >= window['endAt']:
            study['completed'] = (study.get('completed',[])+[compare(window,now)])[-7:]
            del study['active']
            window = None
    if not window and 0 <= now-millis(discovery['observedAt']) <= 2*STEP:
        candidate = freeze(discovery,now,revision)
        if candidate['assets']:
            window = study['active'] = candidate
            scan['status'] = 'registeredForNextBoundary'
    advance(account,candidates,now,fetch=fetch,current=clock,series=source['observations']['series'])
    decisions = list(account['decisions'].values())
    return dict(protocol=PROTOCOL, rule=RULE, latestScan=scan, asOf=account['asOf'], feeBpsPerSide=account['feeBpsPerSide'],
                startCashUSDT='1000',budgetUSDT='100',slots=5, closed=len(account['closed']),
                open=len(account['positions']), portfolio=valuation(account),
                skippedReasons=dict(Counter(d['reason'] for d in decisions if d['status']=='skipped')),
                executableQuotes=sum('firstExecutableQuote' in d for d in decisions),
                decisions=len(decisions), historicalDiagnostic=study.get('historicalDiagnostic'),
                active=compare(window,now) if window else None, recentCompleted=study.get('completed',[]))
