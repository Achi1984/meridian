"""M15.74: pre-entry liquidity classification on strictly earlier UTC dates."""

import numpy as np
import pandas as pd


def classify(signals):
    """Return a frame in input order. Each valid prior signal counts once."""
    out = signals.copy()
    days = pd.to_datetime(out["day"], format="%Y-%m-%d", errors="raise")
    if days.isna().any() or (days >= pd.Timestamp("2026-12-01")).any():
        raise ValueError("Missing or out-of-scope signal date")
    depth = pd.to_numeric(out["depth"], errors="coerce").to_numpy(
        dtype=float, na_value=np.nan
    )
    valid = np.isfinite(depth) & (depth > 0)
    n = np.zeros(len(out), dtype=int)
    medians = np.full(len(out), np.nan)
    history = []
    # Assign all rows for the day before adding any of their depths.
    for _, positions in out.groupby(days, sort=True).indices.items():
        n[positions] = len(history)
        if len(history) >= 5:
            medians[positions] = np.median(history)
        history.extend(depth[positions][valid[positions]])
    out["prior_n"] = n
    out["median_prior"] = medians
    out["bucket"] = np.where(
        valid & (n >= 5), np.where(depth >= medians, "deep", "thin"), "unknown"
    )
    return out
