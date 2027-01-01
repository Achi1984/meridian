"""Offline-only checks. Milliseconds UTC, returns as fractions, amounts in quote currency."""
import csv
from math import isfinite
from datetime import datetime, timezone
from collections import Counter

LOCK = 1798758000000  # 2027 Vienna
M = 60000


def check(*values):
    if any(type(x) not in (int, float) or not isfinite(x) for x in values):
        raise ValueError("finite numbers required")


def before(*times):
    if any(type(x) != int or not 0 <= x < LOCK for x in times):
        raise ValueError("invalid or locked time")


class MissingMinutes(ValueError):
    """Retryable coverage gap, never a zero price."""


def minutes(rows, t, now):
    before(t, now)
    if t % (15*M) or not t+7*M <= now < t+15*M:
        raise ValueError("slot")
    required = {t+i*M for i in (-31,-1,*range(7))}
    bars = {}
    for r in rows:
        at = int(r[0])
        before(at)
        if at not in required or r[8] != '1' or at+M > now:
            continue
        if at in bars:
            raise ValueError("duplicate minute")
        o, c, v = map(float,(r[1],r[4],r[5]))
        check(o,c,v)
        if min(o,c)<=0 or v<0:
            raise ValueError("price or volume")
        bars[at] = o,c,v
    if missing := sorted(required-bars.keys()):
        raise MissingMinutes(missing)
    return dict(close=bars[t-M][1], previous=bars[t-31*M][1],
                opens=[bars[j][0] if bars[j][2] else None for j in range(t,t+7*M,M)])


def reference(fetch, clock, t):
    """Injected offline reader. Request 60 rows to cover even the last slot minute."""
    for attempt in range(2):
        now = clock()
        before(t,now)
        if not t+7*M <= now < t+15*M:
            raise ValueError("outside observation")
        rows = fetch(60)
        try:
            return minutes(rows,t,clock())
        except MissingMinutes:
            if attempt:
                raise


def net(gross, turnover, funding, bps):
    check(gross,turnover,funding,bps)
    if min(turnover,bps)<0:
        raise ValueError("cost")
    return gross+funding-turnover*bps/10000


def drawdown(equity):
    if isinstance(equity,(str,bytes)) or not hasattr(equity,"__iter__"):
        raise ValueError("equity sequence")
    peak = result = 0
    for value in equity:
        check(value)
        if value <= 0:
            raise ValueError("nonpositive equity")
        peak = max(peak,value)
        result = max(result, (peak-value)/peak)
    if not peak:
        raise ValueError("empty")
    return result


def marked(cash, positions):
    """Derivatives only. Each tuple = signed size, entry, executable exit mark, exit costs."""
    check(cash)
    for size,entry,mark,cost in positions:
        check(size,entry,mark,cost)
        if min(entry,mark)<=0 or cost<0:
            raise ValueError("mark")
        cash += size*(mark-entry)-cost
    return cash


def compare(signal, symbol, side, expected, paper, books, venue):
    """Quote at decision, not a fill. Caller supplies a single matched paper execution."""
    before(signal)
    if side not in (-1,1):
        raise ValueError("direction")
    valid = []
    for b in books:
        if (b['symbol'],b['venue']) != (symbol,venue):
            continue
        before(b['at'],b['received'])
        if signal-10000 <= b['at'] <= b['received'] <= signal:
            valid.append(b)
    if not valid or paper is None:
        return None
    b = max(valid,key=lambda x:(x['at'],x['received']))
    if (paper['signal'],paper['symbol'],paper['venue'],paper['side']) != (signal,symbol,venue,side):
        raise ValueError("unmatched")
    before(paper['at'])
    price = paper['price']
    check(price,expected,b['bid'],b['ask'])
    if paper['at'] < signal or min(price,expected,b['bid'])<=0 or b['ask']<=b['bid']:
        raise ValueError("execution")
    quote = b['ask' if side==1 else 'bid']
    return dict(delay_ms=paper['at']-signal,vs_model_bp=side*(price/expected-1)*10000,
                vs_quote_bp=side*(price/quote-1)*10000)


def inventory(source, dest, asof):
    before(asof)
    rows = list(csv.reader(source,delimiter=';'))
    title = rows.pop(0)
    seen = set()
    counts = Counter()
    def order(row):
        return row[0], row[4], row[8]=='', -float((row[8] or '0').replace(',','.')), row[1]
    result = []
    for r in sorted(rows,key=order):
        key = (r[0],r[1],r[18])
        if key in seen:
            raise ValueError("duplicate")
        seen.add(key)
        age = None
        if r[2]:
            dt = datetime.fromisoformat(r[2].replace('Z','+00:00'))
            if not dt.tzinfo:
                raise ValueError("timezone")
            ts = int(dt.timestamp()*1000)
            before(ts)
            if ts>asof:
                raise ValueError("future")
            age = (asof-ts)//M
        label = 'unbekannt' if age is None else ('bis 24h' if age<=1440 else 'über 24h')
        counts[label] += 1
        result.append(r+[age,label])
    writer = csv.writer(dest,delimiter=';')
    writer.writerow(title+['Alter min','Datenalter'])
    writer.writerows(result)
    return counts


if __name__ == '__main__':
    import sys
    with open(sys.argv[1],encoding='utf-8-sig') as source, open(sys.argv[2],'x',encoding='utf-8-sig',newline='') as dest:
        print(inventory(source,dest,int(sys.argv[3])))
