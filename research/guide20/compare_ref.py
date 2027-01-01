"""Use flush.py from PR 3598 as cop_ref.py alongside this script."""
import cop_ref as ref
from test_flush20 import setup,H
from flush20 import scan
from itertools import product

cases = 0
for short,wait,level,rate in product((False,True),range(2,8),(94,95,95.01),(-.001,0,.001)):
    bars,oi = setup(wait,short)
    oi[22*H] = level
    source = [ref.Bar(*b,oi.get(b[0]+H)) for b in bars]
    checks = ref.flush_signals(source,[ref.Funding(16*H,rate)])
    actual = [t for t in scan(bars,{16*H:rate},oi)[0] if t['lane']=='flush']
    assert [(t.side,(t.confirmation_index+1)*H) for t in checks]==[(t['side'],t['start']) for t in actual]
    cases += 1
print(cases,'matched')
