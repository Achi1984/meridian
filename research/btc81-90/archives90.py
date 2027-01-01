from fetch import COINS, source, get
from concurrent.futures import ThreadPoolExecutor

def urls():
    yield source('BTC','klines','2023-12')
    for s in COINS:
        for k in (['klines'] if s=='BTC' else ['klines','fundingRate','markPriceKlines']):
            for i in range(1,13):
                yield source(s,k,'2024-%02d'%i)

def pin(u):
    try:
        return get(u)[1]+' '+u
    except Exception as e:
        print(str(e),flush=True)
        return 'missing '+u

if __name__=='__main__':
    with ThreadPoolExecutor(10) as ex:
        records=list(ex.map(pin,urls()))
    with open('sources90.txt','x') as out:
        print(*records,sep='\n',file=out)
