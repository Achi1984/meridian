"""Offline cross-check of #2783 A–C. Only needs pandas, numpy and the M19 cache.
M19_DIR names scripts/m19100. M19_CACHE is the root containing m19205 etc.
"""
import hashlib
import io
import os
import time
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(os.environ.get("M19_DIR", "scripts/m19100"))
CACHE = Path(os.environ.get("M19_CACHE", "/tmp"))
ERAS = {"2022-23": ("2022-01-29", "2024-01-01"), "2024-26": ("2024-01-29", "2026-12-01")}
HOUR = 3600000
QUARTER = HOUR // 4
WEEK = 168 * HOUR


def guard():
    if time.time() >= 1798758000:  # 01.01.2027 00:00 Vienna
        raise RuntimeError("holdout locked")


def read(name):
    guard()
    return pd.read_csv(HERE / (name + ".csv"))


def close(actual, expected, tolerance=1e-7):
    np.testing.assert_allclose(actual, expected, rtol=0, atol=tolerance, equal_nan=False)


def weeks(series):
    return series.groupby(pd.to_datetime(series.index, unit="ms", utc=True).strftime("%G-W%V")).sum()


def stats(series):
    changes = series.groupby(level=0).sum()
    equity = np.cumsum(np.r_[1000., changes.to_numpy()])
    drawdown = 100 * (1 - equity / np.maximum.accumulate(equity)).max()
    pooled = weeks(series)
    return [series.sum(), pooled.sort_values().iloc[:-5].sum(), drawdown]


