import datetime as dt, json, re, subprocess, concurrent.futures
from pathlib import Path

def snapshot(day):
    path = Path('cmc',day.strftime('%Y%m%d'))
    if not path.exists():
        url = f'https://coinmarketcap.com/historical/{path.name}/'
        raw = subprocess.check_output(['curl','-fsSL','--max-time','20',url])
        path.write_bytes(raw)
    doc = json.loads(re.search('id="__NEXT_DATA__".*?>(.*?)</script>',path.read_text())[1])['props']
    if not (doc['pageProps']['dateWithHyphens']==str(day)):
        raise ValueError('snapshot mismatch')
    rows = json.JSONDecoder().raw_decode(doc['initialState'].split('"listingHistorical":{"data":')[1])[0][:100]
    if not ([x['cmcRank'] for x in rows]==list(range(1,101))):
        raise ValueError('snapshot mismatch')
    if not (len(set(x['id'] for x in rows))==100 and rows[0]['id']==1):
        raise ValueError('snapshot mismatch')
    if not (all(x['lastUpdated'][:10]==str(day) for x in rows)):
        raise ValueError('snapshot mismatch')
    returns = [x['quote']['USD']['percentChange7d'] for x in rows]
    if not all(isinstance(r,(float,int)) and -100<=r<float('inf') for r in returns):
        raise ValueError('bad return')
    return [sum(r>0 for r in returns[1:]),sum(r>returns[0] for r in returns[1:])]

def fetch(day):
    try:
        return snapshot(day)
    except Exception as e:
        print(day, type(e).__name__,str(e)[:80],flush=True)

if __name__=='__main__':
    Path('cmc').mkdir(exist_ok=True)
    Path('data').mkdir(exist_ok=True)
    days=[dt.date(2021,12,26)+dt.timedelta(weeks=i) for i in range(261)]
    with concurrent.futures.ThreadPoolExecutor(5) as pool:
        results=dict(zip(map(str,days),pool.map(fetch,days)))
    Path('data/breadth.json').write_text(json.dumps(results,sort_keys=True))
    print(sum(bool(x) for x in results.values()))
