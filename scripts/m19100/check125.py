"""M19.125 independent weekly check. Realized standalone results, linear blend."""
import csv
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal as D
from pathlib import Path
import sys
from zoneinfo import ZoneInfo

from portfolio120 import algo
from weeks import prepare

LOCK = int(datetime(2027,1,1,tzinfo=ZoneInfo('Europe/Vienna')).timestamp()*1000)
DAY = timedelta(days=1)
INITIAL = D(1000)


def ms(d):
    return int(datetime(d.year,d.month,d.day,tzinfo=timezone.utc).timestamp()*1000)


def reference(path):
    result = {}
    with path.open(encoding='utf-8-sig',newline='') as fh:
        for row in csv.DictReader(fh):
            week = date.fromisoformat(row['week'])
            if week in result or week.weekday()!=0 or ms(week+7*DAY)>LOCK:
                raise ValueError('bad or locked weekly key')
            result[week] = {bp:D(row[f'c{i}_all_alpha']) for i,bp in enumerate([7,14],1)}
            if not all(x.is_finite() for x in result[week].values()):
                raise ValueError('nonfinite value')
    return result


def ledger(items,start,end,bp):
    balance = INITIAL
    fee = D(bp)/10000
    result = defaultdict(D)
    for entry,exit_ms,r7,r14,price in algo(items,ms(start)):
        if not ms(start)<=entry<exit_ms<LOCK:
            raise ValueError('invalid execution time')
        if exit_ms>=ms(end+DAY):
            continue
        lot = 10*D(str(price))
        notional = (min(balance,INITIAL) // (lot*(1+fee)))*lot
        if notional<=0:
            raise ValueError('insufficient funds')
        pnl = notional*D(str(r7 if bp==7 else r14))
        balance += pnl
        day = datetime.fromtimestamp(exit_ms/1000,timezone.utc).date()
        result[day-day.weekday()*DAY] += pnl
    return result


def run(root,source):
    if int(datetime.now(timezone.utc).timestamp()*1000)>=LOCK:
        raise ValueError('year lock')
    data = reference(source)
    raw = prepare(root/'m198out',root/'m194/ALGO_bars.json',root/'m195/paths')
    print('start,end,bp,rule,weeks,net,own_ex5,weekly_dd_pct,both_negative,algo_negative')
    for start in [date(2024,1,1),date(2026,1,5)]:
        for end in [date(2026,11,29),date(2026,11,22)]:
            if (end-start).days%7 != 6:
                raise ValueError('partial week')
            grid = [start+i*7*DAY for i in range(((end-start).days+1)//7)]
            for bp in [7,14]:
                for rule in ['OI','Adaptive']:
                    a = ledger(raw[rule],start,end,bp)
                    vals = [(a[week],data[week][bp]) for week in grid]
                    pnl = [(x+y)/2 for x,y in vals]
                    equity = high = INITIAL
                    dd = D(0)
                    for v in pnl:
                        equity += v
                        high = max(high,equity)
                        dd = max(dd,100*(high-equity)/high)
                    print(start,end,bp,rule,len(grid),round(sum(pnl),6),
                          round(sum(sorted(pnl)[:-5]),6),round(dd,6),
                          sum(x<0 and y<0 for x,y in vals),sum(x<0 for x,y in vals),sep=',')


if __name__=='__main__':
    run(Path(sys.argv[1]) if len(sys.argv)>1 else Path('/tmp'),
        Path(__file__).with_name('m1825_input.csv'))
