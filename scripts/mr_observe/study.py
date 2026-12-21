"""One independent hypothetical position per side, event and window."""
from datetime import datetime, timezone
from math import isfinite
from statistics import median
from sources import read

DAY = 86400
H = 3600
MARKETS = dict(aptos='APT', arbitrum='ARB', ethena='ENA', sui='SUI', optimism='OP',
               starknet='STRK', zksync='ZK', celestia='TIA', eigenlayer='EIGEN',
               uniswap='UNI', chainlink='LINK', humanity='H', codatta='XNY',
               recall='RECALL', pendle='PENDLE')
MARKETS.update({'jupiter-exchange-solana':'JUP','pyth-network':'PYTH','worldcoin-wld':'WLD',
                'ondo-finance':'ONDO','sei-network':'SEI','avalanche-2':'AVAX',
                'render-token':'RENDER','immutable-x':'IMX','official-trump':'TRUMP',
                'big-time':'BIGTIME','pancakeswap-token':'CAKE','spark-2':'SPK'})
GROUPS = {'Layer 1':['SOL','AVAX','SUI','APT','NEAR'], 'Layer 2':['ARB','OP','STRK','ZK'],
          'DeFi':['UNI','AAVE','PENDLE','JUP'], 'Meme':['DOGE','TRUMP','WIF','BONK'],
          'AI':['RENDER','FET','TAO','WLD']}


def midnight(day):
    return int(datetime.strptime(day,'%Y-%m-%d').replace(tzinfo=timezone.utc).timestamp())


def okx(symbol, path):
    inst = symbol+'-USDT-SWAP'
    result = read('https://www.okx.com/api/v5/'+path+'&instId='+inst)
    if result['code'] != '0' or not isinstance(result['data'],list):
        raise ValueError('invalid OKX response')
    if not result['data'] and '&after=' not in path:
        raise ValueError('missing OKX data')
    return result['data']


def prices(sym):
    data = okx(sym, 'market/history-candles?bar=1Dutc&limit=100')
    return {int(r[0])//1000:float(r[1]) for r in data if r[-1]=='1' and float(r[5])>0}


def rates(sym, today):
    endpoint = 'public/funding-rate-history?limit=400'
    data = okx(sym,endpoint)
    for _ in range(4):
        oldest = min(int(x['fundingTime']) for x in data)
        if oldest <= (today-67*DAY)*1000:
            break
        page = okx(sym,endpoint+'&after='+str(oldest))
        if not page or min(int(x['fundingTime']) for x in page)>=oldest:
            break
        data.extend(page)
    return {int(r['fundingTime'])//1000:float(r['realizedRate']) for r in data
            if r['instId']==sym+'-USDT-SWAP' and r['realizedRate']}


def compare(p, funding, day):
    results = {}
    for label, start, end in [('before',day-7*DAY,day),('after',day+DAY,day+8*DAY)]:
        prices_in_window = [p[t] for t in range(start,end+1,DAY)]
        if not all(v>0 and isfinite(v) for v in prices_in_window):
            raise ValueError('price')
        series = sorted(t for t in funding if start<=t<=end)
        gaps = {b-a for a,b in zip(series,series[1:])}
        if (len(gaps)!=1 or not gaps.issubset({H,2*H,4*H,8*H}) or
                series[0]!=start or series[-1]!=end):
            raise ValueError('missing funding or cadence change')
        # Position opens and closes immediately after the boundary funding.
        cost = sum(funding[t] for t in series[1:])*100
        if not isfinite(cost):
            raise ValueError('funding')
        ratio = p[end]/p[start]
        fees = (1+ratio)*100*0.0008
        gross = 100*(ratio-1)
        results[label] = dict(start=start, end=end, entry=p[start], exit=p[end],
                              gross=gross, fees_slippage=fees, long_funding=-cost,
                              long=gross-cost-fees, short=cost-gross-fees,
                              long_stress=gross-cost-2*fees, short_stress=cost-gross-2*fees)
    return results


def select(days):
    selected = []
    for day in sorted(set(days)):
        if not selected or day-selected[-1]>=15*DAY:
            selected.append(day)
    return selected


def evaluate(events, market, today):
    rows, skipped = [], []
    for sample, by_token in events.items():
        for token, days in by_token.items():
            symbol = MARKETS[token]
            for day in select(t for t in days if today-60*DAY<=t<=today-9*DAY):
                record = dict(sample=sample,token=token,symbol=symbol,day=day)
                try:
                    record.update(compare(market[symbol]['price'],market[symbol]['rates'],day))
                    rows.append(record)
                except (KeyError,ValueError) as exc:
                    skipped.append(dict(record,error=str(exc)))
    return rows,skipped


def sectors(market, today):
    def perf(symbol, days):
        p = market[symbol]['price']
        return 100*(p[today-DAY]/p[today-(days+1)*DAY]-1)
    groups = []
    for name,members in GROUPS.items():
        valid = []
        for symbol in members:
            try:
                valid.append((symbol,perf(symbol,1),perf(symbol,7)))
            except (KeyError,ZeroDivisionError):
                continue
        if len(valid)>=3:
            groups.append(dict(name=name,members=[v[0] for v in valid],
                median_1d=median(x[1] for x in valid), median_7d=median(x[2] for x in valid),
                vs_btc_7d=median(x[2] for x in valid)-perf('BTC',7),
                positive=sum(x[2]>0 for x in valid)))
    return sorted(groups,key=lambda g:-g['vs_btc_7d'])


def controls(results, market):
    from statistics import mean
    output = {}
    for sample in sorted({r['sample'] for r in results}):
        rows = [r for r in results if r['sample']==sample]
        matched = []
        for r in rows:
            try:
                btc = compare(market['BTC']['price'], market['BTC']['rates'],r['day'])
            except (KeyError,ValueError):
                continue
            r['btc'] = btc
            matched.append(r)
        output[sample] = {}
        for window in ('before','after'):
            if not matched:
                continue
            net = [r[window]['short'] for r in matched]
            control = [r['btc'][window]['short'] for r in matched]
            delta = [v-c for v,c in zip(net,control)]
            output[sample][window] = dict(n=len(net),tokens=len(set(r['token'] for r in matched)),
                short_mean=mean(net),short_median=median(net),btc_mean=mean(control),
                excess_mean=mean(delta),excess_median=median(delta),wins=sum(x>0 for x in net),
                beat_btc=sum(x>0 for x in delta))
    return output
