"""ECO04. Nur künstliche Kontrollreihen. Keine Freigabe und keine Dateieingabe."""
import json
import math
import random
import sys

N, B, Q = 216, 1999, 1/6
SEED = 41005


def _indices(rng, n, q):
    """Gemeinsame Zeilenfolge für die ganze Familie."""
    i = rng.randrange(n)
    yield i
    for _ in range(1, n):
        i = rng.randrange(n) if rng.random() < q else (i+1) % n
        yield i


def _variance(x, q):
    """Bedingte Varianz von sqrt(n) mal Bootstrap-Mittelwert."""
    n = len(x)
    mean = math.fsum(x)/n
    z = [v-mean for v in x]
    var = math.fsum(v*v for v in z)/n
    for lag in range(1, n):
        weight = ((n-lag)*(1-q)**lag + lag*(1-q)**(n-lag))/n
        cov = math.fsum(z[i]*z[i+lag] for i in range(n-lag))/n
        var += 2*weight*cov
    if not math.isfinite(var) or var <= 0:
        raise ValueError('Unbrauchbare Varianz')
    return var


def _shift(t, n):
    """Verbleibender standardisierter Erwartungswert nach Hansen."""
    return t if t < -math.sqrt(2*math.log(math.log(n))) else 0.


def _stepdown(observed, centered):
    """Einseitig, unstudentisiert. Größere Mittelwerte sprechen gegen H0."""
    order = sorted(range(len(observed)), key=observed.__getitem__, reverse=True)
    adjusted = [0.]*len(order)
    previous = 0.
    for j, k in enumerate(order):
        hits = sum(max(row[i] for i in order[j:]) >= observed[k] for row in centered)
        previous = max(previous, (hits+1)/(len(centered)+1))
        adjusted[k] = previous
    return adjusted


def _fixture():
    rng = random.Random(SEED)
    common = 0.
    for _ in range(N):
        common = .55*common+rng.uniform(-1, 1)
        yield tuple(common+rng.uniform(-1, 1)+d for d in (0., -.8, .45))


def demo():
    data = list(_fixture())
    means = [math.fsum(x)/N for x in zip(*data)]
    scale = [math.sqrt(N/_variance(x, Q)) for x in zip(*data)]
    t = [m*s for m, s in zip(means, scale)]
    shifts = [_shift(v,N) for v in t]
    rng = random.Random(SEED+1)
    centered = []
    hits = 0
    for _ in range(B):
        sample = (data[i] for i in _indices(rng,N,Q))
        row = tuple(math.fsum(x)/N-m for x,m in zip(zip(*sample),means))
        centered.append(row)
        top = max(s*v+b for s,v,b in zip(scale,row,shifts))
        hits += max(0.,top) >= max(0.,*t)
    return dict(state="LOCKED", synthetic=True, n=N, draws=B, mean_block=1/Q,
                spa_consistent=(hits+1)/(B+1), rw_basic=_stepdown(means,centered),
                stationary_se=[round(math.sqrt(math.fsum(v*v for v in x)/B), 6)
                               for x in zip(*centered)])


if __name__ == "__main__":
    if len(sys.argv) != 1:
        raise SystemExit("Keine Eingaben zulässig")
    print(json.dumps(demo(), allow_nan=False))
