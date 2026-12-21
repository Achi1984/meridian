"""Public reads. Store aggregate attention only, no posts or user IDs."""
import json
import math
import time
import re
from collections import Counter
from datetime import datetime
from statistics import median
from urllib.request import Request, urlopen


def read(url, body=None, raw=False):
    headers = {'User-Agent':'MeridianResearch/1.0', 'Accept':'application/json'}
    if body is not None:
        body = json.dumps(body).encode()
        headers['Content-Type'] = 'application/json'
    with urlopen(Request(url, body, headers), timeout=12) as res:
        data = res.read(12_000_000)
    return data if raw else json.loads(data)


def attention(messages, now, prior):
    if not messages:
        raise ValueError('empty stream')
    authors, ids, texts, times = set(), set(), set(), []
    for m in messages:
        stamp = datetime.fromisoformat(m['created_at'].replace('Z','+00:00')).timestamp()
        times.append(stamp)
        if not now-3600 < stamp <= now or m.get('reshare_message'):
            continue
        body = ' '.join(re.sub(r'https?://\S+', '', m['body'].lower()).split())
        if not body or body in texts or m['id'] in ids:
            continue
        ids.add(m['id'])
        texts.add(body)
        authors.add(m['user']['id'])
    censored = min(times) > now-3600 and len(messages) >= 30
    references = []
    boundary = now-3600
    for v in sorted(prior, key=lambda x:x['time'], reverse=True):
        if now-86400 <= v['time'] <= boundary:
            references.append(v)
            boundary = v['time']-3600
    samples = [v['authors'] for v in references if not v['censored']]
    coverage = len(samples)/len(references) if references else 0
    baseline = median(samples) if len(samples)>=6 and coverage>=.8 else None
    flag = None if baseline is None or censored else len(authors) >= max(5, 3*baseline)
    return dict(time=now, posts=len(ids), authors=len(authors), censored=censored,
                baseline=baseline, coverage=coverage, reference_windows=len(samples), spike=flag)


def stream(symbol, now, history):
    data = read('https://api.stocktwits.com/api/2/streams/symbol/'+symbol+'.X.json')
    if data['symbol']['symbol'] != symbol+'.X':
        raise ValueError('wrong stream')
    return attention(data['messages'], now, history)


WALLET = '28c6c06298d514db089934071355e5743bf21d60'
TOPIC = '0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef'
ASSETS = {'0xdac17f958d2ee523a2206206994597c13d831ec7':'USDT',
          '0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48':'USDC'}


def transfers(logs, start, end):
    rows = {}
    for item in logs:
        block = int(item['blockNumber'],16)
        token = ASSETS[item['address'].lower()]
        signature, src, dst = item['topics']
        if signature != TOPIC or not start <= block <= end or item.get('removed'):
            raise ValueError('inconsistent log')
        src, dst = src[-40:].lower(), dst[-40:].lower()
        if src == dst or WALLET not in (src,dst):
            continue
        key = item['transactionHash']+':'+item['logIndex']
        amount = int(item['data'],16)/1e6
        rows[key] = dict(asset=token, block=block, amount=amount,
                         direction='in' if dst == WALLET else 'out',
                         large=amount >= 100000)
    return rows


def chain(cursor):
    for host in ('https://ethereum-rpc.publicnode.com','https://eth.drpc.org'):
        try:
            def rpc(method, args):
                data = read(host, dict(jsonrpc='2.0', method=method, params=args, id=1))
                if 'result' not in data:
                    raise ValueError(str(data.get('error'))[:120])
                return data['result']
            tip = rpc('eth_getBlockByNumber',['finalized',False])
            end = int(tip['number'],16)
            if end <= cursor or not 0 <= time.time()-int(tip['timestamp'],16) <= 1800:
                raise ValueError('lagging node')
            start = max((cursor or end-300)+1, end-599)
            logs = []
            for block in range(start, end+1, 100):
                for topics in ([TOPIC, '0x'+'0'*24+WALLET],[TOPIC,None,'0x'+'0'*24+WALLET]):
                    logs.extend(rpc('eth_getLogs',[dict(fromBlock=hex(block),
                        toBlock=hex(min(block+99,end)), address=list(ASSETS),topics=topics)]))
            rows = transfers(logs,start,end)
            totals = Counter()
            for r in rows.values():
                totals[r['asset']+'_'+r['direction']] += r['amount']
            return dict(start=start, end=end, finalized=int(tip['timestamp'],16),
                        missing=max(0,start-cursor-1) if cursor else 0,
                        totals=dict(totals), large=sum(r['large'] for r in rows.values()),
                        logs=rows, source=host)
        except Exception as exc:
            last = exc
    raise last


def llama(slug=''):
    if not re.fullmatch('[a-z0-9-]*',slug):
        raise ValueError('bad slug')
    url = 'https://defillama.com/unlocks'+('/'+slug if slug else '')
    html = read(url, raw=True)
    tag = re.search(rb'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>',html,re.S)
    return json.loads(tag[1])['props']['pageProps']


def cliffs(events):
    by_time = Counter()
    for e in events or []:
        if e.get('kind')=='scheduled' and e.get('unlockType')=='cliff':
            amount = sum(e["noOfTokens"])
            if amount>0 and math.isfinite(amount):
                by_time[int(e['timestamp'])] += amount
    return sorted(by_time.items())
