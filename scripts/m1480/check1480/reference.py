"""Unabhängige Referenz des Merkmalsfilters (M14.77, Refs #2450)."""
from math import isfinite


def _num(x):
    """Endliche Zahl oder None."""
    if x is None or isinstance(x, bool):
        return None
    try:
        return x if isfinite(x) else None
    except TypeError:
        return None


def policy(age_days, turnover, vol, btc, veto):
    """Gibt (skip, half) als bool zurück. Fehlende/nicht endliche Werte: Bedingung nicht erfüllt."""
    age, turn, v, b = _num(age_days), _num(turnover), _num(vol), _num(btc)
    veto = bool(veto) if veto is not None else False
    low_vol = v is not None and v < 0.05
    skip = (veto and age is not None and age >= 365
            and turn is not None and turn >= 10_000_000 and low_vol)
    high_vol = v is not None and v >= 0.05
    btc_down = b is not None and b <= 0
    half = (veto + btc_down + high_vol) >= 2
    return bool(skip), bool(half)
