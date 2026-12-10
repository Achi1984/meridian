"""Chronological offline BTC DCA learned gate using the rule comparison's paired fills."""
import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
from statistics import fmean, pstdev

FEATURES = ('signedReturn1h', 'signedReturn6h', 'signedReturn24h', 'range24h')
ARMS = ('pullback', 'winner')
TRAIN_START = 1704067200000  # 2024-01-01 UTC
TEST_START = 1735689600000   # 2025-01-01 UTC
TEST_END = 1767225600000     # 2026-01-01 UTC
MIN_TRAIN = 6
START_EQUITY = 1000.0


def features(add):
    vector = add.get('features') or {}
    values = [vector.get(key) for key in FEATURES]
    if any(type(x) not in (int, float) or not math.isfinite(x) for x in values):
        return None
    return values


def solve(matrix, target):
    """Gaussian elimination of the ridge-positive-definite normal matrix."""
    rows = [list(row) + [y] for row, y in zip(matrix, target)]
    for i in range(len(rows)):
        pivot = max(range(i, len(rows)), key=lambda j: abs(rows[j][i]))
        rows[i], rows[pivot] = rows[pivot], rows[i]
        scale = rows[i][i]
        if abs(scale) < 1e-12:
            raise ValueError('singular model')
        rows[i] = [v / scale for v in rows[i]]
        for j, row in enumerate(rows):
            if j != i:
                factor = row[i]
                rows[j] = [v - factor * b for v, b in zip(row, rows[i])]
    return [row[-1] for row in rows]


def checked_add(ep, arm):
    add = ep['arms'][arm]['add']
    if add is not None:
        if not ep['entryAt'] <= add['decisionAt'] <= add['at']:
            raise ValueError('add chronology invalid')
        if ep['exitAt'] is not None and add['at'] > ep['exitAt']:
            raise ValueError('add after exit')
    return add


def fit(episodes, arm):
    cases = []
    skipped = {'unresolved': 0, 'fundingUnverified': 0, 'missingFeatures': 0}
    for episode in episodes:
        if not TRAIN_START <= episode['entryAt'] < TEST_START:
            raise ValueError('training contains an entry outside calendar 2024')
        add = checked_add(episode, arm)
        if add is None:
            continue
        if episode['exitAt'] is None or episode['exitAt'] >= TEST_START:
            skipped['unresolved'] += 1
            continue
        if not verified(episode):
            skipped['fundingUnverified'] += 1
            continue
        values = features(add)
        if values is None:
            skipped['missingFeatures'] += 1
            continue
        y = episode['arms'][arm]['addNet']
        if not math.isfinite(y):
            raise ValueError('nonfinite training label')
        cases.append((values, y))
    model = dict(arm=arm, observations=len(cases), excluded=skipped, features=list(FEATURES),
                 period=[TRAIN_START, TEST_START], penalty=1.0, minimumObservations=MIN_TRAIN)
    n = len(cases)
    if n < MIN_TRAIN:
        return dict(model, status='insufficient')
    columns = list(zip(*(x for x, _ in cases)))
    centers = [fmean(c) for c in columns]
    scales = [pstdev(c) for c in columns]
    z = [[(v-m)/s if s else 0. for v, m, s in zip(x, centers, scales)] for x, _ in cases]
    intercept = fmean(y for _, y in cases)
    gram = [[fmean(row[i]*row[j] for row in z) + (i == j)
             for j in range(len(FEATURES))] for i in range(len(FEATURES))]
    rhs = [fmean(row[i]*(case[1]-intercept) for row, case in zip(z, cases))
           for i in range(len(FEATURES))]
    return dict(model, status='fitted', means=centers, scales=scales, intercept=intercept,
                coefficients=solve(gram, rhs))


def predict(model, add):
    if model['status'] != 'fitted':
        return None, 'insufficient_training'
    x = features(add)
    if x is None:
        return None, 'missing_features'
    z = [(v-m)/s if s else 0. for v, m, s in zip(x, model['means'], model['scales'])]
    score = model['intercept'] + math.fsum(w*v for w, v in zip(model['coefficients'], z))
    return score, 'approve' if score > 0 else 'decline'


def verified(ep):
    # The source adapter supplies this from the baseline's funding evidence.
    return ep['fundingVerified'] is True


