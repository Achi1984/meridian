"""WS11–19. Offline point-in-time event studies. All timestamps UTC.
No downloads or order placement. Source adapters must provide first-seen
timestamps (max of publication and ingestion), never retrospectively dated
records. One immutable event per ID. Supply data only through 2026.
"""
from pathlib import Path
import numpy as np
import pandas as pd


def _check(df, times, numeric=(), key=()):
    df = df.copy()
    if df.isna().any().any():
        raise ValueError("incomplete records")
    for col in times:
        df[col] = pd.to_datetime(df[col], utc=True, format="mixed")
        if df[col].isna().any() or (df[col].dt.year >= 2027).any():
            raise ValueError("invalid or locked date")
    for col in numeric:
        df[col] = pd.to_numeric(df[col], errors="raise")
        if not np.isfinite(df[col]).all():
            raise ValueError(col)
    if key and df.duplicated(list(key)).any():
        raise ValueError("ambiguous timestamp or key")
    return df


def finbert(news, directory):
    """WS11. English news(symbol,event_id,seen,text), local ProsusAI model.
    Returns signed probability spread. For historic use verify model training
    cutoff against study dates and supply archived text only.
    """
    df = _check(news, ["seen"], key=["symbol", "event_id"])
    path = str(Path(directory).resolve(strict=True))
    from transformers import AutoTokenizer, AutoModelForSequenceClassification
    import torch
    tok = AutoTokenizer.from_pretrained(path, local_files_only=True)
    model = AutoModelForSequenceClassification.from_pretrained(
        path, local_files_only=True, use_safetensors=True).eval()
    labels = {v.lower(): k for k, v in model.config.id2label.items()}
    with torch.inference_mode():
        values = []
        for text in df.text:
            batch = tok(text, return_tensors="pt", truncation=True, max_length=512)
            p = model(**batch).logits.softmax(-1)[0]
            values.append(float(p[labels["positive"]] - p[labels["negative"]]))
    return df.assign(sentiment=values)


def signals(news, osiris, quotes):
    """WS12–15. news(symbol,event_id,seen,sentiment), normalized Osiris
    (symbol,event_id,received), quotes(symbol,at,mid) exact minute UTC snapshots.
    Measure from first full minute after both feeds to 15 min later. No fills
    assumed. Missing quotes yield no signal. Use only after decision timestamp.
    Filter vetoes directional trades against strong news except when contradicted
    by price or after a large aligned move. Contrarian hypotheses are separate.
    """
    key = ["symbol", "event_id"]
    a = _check(news, ["seen"], ["sentiment"], key)
    b = _check(osiris, ["received"], key=key)
    q = _check(quotes, ["at"], ["mid"], ["symbol", "at"])
    if (q.mid <= 0).any() or (a.sentiment.abs() > 1).any():
        raise ValueError("bad market data or sentiment")
    x = a.merge(b, on=key, validate="1:1")
    x["start"] = x[["seen", "received"]].max(axis=1).dt.floor("min") + pd.Timedelta(minutes=1)
    x["decision"] = x.start + pd.Timedelta(minutes=15)
    x = x[x.decision.dt.year < 2027].copy()
    prices = q.set_index(["symbol", "at"]).mid
    def lookup(col):
        return prices.reindex(pd.MultiIndex.from_arrays([x.symbol, x[col]])).to_numpy()
    x["reaction"] = lookup("decision") / lookup("start") - 1
    aligned = np.sign(x.sentiment) * x.reaction
    strong = x.sentiment.abs() >= .5
    x["divergence"] = strong & (aligned < .001 - 1e-12)
    x["overreaction"] = strong & (aligned >= .01 - 1e-12)
    fade = x.divergence | x.overreaction
    x["fade_side"] = np.where(fade, -np.sign(x.sentiment), 0)
    direction = np.where(fade, -x.sentiment, x.sentiment)
    x["allow_long"] = x.reaction.notna() & (direction > -.5)
    x["allow_short"] = x.reaction.notna() & (direction < .5)
    return x


def scan(bars, forms, estimates, holdings):
    """WS16–19. bars(symbol,sector,open_at,close_at,open,close,benchmark)
    one row per eligible session, aligned total-return prices, benchmark close.
    forms(symbol,seen,owner,code) net of amendments known then, code P only.
    estimates(symbol,seen,period,eps) immutable consensus snapshots by fixed
    fiscal period. holdings(sector,seen,quarter,weight) published comparable
    13F cohort sector fractions, quarter YYYY-Qn, one release per quarter.
    Provide full histories, delisted names and point-in-time sector membership.
    Results include individual flags and intersection. Absent evidence fails.
    """
    bars = _check(bars, ["open_at", "close_at"], ["open", "close", "benchmark"],
                  ["symbol", "close_at"]).sort_values(["symbol", "close_at"])
    f = _check(forms, ["seen"])
    e = _check(estimates, ["seen"], ["eps"], ["symbol", "seen", "period"]).sort_values("seen")
    h = _check(holdings, ["seen"], ["weight"], ["sector", "quarter"]).sort_values("seen")
    if ((bars[["open", "close", "benchmark"]] <= 0).any().any()
            or (bars.open_at >= bars.close_at).any()
            or (bars.open_at <= bars.groupby("symbol").close_at.shift()).any()
            or not h.weight.between(0, 1).all()):
        raise ValueError("invalid session or weight")
    g = bars.groupby("symbol")
    bars["strength"] = bars.close / g.close.shift(20) > bars.benchmark / g.benchmark.shift(20)
    flags = []
    for row in bars.itertuples():
        t = row.close_at
        start = t - pd.Timedelta(days=30)
        buyers = f[(f.symbol == row.symbol) & (f.code == "P") & f.seen.between(start, t)]
        revisions = e[(e.symbol == row.symbol) & e.seen.between(start, t)]
        by_period = revisions.groupby("period").eps
        weights = h[(h.sector == row.sector) & (h.seen <= t)].sort_values("quarter")
        rotation = False
        if len(weights) >= 2:
            prev, last = weights.iloc[-2], weights.iloc[-1]
            rotation = (last.seen >= t - pd.Timedelta(days=120)
                        and pd.Period(last.quarter, freq="Q") == pd.Period(prev.quarter, freq="Q") + 1
                        and last.weight > prev.weight)
        flags.append((buyers.owner.nunique() >= 2, (by_period.last() > by_period.first()).any(), rotation))
    cols = ["insiders", "revision", "rotation"]
    bars[cols] = pd.DataFrame(flags, index=bars.index, columns=cols)
    bars["candidate"] = bars[cols + ["strength"]].all(axis=1)
    return bars


def outcomes(screen):
    """Separate forward labels for all screened sessions, long only.
    Entry next session open, exit at close of nth session. Missing exits remain
    NaN and need delisting review. Independent events, not portfolio returns.
    """
    x = _check(screen, ["open_at", "close_at"], ["open", "close"],
               ["symbol", "close_at"]).sort_values(["symbol", "close_at"])
    g = x.groupby("symbol")
    labels = x[["symbol", "close_at"]].copy()
    labels["entry"] = g.open_at.shift(-1)
    for n in (5, 10, 20, 60):
        labels[f"exit_{n}"] = g.close_at.shift(-n)
        gross = g.close.shift(-n) / g.open.shift(-1)
        for bp in (10, 20):
            labels[f"net_{n}_{bp}bp"] = gross * (10000 - bp) / (10000 + bp) - 1
    return labels
