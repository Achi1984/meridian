"""Offline diagnostic report. No API credentials, network or order interface."""
from pathlib import Path
import csv
import hashlib
import json
from datetime import datetime, timedelta, timezone
import numpy as np
from risk import weekly_risk
from models import models
from regimes import filter_regimes

ROOT = Path(__file__).parent
DIGEST = '0f63e9bc0bd2878b089d6d9cdffcdcfbed1afbb0c21313c6391060f7154f4a5f'


def read_series(path):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != DIGEST:
        raise ValueError('TS41 digest mismatch')
    rows = list(csv.DictReader(data.decode().splitlines()))
    result = {}
    for kind in ['residual', 'raw']:
        selected = [r for r in rows if r['model'] == kind]
        start = datetime(2024, 1, 2, tzinfo=timezone.utc)
        if [datetime.fromisoformat(r['entry']) for r in selected] != [
                start + timedelta(weeks=i) for i in range(53)]:
            raise ValueError('wrong TS41 calendar')
        net, stress, gross, funding, execution = [
            np.array([float(r[k]) for r in selected])
            for k in ['net','stress','gross','funding_paid','execution']]
        if not np.allclose(net, gross-funding-execution, rtol=0, atol=1e-12):
            raise ValueError('accounting mismatch')
        result[kind] = net, net-stress
    return result


def build():
    rng = np.random.default_rng(3261)
    market = rng.normal(0, np.repeat([.01,.03,.01], 120))
    asset = .8 * market + rng.normal(0,.01,len(market))
    rows = filter_regimes(market)
    demo = {k:float(np.mean([r[k] for r in rows])) for k in ['loss','static_loss']}
    report = dict(synthetic_daily=dict(hmm=demo, models=models(asset, market)),
                  source_sha256=DIGEST, historical_weekly={})
    for name, (net, cost) in read_series(ROOT / 'weeks.csv').items():
        stats = weekly_risk(net, cost)
        for key, series in [('base',net),('double_cost',net-cost),
                            ('without_best_five',np.delete(net,np.argsort(-net)[:5]))]:
            curve = np.r_[1., np.cumprod(1+series)]
            stats[key]['end_usd'] = float(1000*curve[-1])
            stats[key]['observed_drawdown'] = float(max(1-curve/np.maximum.accumulate(curve)))
        report['historical_weekly'][name] = stats
    return report


if __name__ == '__main__':
    print(json.dumps(build(), allow_nan=False, sort_keys=True, indent=2))
