"""One isolated process per asset. Public depth and trade-through evidence."""
from datetime import datetime, timezone
from urllib.parse import urlencode, urlsplit
from pathlib import Path
import sys
import json
import l2_archive as archive
from l2_archive import API, _fetch, DAY
from transfer import _load
from night import replay

def _file(module, stamp):
    query = urlencode(dict(module=module,instType='SWAP',instFamilyList=MARKET.removesuffix('-SWAP'),
                           dateAggrType='daily',begin=stamp,end=stamp))
    with _fetch(API+'?'+query) as response:
        payload = json.loads(response.read(1000000))
    if payload.get('code') != '0':
        raise ValueError('api_'+str(payload.get('code'))[:10])
    offset = 8*3600000 if module == 1 else 0
    day = datetime.fromtimestamp((stamp+offset)/1000,timezone.utc).strftime('%Y-%m-%d')
    for data in payload['data']:
        for group in data['details']:
            for entry in group['groupDetails']:
                name = entry['filename']
                if not name.startswith(MARKET+'-') or not (day in name or day.replace('-','') in name):
                    continue
                u = urlsplit(entry['url'])
                if u.scheme!='https' or u.netloc not in ('static.okx.com','www.okx.com') or u.path.split('/')[-1]!=name:
                    raise ValueError('unsafe_archive_host_or_path')
                return entry
    raise ValueError('no_matching_archive')



if __name__=='__main__':
    coin=sys.argv[1]
    if coin not in ('ETH','SOL'):
        raise ValueError('unsupported symbol')
    MARKET=coin+'-USDT-SWAP'
    archive.MARKET=MARKET
    archive._file=_file
    btc=json.loads(Path('archive/output/history.json').read_text())['bars']
    start=btc[0]['time']
    bars,rates,tick,hours=_load(MARKET,start,start+60*DAY)
    samples=[r for r in replay(btc,bars,rates,hours)
             if r['strategy']=='short' and r['window']=='late']
    if not samples:
        raise ValueError('no short signal')
    t=samples[0]['time']
    i=samples[0]['i']
    from decimal import Decimal, ROUND_CEILING
    step=Decimal(str(tick))
    price=float((Decimal(str(bars[i-1]['close']))/step).to_integral_value(rounding=ROUND_CEILING)*step)
    candidates=[dict(at=t,side=-1,limit=price,delay_ms=d,volume=bars[i]['volume'])
                for d in (100,1000,2000)]
    report=archive.check_day(t//DAY*DAY,candidates)
    for r in report['results']:
        if 'asks' in r:
            asks=sum(v for _,v in r['asks'])
            bids=sum(v for _,v in r['bids'])
            r['ask_share']=asks/(asks+bids)
        print('BOOK',coin,t,r['delay_ms'],r['status'],r.get('ask_share'),r.get('reason'))
    print('DIAG',report['diagnostics'])
    Path('book.json').write_text(json.dumps(report,allow_nan=False))
