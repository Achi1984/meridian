"""Optional arithmetic validation with Claude reference, see README."""
from netto_r import net_r
from report import collect,score

rows,_=collect(['ledger.txt'])
for r in rows:
    for bp in (8,14,16):
        value = net_r(r['side'],r['entry'],r['exit'],r['stop'],r['funding'],bp/10000)
        assert abs(score(r,bp)-value)<1e-10
print(len(rows)*3,'matched')
