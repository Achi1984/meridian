"""Repack the frozen daily inputs of #2303 and hourly Binance archive."""
import csv
import hashlib
import sys
from pathlib import Path
from datetime import date,timedelta


def prepare(path):
    assert hashlib.sha256(path.read_bytes()).hexdigest()=='5df8d902251a0274c1da6a1bbf050cdd01e9fe9189c19ea373c29d6a823ae4c3'
    with path.open() as f:
        daily = {r['day']:r for r in csv.DictReader(f)}
    hours = {}
    with open('hours.csv') as f:
        for coin,kind,t,p in csv.reader(f):
            key = coin,kind,int(t)
            assert key not in hours and float(p)>0
            hours[key] = p
    with open('prices.csv','w',newline='') as f:
        out = csv.writer(f,lineterminator='\n')
        out.writerow(['day','coin','share','ref','enter','exit','rates','marks'])
        d = date(2021,9,1)
        while d<date(2026,12,1):
            t = (d-date(1970,1,1)).days*86400
            row = daily.get(str(d),{})
            for c in ('BTC','ETH','SOL','XRP'):
                ref = row.get(c+'_ref','') or hours.get((c,'ref',t+72000),'')
                marks = '|'.join(hours.get((c,'mark',t+h*3600),'') for h in range(24))
                out.writerow([d,c,row.get('share',''),ref,row.get(c+'_enter',''),
                              row.get(c+'_exit',''),row.get(c+'_rates',''),marks])
            d += timedelta(days=1)


if __name__=='__main__':
    prepare(Path(sys.argv[1]))
