from urllib.request import urlopen,Request
import re,json
def get(url):
    with urlopen(Request(url,headers={'User-Agent':'MeridianResearch/1.0'}),timeout=14) as res: return res.read(12000000)
from sources import chain,stream
import time
for path in ['unlocks','unlocks/arbitrum-foundation','unlocks/sui-foundation']:
    raw=get('https://defillama.com/'+path)
    data=json.loads(re.search(rb'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>',raw)[1])['props']['pageProps']
    if path=='unlocks':
        print('probe',data['data'][0]['upcomingEvent'], data['data'][0]['lastEvent'])
    else:
        print('probe',path,list(data['emissions']),data['tokenSymbol'])
        for k,v in data['emissions'].items():
            if 'event' in k.lower() or 'unlock' in k.lower():print('probe',k,str(v)[:520])
for fn in [lambda:stream('BTC',int(time.time()),[]),lambda:chain(0)]:
    try: print('probe',str(fn())[:370])
    except Exception as e: print('probe',repr(e))
