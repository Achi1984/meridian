from urllib.request import urlopen,Request
from concurrent.futures import ThreadPoolExecutor
import json
urls=[
'https://api.coinmarketcap.com/data-api/v3/token-unlock/listing?start=1&limit=500',
'https://api.coinmarketcap.com/data-api/v3/token-unlock/detail?cryptoId=4847',
'https://api.stocktwits.com/api/2/streams/symbol/JUP.X.json',
'https://api.stocktwits.com/api/2/streams/symbol/SOL.X.json',
'https://api.stocktwits.com/api/2/streams/trending.json',
'https://www.okx.com/api/v5/public/funding-rate-history?instId=JUP-USDT-SWAP&limit=400',
'https://www.okx.com/api/v5/market/history-mark-price-candles?instId=JUP-USDT-SWAP&bar=1H&limit=100',
'https://ethereum-rpc.publicnode.com',
'https://eth.drpc.org',
'https://eth.llamarpc.com',
'https://api.blockchair.com/ethereum/blocks?limit=1',
'https://mempool.space/api/blocks/tip/hash',
'https://api.blockcypher.com/v1/eth/main/addrs/28c6c06298d514db089934071355e5743bf21d60',
'https://api.coinmarketcap.com/data-api/v3/token-unlock/listing?start=1&limit=100',
'https://api.stocktwits.com/api/2/trending/symbols.json',
'https://api.etherscan.io/v2/api?chainid=1&module=account&action=tokentx&address=0x28c6c06298d514db089934071355e5743bf21d60&page=1&offset=5&sort=desc'
]
def probe(i):
    try:
        rpc=i in (7,8,9)
        def get(method,params):
            data=json.dumps(dict(jsonrpc="2.0",method=method,params=params,id=1)).encode() if rpc else None
            req=Request(urls[i],data,headers={'User-Agent':'MeridianResearch/1.0','Accept':'application/json','Content-Type':'application/json'})
            with urlopen(req,timeout=10) as res: return json.load(res)
        a=get("eth_blockNumber",[])
        if rpc and a.get('result'):
            b=int(a['result'],16)
            a=get("eth_getLogs",[dict(fromBlock=hex(b-90),toBlock=hex(b-6),address='0xdac17f958d2ee523a2206206994597c13d831ec7',topics=['0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef',None,'0x'+'0'*24+'28c6c06298d514db089934071355e5743bf21d60'])])
        if i in (0,13) and a.get('data'):
            x=a['data']['tokenUnlockList']
            print("probe",i,len(x),str(x[0])[:2300])
        elif i in (2,3,4):
            print("probe",i,len(a.get("messages",[])),list(a),list(a.get("messages",[{}])[0]),a.get("messages",[{}])[0].get('created_at'))
        else: print("probe",i,len(a.get('data',[]) or []),str(a)[:520])
    except Exception as e: print("probe",i,repr(e))
with ThreadPoolExecutor(4) as pool:
    list(pool.map(probe,range(len(urls))))
