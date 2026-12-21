"""Measure aggressor imbalance for the 22 previously frozen short decisions in run 50729407618."""
from datetime import datetime, timezone
from urllib.parse import urlencode, urlsplit
from pathlib import Path
import json
import sys
import math
import l2_archive as archive
from l2_archive import API, _fetch, DAY
import flow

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



original=flow._metrics


def signed(sizes):
    result=original(sizes)
    result['imbalance']=sum(sizes)/sum(abs(x) for x in sizes)
    return result


if __name__=='__main__':
    coin=sys.argv[1]
    if coin not in ('ETH','SOL'):
        raise ValueError('unsupported symbol')
    MARKET=coin+'-USDT-SWAP'
    archive.MARKET=flow.MARKET=MARKET
    flow.VERSION=coin.lower()+'-taker-15m-50-v1'
    archive._file=_file
    flow._metrics=signed
    windows=json.loads(Path(__file__).with_name('windows.json').read_text())[coin]
    passed={}
    for day in sorted({(int(t)-flow.BAR+flow.OFFSET)//DAY for t in windows}):
        times=[int(t) for t in windows if (int(t)-flow.BAR+flow.OFFSET)//DAY==day]
        for t,r in flow.refresh(times,{}).items():
            if not math.isclose(r['contracts'],windows[t],rel_tol=0,abs_tol=1e-6):
                continue
            passed[t]=r
            print('FLOW',coin,t,r['imbalance'],r['prints'])
    print('COVERAGE',coin,len(passed),len(windows))
    Path('flow.json').write_text(json.dumps(passed,allow_nan=False))
    if not passed:
        raise ValueError('no matched volume')
    # Frozen one-hour Taker trades from run 50729407618. No slot replacement.
    controls=json.loads(Path(__file__).with_name('control.json').read_text())[coin]
    if set(controls)!=set(windows):
        raise ValueError('control times')
    for rule in ('matched','selling','down','both'):
        cases=[controls[t] for t,v in passed.items()
               if (rule not in ('selling','both') or v['imbalance']<0) and
                  (rule not in ('down','both') or controls[t]['down'])]
        print('CONTROL',coin,rule,len(cases),
              round(math.fsum(x['net'] for x in cases),2),
              round(math.fsum(x['stress'] for x in cases),2))
