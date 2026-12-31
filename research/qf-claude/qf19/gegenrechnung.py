"""QF19 Gegenrechnung (#3261). Reine Standardbibliothek, deterministisch, keine Marktdaten."""
import random, statistics as st

N, COST = 364, 0.0002
CYC = [0.01, -0.01, 0, 0, 0, 0, 0]
net = [CYC[i % 7] for i in range(N)]            # Auftrag: bereits netto
gross = [r + COST for r in net]                 # Variante: Kosten nicht enthalten -> brutto = netto + Kosten

def comp(xs):
    p = 1.0
    for x in xs: p *= 1 + x
    return p - 1

def maxdd(xs):
    eq = peak = 1.0; dd = 0.0
    for x in xs:
        eq *= 1 + x; peak = max(peak, eq); dd = min(dd, eq / peak - 1)
    return dd

def weeks(xs): return [comp(xs[i:i + 7]) for i in range(0, len(xs), 7)]

def boot(w, n=5000, seed=1):
    rng = random.Random(seed)
    tot = sorted(comp([rng.choice(w) for _ in w]) for _ in range(n))
    return tot[int(.025 * n)], tot[int(.975 * n)]

def report(name, xs):
    w = weeks(xs)
    print(f"== {name}")
    print(f"tage={len(xs)} wochen={len(w)} summe={sum(xs):.6f} gesamt={comp(xs):.6f} maxdd={maxdd(xs):.6f}")
    print(f"wochenrendite min={min(w):.8f} max={max(w):.8f} std={st.pstdev(w):.2e}")
    print(f"tagesstd={st.pstdev(xs):.6f}  wochen-bootstrap 95%={boot(w)}")

report("A netto wie vorgegeben (Kosten enthalten)", net)
net_minus = [r - COST for r in net]
report("B Kosten ein zweites Mal abgezogen (Fehlerfall)", net_minus)
print(f"doppelte Kosten: Differenz Gesamt={comp(net_minus)-comp(net):.6f}, 364*cost={N*COST:.4f}")
report("C brutto = netto + Kosten, dann einmal netto", [g - COST for g in gross])
# Tag-Bootstrap (i.i.d.) zeigt, was Wochenstruktur verschluckt
rng = random.Random(2)
t = sorted(comp([rng.choice(net) for _ in net]) for _ in range(5000))
print(f"tag-iid-bootstrap 95%=({t[125]:.4f}, {t[4875]:.4f})")
