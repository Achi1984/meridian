"""Re-read exchange close timestamps and prices separately from the signal path."""
from collections import defaultdict
from datetime import datetime, timezone
from decimal import Decimal
from zipfile import ZipFile
from pathlib import Path
import csv, sys
from features126 import source, START, END


def check(root, journal):
    with journal.open() as f:
        rows=list(csv.DictReader(f))
    need=defaultdict(set)
    for row in rows:
        t=int(row['entry'])
        if not START<=t<END or t%900000:
            raise ValueError('calendar')
        for s in (row['symbol'],'BTC'):
            for end in (t-900000,t-4500000):
                month=datetime.fromtimestamp((end-1)/1000,timezone.utc).strftime('%Y-%m')
                need[s,month].add(end)
    quotes={}
    for (s,m),ends in need.items():
        with ZipFile(source(root,s,m)) as z:
            name,=z.namelist()
            with z.open(name) as f:
                for line in f:
                    r=line.split(b',')
                    end=int(r[6])+1
                    if end>=10**15:
                        end//=1000
                    if end in ends:
                        if (s,end) in quotes or Decimal(r[5].decode())<=0:
                            raise ValueError('bad bar')
                        quotes[s,end]=Decimal(r[4].decode())
    for row in rows:
        t=int(row['entry'])
        a,b=[quotes[s,t-900000]/quotes[s,t-4500000]-1 for s in (row['symbol'],'BTC')]
        if (a<0 and a<b)!=(row['blocked']=='True'):
            raise ValueError('decimal flag')
        if max(abs(float(a)-float(row['asset'])),abs(float(b)-float(row['btc'])))>1e-12:
            raise ValueError('decimal return')
    print(len(rows),'rows checked against',len(quotes),'unique closes')


if __name__=='__main__':
    check(*map(Path,sys.argv[1:]))
