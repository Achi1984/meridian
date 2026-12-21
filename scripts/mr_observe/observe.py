from urllib.request import urlopen,Request
from concurrent.futures import ThreadPoolExecutor
import json
urls = [
'https://public.api.bsky.app/xrpc/app.bsky.feed.searchPosts?q=%24BTC&limit=100&sort=latest',
'https://api.coingecko.com/api/v3/search/trending',
'https://api.coingecko.com/api/v3/coins/categories',
'https://eth.blockscout.com/api/v2/tokens/0xdAC17F958D2ee523a2206206994597C13D831ec7/transfers',
'https://eth.blockscout.com/api/v2/addresses/0x28C6c06298d514Db089934071355E5743bf21d60/token-transfers?type=ERC-20',
'https://www.reddit.com/r/CryptoCurrency/new.json?limit=100',
'https://defillama.com/unlocks',
'https://api.llama.fi/emission/optimism',
'https://api.coinmarketcap.com/data-api/v3/token-unlock/listing?start=1&limit=100',
'https://tokenunlocks.org/api/token/mamo.json',
'https://fapi.binance.com/fapi/v1/klines?symbol=JUPUSDT&interval=1d&limit=10',
'https://fapi.binance.com/fapi/v1/fundingRate?symbol=JUPUSDT&limit=10',
'https://www.okx.com/api/v5/market/history-candles?instId=JUP-USDT-SWAP&bar=1Dutc',
'https://www.okx.com/api/v5/public/funding-rate-history?instId=JUP-USDT-SWAP',
'https://api.stocktwits.com/api/2/streams/symbol/BTC.X.json',
'https://api.alternative.me/fng/',
'https://api.coinpaprika.com/v1/tags',
'https://dropstab.com/vesting',
'https://cryptorank.io/token-unlock',
'https://api.dexscreener.com/token-boosts/latest/v1',
]
def check(url):
    try:
        with urlopen(Request(url,headers={'User-Agent':'MeridianResearch/1.0','Accept':'application/json'}),timeout=10) as res:
            raw=res.read(16_000_000)
        try:
            a=json.loads(raw)
            info=str(a)[:380] if 'bsky' not in url else str(len(a['posts']))
        except ValueError:
            info=str((raw.find(b'__NEXT_DATA__'),raw.find(b'unlockDate'),raw.find(b'nextUnlock')))
        print("probe",urls.index(url),len(raw),info)
    except Exception as e:
        print("probe",urls.index(url),repr(e))
with ThreadPoolExecutor(4) as pool:
    list(pool.map(check,urls))
