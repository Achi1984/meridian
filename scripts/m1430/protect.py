"""M14.29, #2420. Matched 1,000 USDT long signals, no portfolio limits.
Drawdown is on aggregate PnL by entry time. ex5 excludes top ISO entry
weeks per variant. No intrabar stop fills or trade recycling.
"""
from datetime import datetime
from pathlib import Path
import csv
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'m1415'))
from study import BAR, load, scan, net, summarize


def remaining_exit(b,i,extended):
    if not extended:
        return 16
    # Inspect only closes following the 4h decision. The earliest fill is
    # at 4h15, not at the entry price. Close number 32 has the same 8h exit.
    for n in range(17,32):
        if b[i+n-1][3]<b[i][0]:
            return n
    return 32


def split(b,r,i,n,fee):
    # Split the original quantity, including all fees and accrued funding.
    return .5*(net(b,r,i,16,fee)+net(b,r,i,n,fee))


def events(root):
    current=None
    for x in scan(root):
        if not x['accept']:
            continue
        key=(x['coin'],x['entry'][:7])
        if key!=current:
            start,b,r=load(root,*key)
            current=key
        t=int(datetime.fromisoformat(x['entry']).timestamp())*1000
        i=(t-start)//BAR
        n=remaining_exit(b,i,x['longer'])
        x['early']=16<n<32
        for prefix,fee in [('',.0007),('stress_',.0014)]:
            if abs(split(b,r,i,32 if x['longer'] else 16,fee)-x[prefix+'half'])>1e-7:
                raise ValueError('half exit mismatch')
            x[prefix+'protect']=split(b,r,i,n,fee)
        yield x


def report(data):
    if len(data)!=871 or round(sum(x['dynamic'] for x in data),2)!=1959.21:
        raise ValueError('reference mismatch')
    for period in ('2025','2026','all'):
        sample=[x for x in data if period in ('all',x['year'])]
        for k in ('dynamic','half','protect'):
            yield dict(period=period,extended=sum(x['longer'] for x in sample),
                       early=sum(x['early'] for x in sample) if k=='protect' else 0,
                       **summarize(sample,k))


if __name__=='__main__':
    rows=list(report(list(events(Path(sys.argv[1])))))
    with open('protect.csv','w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
