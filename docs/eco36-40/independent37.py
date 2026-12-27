"""ECO37: first published transaction crossing the recorded WLD threshold
in its exit candle, UTC milliseconds. A print is not an execution receipt.
The OKX trade ZIP filenames use UTC+8 calendar dates.
"""
from collections import defaultdict
from datetime import datetime, timezone, timedelta
from decimal import Decimal as D
from hashlib import sha256
from pathlib import Path
import json
import sys
import zipfile

BASE=Path(__file__).resolve().parents[1]
BAR=1800000
ZONE=timezone(timedelta(hours=8))

def run(folder):
    raw=(BASE/'input/wld.json').read_bytes()
    if sha256(raw).hexdigest()!='ae9f62e5448d3a51b3284f0caafb8680131c052eaae8bcfd61b241240dab1a0e':
        raise ValueError('WLD snapshot mismatch')
    records=json.loads(raw,parse_float=D)['accounts']['baseline']['ledger']
    output=dict.fromkeys(range(1,len(records)+1))
    by_day=defaultdict(dict)
    for n,r in enumerate(records,1):
        if r['reason']=='time':
            continue
        change={'stop':D('-.02'),'target':D('.06')}[r['reason']]*r['side']
        level=r['entry_fill']*(1+change)
        start=r['exit_bar_ms']
        day=datetime.fromtimestamp(start/1000,ZONE).date()
        if start%BAR or day.year!=2026 or day.month!=12 or start in by_day[day]:
            raise ValueError('unexpected WLD bar')
        by_day[day][start]=(n,level,change>0)
    for day,bars in by_day.items():
        name=f'WLD-USDT-SWAP-trades-{day}'
        with zipfile.ZipFile(Path(folder)/(name+'.zip')) as z:
            csv=z.read(name+'.csv').splitlines()
        if csv[0].split(b',')[:6]!=[b'instrument_name',b'trade_id',b'side',b'price',b'size',b'created_time']:
            raise ValueError('unexpected tape schema')
        lower=int(datetime.combine(day,datetime.min.time(),ZONE).timestamp()*1000)
        seen=set()
        for row in csv[1:]:
            asset,_,_,price,_,stamp,*_=row.split(b',')
            tick=int(stamp)
            if asset!=b'WLD-USDT-SWAP' or not lower<=tick<lower+86400000:
                raise ValueError('instrument or date')
            t=tick-tick%BAR
            if t not in bars:
                continue
            seen.add(t)
            n,level,rising=bars[t]
            px=D(price.decode())
            if (px>=level if rising else px<=level):
                if output[n] is None or tick<output[n]:
                    output[n]=tick
        if seen!=set(bars):
            raise ValueError('unobserved exit bar')
    return output

if __name__=='__main__':
    print(json.dumps(run(sys.argv[1]),indent=2))
