import sys,json,re,math,csv,ast,concurrent.futures
from datetime import timedelta
from pathlib import Path
from collections import Counter
ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT/'ttf150'),str(ROOT/'ttf30')]
import study150 as e
from sources import snapshot
from hourly import fetch
from study import DAYS, MON, COINS

FIXED = {1027,5426,52,2010,1839}


def archive(day):
    path = Path('cmc',day.strftime('%Y%m%d'))
    if not path.exists():
        snapshot(day)
    html = path.read_text()
    props = json.loads(re.search('id="__NEXT_DATA__".*?>(.*?)</script>',html)[1])['props']
    rows = json.JSONDecoder().raw_decode(props['initialState'].split('"listingHistorical":{"data":')[1])[0][:100]
    if (props['pageProps']['dateWithHyphens']!=str(day) or rows[0]['id']!=1
        or [r['cmcRank'] for r in rows]!=list(range(1,101)) or len({r['id'] for r in rows})!=100
        or any(r['lastUpdated'][:10]!=str(day) for r in rows)):
        raise ValueError(day)
    return rows


def price(r):
    return r['quote']['USD']['price']


def rank(now,past,fixed=False):
    old = {r['id']:r for r in past}
    count = Counter(r['symbol'] for r in now)
    prior = Counter(r['symbol'] for r in past)
    hurdle = price(now[0])/price(old[1])
    eligible = []
    for r in now[1:]:
        k,s = r['id'],r['symbol']
        if k not in old or (fixed and k not in FIXED):
            continue
        if s!=old[k]['symbol'] or count[s]!=1 or prior[s]!=1 or not re.fullmatch('[A-Z0-9]+',s):
            continue
        if any('stablecoin' in tag or 'wrapped' in tag for tag in r.get('tags') or []):
            continue
        if not (0<price(old[k])<math.inf and 0<price(r)<math.inf):
            continue
        eligible.append((price(r)/price(old[k]),-r['cmcRank'],s,k,price(r)))
    best = max(eligible,default=None)
    return len(eligible),best if best and best[0]>hurdle else None


def lists():
    times = [DAYS[t-8] for t in MON]
    days = [times[0]-timedelta(weeks=j) for j in range(8,0,-1)]+times
    with concurrent.futures.ThreadPoolExecutor(5) as pool:
        return list(pool.map(archive,days))


def picks(a,inputs):
    result = {}
    for j,t in enumerate(MON):
        if inputs[2][t]=='bull':
            for fixed in (False,True):
                result[t,fixed] = rank(a[j+8],a[j],fixed)
    return result


