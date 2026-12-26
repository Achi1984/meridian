"""Unabhängige Ausstiegsreferenz ALGO (M19.58). Nur Offline-Forschung, Standardbibliothek."""

MIN_BARS = 481
DEFAULT_EXIT = 240


def _close_after(b, k):
    """Schluss nach k Minuten (Index k-1)."""
    return float(b[k - 1]["close"])


def _weak_exit(b, ref_open, k):
    c = _close_after(b, k)
    return c < ref_open and c <= _close_after(b, k - 5)


def independent(b):
    if len(b) < MIN_BARS:
        raise ValueError("mindestens %d Minuten erforderlich" % MIN_BARS)
    open0 = float(b[0]["open"])
    out = {}
    for k in (10, 15, 20, 30):
        out["e%d" % k] = k if _weak_exit(b, open0, k) else DEFAULT_EXIT
    # Einstieg verzögert: open bei Index 5, Prüfung bei 25 gegen Schluss nach 20
    out["delay"] = 25 if _weak_exit(b, float(b[5]["open"]), 25) else DEFAULT_EXIT
    c240 = _close_after(b, 240)
    out["extend"] = 480 if (c240 > open0 and c240 > _close_after(b, 210)) else DEFAULT_EXIT
    out["protect"] = DEFAULT_EXIT
    for k in range(30, 236, 5):
        c = _close_after(b, k)
        if (c > open0 and c <= _close_after(b, k - 5)
                and _close_after(b, k - 5) > _close_after(b, k - 10)):
            out["protect"] = k
            break
    return out
