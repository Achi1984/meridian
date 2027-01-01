"""Align only actual New York weekend sessions, without filling holes."""
import csv
from datetime import date,timedelta
from hashlib import sha256
import json
from pathlib import Path

HOURLY = 'd08de9e53be973cb776a8b5e9887fc67da5d9acbfc0a08b5287dae16e3aad642'
SOURCE = 'a06f4d5245ec1f9fed69783dd2d85544758bdbafde352f245c1ae240c9f24276'


def load(path,digest):
    raw=Path(path).read_bytes()
    if sha256(raw).hexdigest()!=digest:
        raise ValueError('input changed: '+path)
    return json.loads(raw)


def oi(series,start,end):
    values=[]
    for stamp in (start,end):
        item=series.get(str(stamp))
        if not item or not 0<=stamp-item[0]<=1800 or item[1]<=0:
            return None
        values.append(item[1])
    return values[1]/values[0]-1


def bp(start,end):
    if min(start,end)<=0:
        raise ValueError('price')
    return (end/start-1)*10000


def sunday(series,start,end):
    opened=end+900
    return (series[str(start-3600)][1],series[str(opened)][0],
            series[str(opened+3600)][0],series[str(opened+4*3600)][1])


def monday(future,etf,d):
    fri=str(d-timedelta(days=2))
    mon=str(d+timedelta(days=1))
    return future[fri][1],future[mon][0],etf[mon][0],etf[mon][1]


def save(path,rows):
    with open(path,'w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def main():
    data=load('source.json',SOURCE)
    hour=load('opening.json',HOURLY)
    panels,checks,coverage=[],[],[]
    for day,start,end in data['windows']:
        d=date.fromisoformat(day)
        crypto={}
        for coin in ('BTC','ETH'):
            k=coin+'USDT'
            if day not in data['spot'][k]:
                break
            o,c,qty=data['spot'][k][day]
            crypto[coin.lower()]=bp(o,c)
            crypto[coin.lower()+'_vol']=qty*3600/(end-start)
            crypto[coin.lower()+'_oi']=oi(data['oi'][k],start,end)
        for market,proxy in [('NQ','QQQ'),('ES','SPY')]:
            marks={}
            for panel in ('A','B'):
                if panel=='A' and d.year<2025:
                    continue
                key=dict(panel=panel,market=market,day=day)
                status='ok'
                try:
                    if panel=='A':
                        row=sunday(hour[market+'60'],start,end)
                    else:
                        row=monday(data[market+'=F'],data[proxy],d)
                    prior,opened,entry,exit_px=row
                    gap=bp(prior,opened)
                    marks[panel]=(opened,gap)
                    if len(crypto)<6:
                        status='missing spot'
                    else:
                        panels.append(dict(**key,**crypto,gap=gap,entry=entry,exit=exit_px))
                except KeyError:
                    status='missing market'
                coverage.append(dict(**key,status=status,btc_oi=crypto.get('btc_oi') is not None,
                                     eth_oi=crypto.get('eth_oi') is not None))
            if len(marks)==2:
                checks.append(dict(day=day,market=market,sun_open=marks['A'][0],mon_open=marks['B'][0],
                                  open_diff_bp=bp(marks['A'][0],marks['B'][0]),
                                  gap_diff_bp=marks['B'][1]-marks['A'][1]))
    save('panels.csv',panels)
    save('alignment.csv',checks)
    save('coverage.csv',coverage)


if __name__=='__main__':
    main()
