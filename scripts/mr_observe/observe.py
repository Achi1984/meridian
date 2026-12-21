from urllib.request import urlopen,Request
import re,json
def get(url):
    with urlopen(Request(url,headers={'User-Agent':'MeridianResearch/1.0'}),timeout=14) as res: return res.read(12000000)
for slug in ['mamo','starknet','humanity','sui','codatta']:
    try:
        x=json.loads(get('https://tokenunlocks.org/api/token/'+slug+'.json'))
        print("probe",slug,list(x),str(x.get('events'))[:220])
    except Exception as e: print("probe",str(e))
try:
    raw=get('https://defillama.com/unlocks')
    data=json.loads(re.search(rb'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>',raw)[1])['props']['pageProps']
    print('probe',list(data),str(data)[:800])
except Exception as e: print('probe',str(e))
for start in [1,101,201]:
    try:
        a=json.loads(get('https://api.coinmarketcap.com/data-api/v3/token-unlock/listing?start='+str(start)+'&limit=100'))['data']
        x=a['tokenUnlockList']
        print('probe',start,len(x),list(a),x[0]['symbol'],sum(bool(r.get('nextUnlocked')) for r in x),{r['symbol']:r['cryptoId'] for r in x if r['symbol'] in 'SUI APT ARB OP STRK JUP WLD ONDO ZK ENA TIA SEI PYTH HBAR IMX FIL AVAX SOL ETH BTC SAND LINK AAVE UNI RENDER DOGE TRUMP PEPE WIF BIGTIME LDO SPK CAKE REZ EIGEN PENDLE NEAR H XNY RECALL'.split()})
    except Exception as e: print('probe',str(e))
