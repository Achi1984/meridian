"""BTC51–60. Fixed offline comparison of nested forecasts, no trading interface."""
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
import argparse
import csv
import json
import time
import io

import numpy as np
import pandas as pd

MINUTE = 60_000
DAY = 1440 * MINUTE
START = int(datetime(2027, 1, 3, tzinfo=timezone.utc).timestamp()) * 1000
CUT = START + 30 * DAY
END = CUT + 60 * DAY
MIN_COUNT = 1368
DRAWS = 10_000
SEED = 3526
FEATURES = ['algo_ofi', 'btc_ofi']
TARGETS = ['algo_net', 'btc_net']
FIELDS = ['minute', *FEATURES, *TARGETS, 'exit_ms', 'valid']
MODELS = {
    'primary': ('algo_net', 'algo_ofi', 'btc_ofi'),
    'reverse': ('btc_net', 'btc_ofi', 'algo_ofi'),
    'lag24h': ('algo_net', 'algo_ofi', 'btc_previous_day')
}


def day_name(ms):
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc).date().isoformat()


def load(path, fit_only=False):
    with open(path, newline='', encoding='utf-8') as stream:
        reader = csv.reader(stream, strict=True)
        header = next(reader, [])
        if 'minute' not in header:
            raise ValueError('minute missing')
        col = header.index('minute')
        buffer = io.StringIO()
        writer = csv.writer(buffer)
        writer.writerow(header)
        for row in reader:
            if len(row) != len(header):
                raise ValueError('ragged CSV')
            if fit_only and int(row[col]) >= CUT:
                break
            writer.writerow(row)
        buffer.seek(0)
    if not set(FIELDS).issubset(header) or len(header) != len(set(header)):
        raise ValueError('missing or duplicate columns')
    raw = pd.read_csv(buffer, dtype=str, keep_default_na=False, index_col=False)
    if not raw.minute.str.fullmatch('[0-9]{13}').all():
        raise ValueError('minute requires integer UTC milliseconds')
    if not raw.valid.isin(['0', '1']).all():
        raise ValueError('valid must be 0 or 1')
    raw.minute = raw.minute.astype('int64')
    if (not raw.minute.is_monotonic_increasing or not raw.minute.is_unique
            or not raw.minute.between(START, END - MINUTE).all()
            or (raw.minute % MINUTE != 0).any()):
        raise ValueError('invalid, duplicate or out-of-order minute')
    valid = raw.valid == '1'
    if not raw.loc[valid, 'exit_ms'].str.fullmatch('[0-9]{13}').all():
        raise ValueError('valid row without exit time')
    a = raw.loc[valid, FIELDS].set_index('minute').drop(columns='valid').astype(float)
    if not np.isfinite(a.values).all() or (a.exit_ms < a.index + MINUTE).any():
        raise ValueError('nonfinite value or exit before 60 seconds')
    grid = pd.Index(np.arange(START, END, MINUTE), name='minute')
    frame = a.reindex(grid)
    frame['reported'] = grid.isin(raw.minute)
    # Exact timestamp alignment. Dropped records cannot shorten a one-day lag.
    frame['btc_previous_day'] = frame.btc_ofi.shift(1440)
    return frame


def audit(frame):
    days = np.arange(START, END, DAY)
    def count(mask):
        return np.asarray(mask, dtype=int).reshape(90, 1440).sum(axis=1)
    valid = frame.exit_ms.notna()
    cutoff = np.where(frame.index < CUT, CUT, END)
    crosses = valid & (frame.exit_ms >= cutoff)
    primary = valid & ~crosses
    lag = primary & frame.btc_previous_day.notna()
    table = pd.DataFrame({
        'day': [day_name(d) for d in days],
        'split': np.where(days < CUT, 'fit', 'test'),
        'missing': count(~frame.reported),
        'invalid': count(frame.reported & ~valid),
        'embargo': count(crosses),
        'paired': count(primary),
        'lag_pairs': count(lag)
    })
    table['sufficient'] = (table.paired >= MIN_COUNT) & (
        (table.lag_pairs >= MIN_COUNT) | (days == START))
    return table, {'primary': primary, 'reverse': primary, 'lag24h': lag}


def ols(frame, response, predictors):
    x = np.column_stack((np.ones(len(frame)), frame[predictors].to_numpy()))
    coef, _, rank, _ = np.linalg.lstsq(x, frame[response].to_numpy(), rcond=None)
    if rank != x.shape[1] or not np.isfinite(coef).all():
        raise ValueError('singular fit: '+response+' '+str(predictors))
    return coef


def forecast(frame, predictors, coef):
    return coef[0] + frame[predictors].to_numpy() @ coef[1:]


def interval(sums, counts):
    """Resample 60 paired UTC days, reweight by the actual observations per day."""
    sums = np.asarray(sums, float)
    counts = np.asarray(counts, int)
    if sums.shape != (60,) or counts.shape != (60,) or (counts < MIN_COUNT).any():
        raise ValueError('missing test day')
    rng = np.random.default_rng(SEED)
    ids = rng.integers(0, 60, size=(DRAWS, 60))
    deltas = sums[ids].sum(axis=1) / counts[ids].sum(axis=1)
    return np.quantile(deltas, [.025, .975]).tolist()