def evaluate(episodes, arm, model=None):
    cash = peak = equity = START_EQUITY
    drawdown = starter = adds = open_net = 0.
    trades, decisions = [], []
    rule_refusals = Counter()
    open_count = unverified = 0
    last_exit = TEST_START
    for ep in episodes:
        at, exit_at = ep['entryAt'], ep['exitAt']
        if not TEST_START <= at < TEST_END or last_exit is None or at < last_exit:
            raise ValueError('out-of-order, overlapping or out-of-period holdout entries')
        if exit_at is not None and not at <= exit_at < TEST_END:
            raise ValueError('out-of-period holdout exit')
        last_exit = exit_at
        row = ep['arms'][arm]
        request = row.get('request')
        if request and request['status'] != 'filled':
            rule_refusals[request['reason']] += 1
        add = checked_add(ep, arm)
        allow = False
        if add:
            score, reason = predict(model, add) if model else (None, 'approve')
            allow = reason == 'approve'
            if allow:
                gross = add['starterMarketNotional'] + row['addNotional']
                if gross > min(500., cash + add['starterMarkedNet']) + 1e-7:
                    raise ValueError('add exceeds notional or account equity cap')
            decisions.append(dict(entryAt=at, decisionAt=add['decisionAt'], fillAt=add['at'],
                                  side=ep['side'], features=add['features'], scoreUSDT=score,
                                  decision=reason, ruleIncrementalNetUSDT=row['addNet'],
                                  fundingVerified=verified(ep), closed=exit_at is not None))
        if not verified(ep):
            unverified += 1
        if row['starterNotional'] > cash + 1e-7:
            raise ValueError('entry exceeds account equity')
        marks = row['marks']
        if not marks:
            raise ValueError('missing episode marks')
        previous_mark = at - 1
        for t, initial, incremental in marks:
            if not previous_mark < t < TEST_END or not all(map(math.isfinite,(initial,incremental))):
                raise ValueError('invalid test mark')
            previous_mark = t
            equity = cash + initial + (incremental if allow else 0.)
            peak = max(peak, equity)
            drawdown = max(drawdown, (peak-equity)/peak)
        initial, incremental = row['starterNet'], row['addNet'] if allow else 0.
        if not math.isclose(equity, cash+initial+incremental, abs_tol=1e-7, rel_tol=0.):
            raise ValueError('terminal marked and recorded PnL disagree')
        starter += initial
        adds += incremental
        if exit_at is None:
            open_count += 1
            open_net = initial + incremental
        else:
            trades.append(initial + incremental)
            cash = equity
    winners = sorted((pnl for pnl in trades if pnl>0), reverse=True)[:2]
    return dict(entries=len(episodes), closed=len(trades), open=open_count, decisions=len(decisions),
                approved=sum(x['decision']=='approve' for x in decisions),
                ruleRefusals=dict(rule_refusals),
                declined=sum(x['decision']=='decline' for x in decisions),
                abstained=sum(x['decision'] not in ('approve','decline') for x in decisions),
                fundingUnverifiedEpisodes=unverified, finalEquityUSDT=equity,
                netUSDT=equity-START_EQUITY, realizedUSDT=cash-START_EQUITY, openUSDT=open_net,
                maxDrawdownPct=100*drawdown, starterNetUSDT=starter, addNetUSDT=adds,
                realizedWithoutBestTwoUSDT=math.fsum(trades)-sum(winners),
                decisionsJournal=decisions)


def compare(train, test, stress):
    models = {arm:fit(train,arm) for arm in ARMS}
    result = {'models':models, 'holdout':[TEST_START, TEST_END]}
    for key, episodes in [('standard',test), ('doubleCost',stress)]:
        arms = {'single':evaluate(episodes, 'single')}
        for arm in ARMS:
            baseline = arms[arm] = evaluate(episodes, arm)
            gated = arms[arm+'AI'] = evaluate(episodes, arm, models[arm])
            if not math.isclose(baseline['starterNetUSDT'], gated['starterNetUSDT']):
                raise ValueError('unequal starter exposure in learned pair')
            gated['netVsRuleUSDT'] = gated['netUSDT'] - baseline['netUSDT']
            gated['drawdownVsRulePp'] = gated['maxDrawdownPct'] - baseline['maxDrawdownPct']
        result[key] = arms
    return result


def run(path):
    raw = Path(path).read_bytes()
    base = json.loads(raw)
    resolved = base['evidence']['fundingVerified']
    def period(cost, year):
        return [dict(e, fundingVerified=e.get('fundingVerified', resolved))
                for e in base['scenarios'][cost][str(year)]['episodes']]
    report = compare(period('normal',2024), period('normal',2025), period('doubleCosts',2025))
    for scenario, source_key in [('standard','normal'), ('doubleCost','doubleCosts')]:
        for arm in ('single', *ARMS):
            source = base['scenarios'][source_key]['2025']['summary'][arm]
            replay = report[scenario][arm]
            for a, b in [(source['totalNet'],replay['netUSDT']),
                         (100*source['maxDrawdown'],replay['maxDrawdownPct']),
                         (source['realizedExcludingTwoBest'],replay['realizedWithoutBestTwoUSDT'])]:
                if not math.isclose(a,b,abs_tol=1e-7,rel_tol=0.):
                    raise ValueError(f'control replay differs for {arm} on {scenario}')
    report['marketDataSha256'] = base['evidence']['inputSHA256']
    report['sourceSha256'] = hashlib.sha256(raw).hexdigest()
    report['initialPaperUSDT'] = START_EQUITY
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('baseline', help='baseline comparison result JSON')
    parser.add_argument('output')
    parser.add_argument('--compact', action='store_true',
                        help='omit duplicated rule journals and features available in the source')
    args = parser.parse_args()
    report = run(args.baseline)
    if args.compact:
        for period in ('standard','doubleCost'):
            for account, metrics in report[period].items():
                journal = metrics.pop('decisionsJournal')
                if account.endswith('AI'):
                    metrics['decisionsJournal'] = [
                        {k:x[k] for k in ('decisionAt','side','scoreUSDT','decision','ruleIncrementalNetUSDT')}
                        for x in journal]
    Path(args.output).write_text(json.dumps(report, separators=(',',':'), allow_nan=False)+'\n')
