"""Relative Stärke einer Münze gegenüber BTC und ETH (rein synthetisch)."""

import math


def _check(name, value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name}: keine Zahl")
    if not math.isfinite(value):
        raise ValueError(f"{name}: nicht endlich")


def strength(coin, btc, eth):
    """Gibt (coin > btc, coin > eth, beide strikt) für 24h-Renditen als Dezimalzahl zurück."""
    for name, value in (("coin", coin), ("btc", btc), ("eth", eth)):
        _check(name, value)
    over_btc = coin > btc
    over_eth = coin > eth
    return (over_btc, over_eth, over_btc and over_eth)