def freeze(frame):
    coverage, masks = audit(frame)
    if not coverage.sufficient.iloc[:30].all():
        raise ValueError('incomplete training days')
    fit = frame.loc[masks['primary'] & (frame.index < CUT), FEATURES + TARGETS + ['exit_ms']]
    digest = sha256(fit.to_csv(float_format='%.17g').encode()).hexdigest()
    models = {}
    for name, (y, own, extra) in MODELS.items():
        training = frame.loc[masks[name] & (frame.index < CUT)]
        models[name] = [ols(training, y, [own]).tolist(), ols(training, y, [own, extra]).tolist()]
    return dict(training_sha256=digest, code_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                coefficients=models)


def compare(frame, mask, spec, coefficients):
    target, own, extra = spec
    training = frame.loc[mask & (frame.index < CUT)]
    test = frame.loc[mask & (frame.index >= CUT)]
    if training.exit_ms.max() >= CUT or test.exit_ms.max() >= END:
        raise ValueError('cross-boundary label')
    a, b = [np.asarray(c, float) for c in coefficients]
    truth = test[target].to_numpy()
    loss_a = (truth - forecast(test, [own], a)) ** 2
    loss_b = (truth - forecast(test, [own, extra], b)) ** 2
    delta = loss_a - loss_b
    day = ((test.index.to_numpy() - CUT) // DAY).astype(int)
    counts = np.bincount(day, minlength=60)
    sums = np.bincount(day, weights=delta, minlength=60)
    lo, hi = interval(sums, counts)
    return dict(target=target, own=own, extra=extra,
                fit_n=len(training), test_n=len(test),
                baseline_coefficients=a.tolist(), extended_coefficients=b.tolist(),
                baseline_mse=float(loss_a.mean()), extended_mse=float(loss_b.mean()),
                delta_mse=float(delta.mean()), ci95=[lo, hi],
                positive_days=int(np.sum(sums > 0)),
                outcome='lower_error' if lo > 0 else 'higher_error' if hi < 0 else 'inconclusive')


def evaluate(frame, manifest):
    coverage, masks = audit(frame)
    result = dict(start=day_name(START), split=day_name(CUT), end_exclusive=day_name(END),
                  seed=SEED, draws=DRAWS, failed_days=int((~coverage.sufficient).sum()),
                  status='inconclusive')
    if result['failed_days']:
        result['reason'] = 'coverage'
        return result, coverage
    try:
        recomputed = freeze(frame)
        for field in ('training_sha256', 'code_sha256'):
            if manifest[field] != recomputed[field]:
                raise ValueError(field+' changed')
        for name in MODELS:
            for i in range(2):
                if not np.allclose(manifest['coefficients'][name][i],
                                   recomputed['coefficients'][name][i], rtol=1e-10, atol=1e-14):
                    raise ValueError('fit was changed')
        details = {name: compare(frame, masks[name], spec, manifest['coefficients'][name])
                   for name, spec in MODELS.items()}
    except ValueError as exc:
        result['reason'] = str(exc)
        return result, coverage
    result['models'] = details
    result['status'] = details['primary']['outcome']
    if result['status'] == 'lower_error' and details['lag24h']['outcome'] == 'lower_error':
        result.update(status='inconclusive', reason='lagged control also improves')
    return result, coverage


def fit(path, lock):
    now = time.time_ns() // 1_000_000
    if not CUT <= now < END:
        raise ValueError('training freeze outside window')
    manifest = freeze(load(path, fit_only=True))
    manifest['frozen_ms'] = now
    with Path(lock).open('x') as file:
        json.dump(manifest, file, indent=2, allow_nan=False)


def final(path, lock, output):
    if time.time_ns() // 1_000_000 < END:
        raise ValueError('test interval not closed')
    source = Path(path)
    digest = sha256(source.read_bytes()).hexdigest()
    raw = Path(lock).read_bytes()
    manifest = json.loads(raw)
    if not CUT <= manifest['frozen_ms'] < END:
        raise ValueError('invalid fit timestamp')
    result, coverage = evaluate(load(source), manifest)
    result['lock_sha256'] = sha256(raw).hexdigest()
    if digest != sha256(source.read_bytes()).hexdigest():
        raise ValueError('input changed')
    result['input_sha256'] = digest
    result['code_sha256'] = sha256(Path(__file__).read_bytes()).hexdigest()
    data = json.dumps(result, indent=2, allow_nan=False)
    root = Path(output)
    root.mkdir(exist_ok=False)
    coverage.to_csv(root / 'coverage.csv', index=False)
    (root / 'result.json').write_text(data + '\n', encoding='utf-8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', choices=['fit', 'final'])
    parser.add_argument('csv')
    parser.add_argument('lock')
    parser.add_argument('new_output_directory', nargs='?')
    args = parser.parse_args()
    if args.stage == 'fit' and not args.new_output_directory:
        fit(args.csv, args.lock)
    elif args.stage == 'final' and args.new_output_directory:
        final(args.csv, args.lock, args.new_output_directory)
    else:
        parser.error('fit requires CSV and new lock, final also requires new output directory')
