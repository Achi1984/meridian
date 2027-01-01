from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from fetch import get,source


def series(year,symbol,kind):
    months=[f'{year}-{i:02}' for i in range(1,12)]
    if kind=='5m':
        months.insert(0,f'{year-1}-12')
        if symbol=='BTC':
            months.insert(0,f'{year-1}-11')
    for month in months:
        if kind=='fundingRate':
            yield source(symbol,kind,month)
        else:
            yield source(symbol,'klines',month).replace('5m',kind)


def urls():
    for y in (2024,2026):
        yield from series(y,'BTC','5m')
        for s in ('ALGO','ICP'):
            yield from series(y,s,'5m')
            yield from series(y,s,'fundingRate')
    yield from series(2024,'ALGO','1m')


def record(u):
    return get(u)[1]+' '+u


if __name__=='__main__':
    with ThreadPoolExecutor(10) as pool:
        out=list(pool.map(record,urls()))
    if Path('pins.txt').read_text().splitlines()!=out:
        raise ValueError('archive revision')
    print(len(out),'archives verified')
