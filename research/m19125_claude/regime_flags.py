"""Unabhängige Regime-Referenz (synthetisch, ohne Daten und Betriebsanbindung)."""
import math


def _num(x, name):
    if isinstance(x, bool) or not isinstance(x, (int, float)):
        raise ValueError(f"{name}: keine Zahl")
    if not math.isfinite(x):
        raise ValueError(f"{name}: nicht endlich")
    return x


def flags(btc, eth, alts, algo, prev_btc, prev_eth, h_btc, h_eth):
    """Liefert (schwach, schwach_und_algo_vorn, erholung) als drei bool."""
    btc, eth, algo = _num(btc, "btc"), _num(eth, "eth"), _num(algo, "algo")
    prev_btc, prev_eth = _num(prev_btc, "prev_btc"), _num(prev_eth, "prev_eth")
    h_btc, h_eth = _num(h_btc, "h_btc"), _num(h_eth, "h_eth")
    if not isinstance(alts, (list, tuple)) or len(alts) != 4:
        raise ValueError("alts: vier Renditen erwartet")
    alts = [_num(a, "alts") for a in alts]
    kriterien = (btc > 0) + (eth > 0) + (sum(a > 0 for a in alts) >= 3)
    schwach = kriterien < 2
    return (
        schwach,
        schwach and algo > max(btc, eth),
        prev_btc + prev_eth < 0 and h_btc > 0 and h_eth > 0,
    )
