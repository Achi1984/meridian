"""Optional external checks. See README for the two pinned source files."""
from math import isclose
from confirm import data
from feature import flags
from parts import parts
from gt110 import components

rows=data()
for t in rows:
    assert flags(*t['args'])==(t['dist'],t['vol'])
    a,b,c,d=components(t)
    for bp in (8,16):
        got=parts(t['side'],t['entry'],t['exit'],t['stop'],t['funding'],bp)
        expected=(a,b,(c+d)*bp/8)
        assert len(got)==3 and all(isclose(u,v,abs_tol=1e-10) for u,v in zip(expected,got))
print(len(rows),'flag pairs and',len(rows)*2,'decompositions matched')
