"""RE30 unabhängige Referenz: EMA20/EMA50-Kreuz mit Heikin-Ashi-Filter.

Nur Python stdlib. Eingabe: chronologische (open, high, low, close)-Tupel.
Je Kerze ein Tupel (ema_cross_up, filtered_entry, exit):
- ema_cross_up: EMA20 kreuzt EMA50 aufwärts (vorher <=, jetzt >).
- filtered_entry: Kreuz aufwärts, HA close > EMA20 und HA grün (HA close > HA open).
- exit: EMA20 <= EMA50.
EMA rekursiv ab erstem Schluss (Startwert = erster Schluss, alpha = 2/(n+1)).
HA open startet bei (O+C)/2, danach Mittel des vorherigen HA open und HA close.
Die Signale an Kerze i nutzen nur Kerzen 0..i (kein Blick in die Zukunft).
"""

FAST = 20
SLOW = 50


def signals(rows):
    out = []
    ema_f = ema_s = None
    ha_open = ha_close = None
    a_f = 2.0 / (FAST + 1)
    a_s = 2.0 / (SLOW + 1)
    for o, h, l, c in rows:
        if ema_f is None:
            prev_f = prev_s = None
            ema_f = ema_s = float(c)
            ha_open = (o + c) / 2.0
        else:
            prev_f, prev_s = ema_f, ema_s
            ema_f = a_f * c + (1 - a_f) * ema_f
            ema_s = a_s * c + (1 - a_s) * ema_s
            ha_open = (ha_open + ha_close) / 2.0
        ha_close = (o + h + l + c) / 4.0
        cross = prev_f is not None and prev_f <= prev_s and ema_f > ema_s
        entry = cross and ha_close > ema_f and ha_close > ha_open
        out.append((cross, entry, ema_f <= ema_s))
    return out