def bounds(era):
    return [pd.Timestamp(t).value // 10**6 for t in ERAS[era]]


def archive(symbol, kind):
    frames = []
    for month in pd.period_range("2022-01", "2026-11", freq="M"):
        guard()
        suffix = "fundingRate" if kind == "fund" else "15m"
        name = f"{symbol}USDT-{suffix}-{month}.zip"
        if kind == "spot":
            paths = [CACHE / d / ("spot-" + name)
                     for d in ("m193/cache", "m195transfer/cache", "m19205")]
        else:
            paths = [CACHE / d / (("perp-" if kind == "perp" else "") + name)
                     for d in ("m19185", "m19190", "m19170", "m195relative/cache", "m193/cache")]
            paths.append(CACHE / "m19210" / name)
        file = next(p for p in paths if p.exists() and p.with_suffix(".zip.CHECKSUM").exists())
        raw = file.read_bytes()
        if hashlib.sha256(raw).hexdigest() != file.with_suffix(".zip.CHECKSUM").read_text().split()[0]:
            raise ValueError(file)
        data = pd.read_csv(io.BytesIO(raw), compression="zip", header=None, skiprows=int(kind != "spot"),
                           usecols=[0, 1, 2] if kind == "fund" else [0, 1, 4, 5])
        stamps = data.pop(0)
        if kind == "spot" and month.year >= 2025:
            stamps = stamps // 1000
        if not (pd.to_datetime(stamps, unit="ms").dt.to_period("M") == month).all():
            raise ValueError(file)
        if kind == "fund":
            if (stamps % (8 * HOUR) >= 1000).any() or (data[1] != 8).any():
                raise ValueError(file)
            stamps = stamps // 1000 * 1000
        elif (stamps % QUARTER).any():
            raise ValueError(file)
        data.index = stamps
        frames.append(data)
    return pd.concat(frames, verify_integrity=True).sort_index()


class Control(unittest.TestCase):
    def test_loss(self):
        phases = read("phase215")
        cover = read("coverage215")
        trends = pd.concat([read(f"trades_{s}205") for s in ("BTC", "ETH", "XRP", "SOL", "ADA", "DOGE")])
        summaries = read("losses215")
        self.assertEqual((len(cover), len(summaries)), (72, 12))
        for row in summaries.itertuples():
            first, end = bounds(row.period)
            all_flows = read(f"flows_{row.venue}_{row.bp}_215")
            self.assertTrue(all_flows.exit_ms.between(first, end, inclusive="left").all())
            frame = read(f"weekly_{row.venue}215").query("bp == @row.bp").set_index("week")
            self.assertTrue(((frame.algo.lt(0) & frame["183"].lt(0)) == frame.both_negative).all())
            for key in [row.base, row.base + "_half"]:
                pnl = all_flows[all_flows.base == key].set_index("exit_ms").pnl
                w = weeks(pnl)
                self.assertFalse(set(w.index) - set(frame.index))
                close(w.reindex(frame.index, fill_value=0), frame[key], 1e-5)
                if key == row.base:
                    close(stats(pnl), [row.net, row.ex5, row.drawdown], 5e-5)
                    losses = w[w < 0]
                    self.assertEqual((len(w), len(losses), w.idxmin()), (row.active, row.loss_weeks, row.worst_week))
                    close([losses.sum(), w.min()], [row.loss_pnl, row.worst], 5e-5)
                    match = "venue == @row.venue & bp == @row.bp & base == @row.base"
                    part = phases.query(match)
                    self.assertEqual(part.exits.sum(), len(pnl))
                    close([part.total.sum(), part.in_loss_weeks.sum()], [row.net, row.loss_pnl], 5e-6)
                    for c in cover.query(match).itertuples():
                        other = trends.query("symbol == @c.symbol & bp == @row.bp & period == @row.period")
                        tw = weeks(other.set_index("exit").pnl)
                        relevant = tw.reindex(losses.index, fill_value=0)
                        close([len(losses), (relevant > 0).sum(), (losses + relevant >= 0).sum(),
                               relevant.sum(), relevant.drop(tw.nlargest(5).index, errors="ignore").sum()],
                              [c.losses, c.positive, c.offset, c.contribution, c.ex5], 5e-5)

    def test_carry(self):
        summary = read("carry220")
        self.assertEqual(len(summary), 16)
        count = 0
        for symbol in ("BTC", "ETH"):
            spot, perp, rates = [archive(symbol, k) for k in ("spot", "perp", "fund")]
            close(rates.index, np.arange(1640995200000, 1796083200000, 8 * HOUR))
            flows = read(f"flows_{symbol}_220")
            for r in summary[summary.symbol == symbol].itertuples():
                start, stop = bounds(r.era)
                fee = r.bp / 1e4
                cash = 1000.
                trades = {}
                components = []
                for funding in rates.index[(rates.index >= start) & (rates.index + WEEK + QUARTER < stop)]:
                    if pd.Timestamp(funding, unit="ms").dayofweek != 0 or funding % (24 * HOUR):
                        continue
                    if r.rule == "positive" and rates.at[funding, 2] <= 0:
                        continue
                    a = funding + QUARTER
                    b = a + WEEK
                    self.assertTrue(min(spot.at[a, 5], spot.at[b, 5], perp.at[a, 5], perp.at[b, 5]) > 0)
                    x, y = spot.at[a, 1], spot.at[b, 1]
                    u, v = perp.at[a, 1], perp.at[b, 1]
                    times = np.arange(funding + 8 * HOUR, b, 8 * HOUR)
                    self.assertEqual(len(times), 21)
                    unit = min(1000., cash) / (2 + 2 * fee)
                    funding_pnl = unit / u * (rates.loc[times, 2] @ perp.loc[times, 1])
                    fees = unit * fee * (2 + y / x + v / u)
                    pair_pnl = unit * (y / x - v / u)
                    basis = unit * ((u - x) - (v - y)) / u
                    trades[b] = pair_pnl + funding_pnl - fees
                    components.append([unit * (y / x - 1), unit * (1 - v / u), basis,
                                       pair_pnl - basis, funding_pnl, fees])
                    cash += trades[b]
                pnl = pd.Series(trades)
                count += len(pnl)
                close(np.sum(components, axis=0), [r.spot_pnl, r.short_pnl, r.basis, r.residual, r.funding, r.fees])
                close([len(pnl), (pnl > 0).sum(), *stats(pnl)], [r.n, r.win_weeks, r.net, r.ex5, r.realized_dd_pct])
                if r.rule == "positive":
                    frozen = flows.query("era == @r.era & bp == @r.bp")
                    close(pnl.index, frozen.exit_ms)
                    close(pnl.index - WEEK, frozen.entry_ms)
                    close(pnl, frozen.net)
        self.assertEqual(count, 1794)

    def test_price(self):
        summary = read("cascade225")
        journal = read("cascadetrades225")
        self.assertEqual((len(summary), len(journal)), (8, 162))
        for symbol in ("BTC", "ETH"):
            spot = archive(symbol, "spot")
            for r in summary[summary.symbol == symbol].itertuples():
                first, stop = bounds(r.period)
                grid = spot.reindex(np.arange(first, stop, QUARTER))
                valid = grid[5].gt(0)
                triggers = grid.index[(grid[4] * 100 <= grid[1] * 97) & valid]
                close([len(grid), (~grid[1].notna()).sum(), (grid[5] == 0).sum(), len(triggers)],
                      [r.slots, r.missing, r.no_volume, r.signals])
                fee = r.bp / 1e4
                cash, flat, trades = 1000., first, {}
                for t in triggers:
                    if t + QUARTER < flat:
                        continue
                    a = t + 2 * QUARTER
                    flat = a + HOUR
                    self.assertTrue(valid[a] and valid[flat])
                    budget = min(1000., cash)
                    spent = budget / (1 + fee)
                    sold = grid.at[flat, 1] / grid.at[a, 1] * spent
                    net = sold * (1 - fee) - budget
                    cash += net
                    trades[flat] = [spent, sold - spent, (spent + sold) * fee, net, cash]
                frozen = journal.query("symbol == @symbol & period == @r.period & bp == @r.bp")
                close(list(trades), frozen.exit_ms)
                close(list(trades.values()), frozen[["notional", "gross", "fees", "pnl", "equity"]])
                pnl = pd.Series({t: values[3] for t, values in trades.items()})
                close([len(pnl), (pnl > 0).sum(), len(weeks(pnl)), len(triggers) - len(pnl), *stats(pnl)],
                      [r.n, r.wins, r.weeks, r.busy, r.net, r.ex5, r.realized_dd_pct])

    def test_algo_liquidation_subset(self):
        guard()
        rows = []
        for file in sorted((CACHE / "m194ctx").glob("*.csv.gz")):
            guard()
            frame = pd.read_csv(file)
            self.assertTrue((frame.timestamp < 1798758000000000).all())
            rows.append(frame)
        liq = pd.concat(rows)
        self.assertEqual(set(liq.symbol), {"ALGOUSDT"})
        self.assertEqual(pd.to_datetime(liq.local_timestamp, unit="us").dt.date.value_counts().sort_index().tolist(),
                         [68, 47, 392, 47, 14])

    def test_book(self):
        books = read("books230").sort_values("ts")
        signals = read("activity170").signal.to_numpy()
        report = read("execution230")
        self.assertEqual((books.ts.nunique(), len(signals), len(report)), (24, 123, 18))
        self.assertLess(books.ts.max(), 1798758000000)
        self.assertGreater(books.ts.min(), max(signals) + 360000)
        data = dict(spread=2e4 * (books.ask - books.bid) / (books.ask + books.bid),
                    sampling_gap=books.ts.diff().dropna())
        for n in (1, 20):
            bid, ask = f"bid{n}_usdt", f"ask{n}_usdt"
            data[bid], data[ask] = books[bid], books[ask]
            data[f"displayed_both_{n}_ge1000"] = books[[bid, ask]].min(axis=1).ge(1000).astype(float)
        for r in report.itertuples():
            if r.sample == "snapshot":
                z = data[r.metric]
                close([len(z), z.min(), z.median(), z.max()], [r.n, r.minimum, r.median, r.maximum], 1e-6)
                if r.unit == "indicator":
                    self.assertEqual(z.sum(), r.total)
            elif r.sample == "archive":
                self.assertEqual(r.n, 0)
                self.assertTrue(np.isnan([r.minimum, r.median, r.maximum, r.total]).all())
            else:
                self.assertEqual((r.n, r.total), (len(signals), 0))


if __name__ == "__main__":
    unittest.main()
