"""QT499 · Teilfüllungsreferenz (#3668). Isolierte Forschung, nur Standardbibliothek."""
import math

SALES_FULL = 1000.0


def partial(sales: float, pnl: float) -> float:
    """Anteiliges PnL in USDT: min(sales / 1000, 1) * pnl."""
    for name, v in (("sales", sales), ("pnl", pnl)):
        if isinstance(v, bool) or not isinstance(v, (int, float)):
            raise ValueError(f"{name} muss float sein")
        if not math.isfinite(v):
            raise ValueError(f"{name} muss endlich sein")
    if sales < 0:
        raise ValueError("sales muss >= 0 sein")
    return min(float(sales) / SALES_FULL, 1.0) * float(pnl)
