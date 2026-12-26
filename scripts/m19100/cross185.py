"""Supply the independent ref185b module on PYTHONPATH."""
from itertools import product
from study185 import LABELS,alloc
import ref185b

for s,f,r in product(LABELS,LABELS,(183,184)):
    if alloc(s,f,r)!=ref185b.alloc(s,f,r):
        raise ValueError((s,f,r))
print('18/18')
