"""Cross-check M19.121–123 using the independent Claude reference."""
from itertools import product
from regime_flags import flags as reference
from filters125 import flags,cases

def compare(args):
    if flags(*args)!=reference(*args):
        raise ValueError(args)

if __name__=='__main__':
    data=cases()
    for args in data.values():
        compare(args)
    for i,seq in enumerate(product((-.01,0.,.01),repeat=11)):
        compare((*seq[:2],list(seq[2:6]),*seq[6:]))
    print(len(data), 'archive and', i+1, 'synthetic cases matched')
