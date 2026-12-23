"""Unabhängige Referenzrechnung (M13.06-10), nur Standardbibliothek.

Reine Formeln, keine Marktdaten, kein Handel. Alle Zahlen in Tests erfunden.
"""

BASE_CAP = 100.0          # USDT Nominal je Signal
RISK_FRACTION = 0.005     # 0,5 % Equity als Stopprisiko
INIT_MARGIN_RATIO = 0.5   # Initialmargin = halbes Nominal (2x Modellhebel)
MAINT_RATIO = 0.05        # 5 % des laufenden Nominals
DAILY_LOSS_LIMIT = 0.03   # 3 % Tagesverlust (UTC)


def short_nominal(equity, stop_distance, cost_rate):
    """min(100, 0.005*Equity / (Stopp + Kosten*(2+Stopp)))."""
    if equity <= 0 or stop_distance <= 0 or cost_rate < 0:
        raise ValueError("equity>0, stop_distance>0, cost_rate>=0 erforderlich")
    risk = RISK_FRACTION * equity / (stop_distance + cost_rate * (2 + stop_distance))
    return min(BASE_CAP, risk)


def short_net(nominal, entry, exit_price, cost_rate, funding=()):
    """Netto eines Shorts.

    nominal * (1 - A/E - c*(1 + A/E) + Summe(rate_i * mark_i / E)).
    funding: Paare (Rate, Mark); positive Rate = Short erhält.
    """
    if entry <= 0 or exit_price <= 0:
        raise ValueError("Preise müssen positiv sein")
    ratio = exit_price / entry
    fund = sum(rate * mark / entry for rate, mark in funding)
    return nominal * (1 - ratio - cost_rate * (1 + ratio) + fund)


def initial_margin(nominal):
    return INIT_MARGIN_RATIO * nominal


def maintenance_margin(nominal, entry, mark):
    """5 % des laufenden Nominals (Nominal skaliert mit mark/entry)."""
    return MAINT_RATIO * nominal * mark / entry


def daily_limit_hit(day_start_equity, current_equity):
    """True bei Verlust >= 3 % des Tagesstarts (Gleichheit löst aus)."""
    if day_start_equity <= 0:
        raise ValueError("day_start_equity muss positiv sein")
    loss = (day_start_equity - current_equity) / day_start_equity
    return loss >= DAILY_LOSS_LIMIT - 1e-12
