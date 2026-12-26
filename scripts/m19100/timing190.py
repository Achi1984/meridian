"""Descriptive execution sensitivity only. Dollar costs are illustrative round trips."""
from public190 import parse,Path,sys
from portfolio120 import write
from decimal import Decimal as D

def audit(rows):
    for year in (2025,2026):
        group=[r for r in rows if r[0].year==year]
        for tag in ('all','same','later'):
            sample=[r for r in group if tag=='all' or (r[0]==r[1])==(tag=='same')]
            if not sample:
                raise ValueError('incomplete')
            gross=sum(r[3] for r in sample)
            yield dict(year=year,subset=tag,trades=len(sample),gross_usd=gross,
                       less_10=gross-10*len(sample),less_20=gross-20*len(sample),
                       gross_per_trade=round(gross/D(len(sample)),4))

if __name__=='__main__':
    write('timing190.csv',list(audit(parse(Path(sys.argv[1]).read_bytes()))))
