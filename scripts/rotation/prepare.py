"""Preserve timestamped funding observations and daily open prices."""
import csv
import json
from pathlib import Path
from collect import DAYS


def main():
    markets = ['BTC','ETH','SOL','XRP']
    files = {m:json.loads(Path(m+'USDT.json').read_text()) for m in markets+['BTCDOM']}
    context = json.loads(Path('context.json').read_text())
    for day,asset,kind,values in map(json.loads,Path('patches.jsonl').read_text().splitlines()):
        row = files[asset].setdefault(day,{})
        names = ({7500:'exit',72000:'ref',72300:'enter'} if kind=='klines'
                 else {0:'mark',7200:'mark02',79200:'mark22'})
        for t,price in values.items():
            row.setdefault(names[int(t)],price)
    with open('daily.csv','w',newline='') as f:
        out = csv.writer(f,lineterminator='\n')
        keys = ['ref','enter','exit','oi','mark','mark02','mark22','rates']
        out.writerow(['day','share','proxy','stable']+[m+'_'+k for m in markets for k in keys])
        for day in DAYS:
            ctx = context.get(day,{})
            row = [day,ctx.get('share'),files['BTCDOM'].get(day,{}).get('proxy'),ctx.get('stable')]
            for m in markets:
                r = files[m].get(day,{})
                row.extend(r.get(k) for k in keys[:-1])
                row.append('|'.join(':'.join(map(str,x)) for x in sorted(r.get('rates',[]))))
            out.writerow(row)


if __name__=='__main__':
    main()
