from urllib.request import urlopen,Request
import re,json
def get(url):
    with urlopen(Request(url,headers={'User-Agent':'MeridianResearch/1.0'}),timeout=14) as res: return res.read(12000000)
for path in ['unlocks','unlocks/arbitrum','unlocks/optimism','unlocks/limitless-exchange']:
    try:
        raw=get('https://defillama.com/'+path)
        data=json.loads(re.search(rb'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>',raw)[1])['props']['pageProps']
        print('probe',path,list(data),str(data.get('bigUnlockPriceMoves'))[:460])
        if path=='unlocks':
            print('probe',len(data['data']),sum(bool(r.get('unlockEvents')) for r in data['data']),list(data['data'][0]))
            print('probe',str([r['protocolSlug'] for r in data['data'] if r.get('gecko_id') in ['arbitrum','optimism','starknet','aptos','sui','pyth-network','zksync','worldcoin-wld','ethena','jupiter-exchange-solana','celestia','sei-network']]))
        else:
            for k,v in data.items():
                if len(str(v))>500: print('probe',path,k,len(str(v)),str(v)[:380])
    except Exception as e: print('probe',path,str(e))
