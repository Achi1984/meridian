"""Public OKX BTC-USDT-SWAP archive evidence. No trading or inferred fills.

Book module 4 uses UTC. Trade module 1 uses UTC+8. The limit would be
submitted by default 1 second after the signal closes, expiring at the next 15m
boundary. A strict trade-through is supporting evidence, not queue data.
"""
import csv
from decimal import Decimal
import gzip
import io
import json
import math
import re
import tarfile
import tempfile
import time
import zipfile
from contextlib import contextmanager
from datetime import datetime, timezone
from urllib.error import HTTPError
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, build_opener, HTTPRedirectHandler

DAY = 86400000
BAR = 900000
MARKET = 'BTC-USDT-SWAP'
API = 'https://www.okx.com/api/v5/public/market-data-history'
MAX_BYTES = 2048 * 1024**2
MAX_RAW = 16 * 1024**3


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def _fetch(url):
    return build_opener(_NoRedirect).open(Request(url, headers={'User-Agent':'Meridian-paper/1'}),timeout=15)


def _file(module, stamp):
    query = urlencode(dict(module=module,instType='SWAP',instFamilyList='BTC-USDT',
                           dateAggrType='daily',begin=stamp,end=stamp))
    with _fetch(API+'?'+query) as response:
        payload = json.loads(response.read(1000000))
    if payload.get('code') != '0':
        raise ValueError('api_'+str(payload.get('code'))[:10])
    offset = 8*3600000 if module == 1 else 0
    day = datetime.fromtimestamp((stamp+offset)/1000,timezone.utc).strftime('%Y-%m-%d')
    for data in payload['data']:
        for group in data['details']:
            for entry in group['groupDetails']:
                name = entry['filename']
                if not name.startswith(MARKET+'-') or not (day in name or day.replace('-','') in name):
                    continue
                u = urlsplit(entry['url'])
                if u.scheme!='https' or u.netloc not in ('static.okx.com','www.okx.com') or u.path.split('/')[-1]!=name:
                    raise ValueError('unsafe_archive_host_or_path')
                return entry
    raise ValueError('no_matching_archive')


def _deadline(end):
    if time.monotonic() > end:
        raise TimeoutError('elapsed')


@contextmanager
def _stream(entry, end):
    """Use bounded temporary storage, never extract paths from the archive."""
    _deadline(end)
    with tempfile.TemporaryFile() as tmp:
        with _fetch(entry['url']) as r:
            if int(r.headers.get('Content-Length',0))>MAX_BYTES:
                raise ValueError('archive_too_large')
            while block := r.read(1024**2):
                _deadline(end)
                if tmp.tell()+len(block)>MAX_BYTES:
                    raise ValueError('archive_too_large')
                tmp.write(block)
        tmp.seek(0)
        if zipfile.is_zipfile(tmp):
            with zipfile.ZipFile(tmp) as z:
                files = [m for m in z.infolist() if not m.is_dir()]
                if len(files)!=1 or files[0].file_size>MAX_RAW:
                    raise ValueError('unsupported_zip_layout')
                with z.open(files[0]) as member:
                    yield member
        elif entry['filename'].endswith(('.tar.gz','.tgz','.tar')):
            tmp.seek(0)
            with tarfile.open(fileobj=tmp,mode='r:*') as tar:
                for m in tar:
                    if m.isfile():
                        if m.size>MAX_RAW:
                            raise ValueError('tar_too_large')
                        with tar.extractfile(m) as member:
                            yield member
                        return
                raise ValueError('empty_tar')
        elif entry['filename'].endswith('.gz'):
            tmp.seek(0)
            with gzip.GzipFile(fileobj=tmp) as member:
                yield member
        else:
            raise ValueError('unsupported_format')


def _lines(member,end):
    total = 0
    while line := member.readline(1024**2):
        total += len(line)
        if total > MAX_RAW or len(line)>=1024**2:
            raise ValueError('data_limit')
        _deadline(end)
        if line.strip():
            yield line


def _relevant_lines(member,end,targets):
    """Skip superseded deltas before each target. Fall back to live parsing
    after 32 MiB if snapshots are infrequent. Keep the first row after
    each target so that reconstruction can establish an as-of boundary.
    """
    pending=sorted(set(targets),reverse=True)
    backlog=[]
    size=0
    previous=-1
    for line in _lines(member,end):
        match=re.search(rb'"ts"\s*:\s*"?(\d+)',line)
        if not match:
            raise ValueError('book_timestamp')
        ts=int(match[1])
        if ts<previous:
            raise ValueError('book_order')
        previous=ts
        if ts>pending[-1]:
            yield from backlog
            backlog.clear()
            size=0
            yield line
            while pending and ts>pending[-1]:
                pending.pop()
            if not pending:
                return
        else:
            if b'"snapshot"' in line and json.loads(line).get('action')=='snapshot':
                backlog.clear()
                size=0
            backlog.append(line)
            size+=len(line)
            if size>=32*1024**2:
                yield from backlog
                backlog.clear()
                size=0


def _book_rows(member,end,targets):
    for line in _relevant_lines(member,end,targets):
        event=json.loads(line)
        inst=event.get('arg',{}).get('instId',event.get('instId',MARKET))
        if inst!=MARKET:
            raise ValueError('wrong_instrument')
        for d in event.get('data',[event]):
            if d.get('instId',MARKET)!=MARKET:
                raise ValueError('wrong_instrument')
            yield int(d['ts']),event.get('action',d.get('action')),d


def _books(rows, targets):
    """Only reconstruct as of each cutoff from an earlier snapshot."""
    pending=sorted(set(targets),reverse=True)
    bids,asks={},{}
    previous=seq=None
    valid=False
    out={}
    for ts, action, d in rows:
        if previous is not None and ts<previous:
            raise ValueError('book_order')
        while pending and ts>pending[-1]:
            cutoff=pending.pop()
            if valid and bids and asks and 0<=cutoff-previous<=1000 and max(bids)<min(asks):
                bid,ask=max(bids),min(asks)
                out[cutoff]=dict(book_ms=previous,bid=bid,ask=ask,
                                 bid_contracts=bids[bid],ask_contracts=asks[ask],
                                 sequence_id=seq,
                                 bids=[[p,bids[p]] for p in sorted(bids,reverse=True)[:5]],
                                 asks=[[p,asks[p]] for p in sorted(asks)[:5]])
        if not pending:
            break
        if action=='snapshot':
            bids.clear()
            asks.clear()
            valid=True
        elif action!='update':
            raise ValueError('book_action')
        elif seq is not None and 'prevSeqId' in d and int(d['prevSeqId'])!=seq:
            valid=False
        if valid:
            for book, name in ((bids,'bids'),(asks,'asks')):
                for level in d[name]:
                    price,qty=float(level[0]),float(level[1])
                    if not (math.isfinite(price) and math.isfinite(qty) and price>0 and qty>=0):
                        raise ValueError('book_level')
                    if qty:
                        book[price]=qty
                    else:
                        book.pop(price,None)
                if len(book)>10000:
                    raise ValueError('book_size')
        previous=ts
        seq=int(d['seqId']) if 'seqId' in d else None
    return out


def _trades(member,end,items):
    """Scan all rows irrespective of ordering. Only opposite taker flow counts."""
    rows=csv.reader(line.decode('utf-8-sig') for line in _lines(member,end))
    fields=[re.sub('[^a-z]','',s.lower()) for s in next(rows)]
    def col(*keys):
        for key in keys:
            if key in fields:
                return fields.index(key)
        raise ValueError('csv_columns_'+'_'.join(fields)[:100])
    t=col('ts','timestamp','time','createdtime','filltime')
    p=col('px','price','fillprice')
    s=col('side','direction','takerside')
    market=col('instid','instrumentid','symbol','instrument','instrumentname')
    through={}
    observed=set()
    by_time={}
    for i,item in enumerate(items):
        by_time.setdefault(item['at'],[]).append((i,item))
    expected={x['at']:Decimal(str(x['volume'])) for x in items if 'volume' in x}
    if expected:
        qty=col('sz','size','fillsz','quantity')
        ident=col('tradeid','id')
        totals=dict.fromkeys(expected,Decimal(0))
        seen_ids=set()
    for rec in rows:
        ts=int(rec[t])
        start=ts-ts%BAR
        if start in expected:
            amount=Decimal(rec[qty])
            trade_id=int(rec[ident])
            if (not amount.is_finite() or amount<=0 or trade_id in seen_ids
                    or rec[s] not in ('buy','sell')):
                raise ValueError('trade_identity_or_size')
            seen_ids.add(trade_id)
            totals[start]+=amount
        if rec[market]!=MARKET:
            raise ValueError('trade_instrument')
        for i,item in by_time.get(ts-ts%BAR,()):
            at=item['at']
            if at+item.get('delay_ms',1000)<ts<at+BAR:
                price=float(rec[p])
                if not math.isfinite(price) or price<=0 or rec[s] not in ('buy','sell'):
                    raise ValueError('trade_format')
                observed.add(i)
                if (rec[s]==('sell' if item['side']==1 else 'buy')
                        and item['side']*(price-item['limit'])<0
                        and (i not in through or ts<through[i]['through_ms'])):
                    through[i]=dict(through_ms=ts,through_price=price)
    if expected and totals!=expected:
        raise ValueError('trade_volume_mismatch')
    return observed, through


def check_day(day_ms,candidates):
    """Check all aligned 15-minute decisions on one UTC day in input order."""
    if type(day_ms)!=int or day_ms%DAY:
        raise ValueError('utc_midnight_required')
    results=[]
    for c in candidates:
        at,side,limit=c['at'],c['side'],c['limit']
        if (type(at)!=int or at%BAR or not day_ms<=at<day_ms+DAY or
                type(side)!=int or side not in (-1,1) or
                type(limit) not in (int,float) or not math.isfinite(limit) or limit<=0):
            raise ValueError('invalid_candidate')
        delay=c.get('delay_ms',1000)
        if type(delay)!=int or not 1<=delay<BAR:
            raise ValueError('invalid_delay')
        results.append(dict(at=at,side=side,limit=limit,status='unavailable',
                            reason='book_unavailable'))
        if 'volume' in c:
            results[-1]['volume']=c['volume']
        if 'delay_ms' in c:
            results[-1]['delay_ms']=delay
    diagnostics=[]
    report=dict(day_ms=day_ms,status='unavailable',results=results,diagnostics=diagnostics)
    if not results:
        return report
    end=time.monotonic()+165

    def load(module,stamp,parse):
        diag=dict(module=module,stamp=stamp,stage='metadata')
        diagnostics.append(diag)
        try:
            _deadline(end)
            entry=_file(module,stamp)
            diag.update(filename=entry['filename'],sizeMB=entry.get('sizeMB'),stage='archive')
            with _stream(entry,end) as member:
                diag['stage']='parse'
                data=parse(member)
            diag['stage']='ok'
            return data
        except HTTPError as exc:
            diag['error']='HTTP_'+str(exc.code)
            exc.close()
        except Exception as exc:
            code=str(exc)
            diag['error']=code if type(exc)==ValueError and re.fullmatch('[a-zA-Z0-9_-]{1,140}',code) else type(exc).__name__
        return None

    targets=[r['at']+r.get('delay_ms',1000) for r in results]
    books=load(4,day_ms,lambda f:_books(_book_rows(f,end,targets),targets))
    if books is None:
        return report
    groups={}
    for item in results:
        book=books.get(item['at']+item.get('delay_ms',1000))
        if not book:
            item['reason']='no_valid_asof_book'
            continue
        item.update(book)
        if (item['limit']>=book['ask'] if item['side']==1 else item['limit']<=book['bid']):
            item.update(status='post_only_cross')
            item.pop('reason')
        else:
            item['reason']='trade_archive_unavailable'
            groups.setdefault((item['at']+28800000)//DAY,[]).append(item)
    for items in groups.values():
        tape=load(1,items[0]['at'],lambda f:_trades(f,end,items))
        if tape is None:
            continue
        observed,through=tape
        for i,item in enumerate(items):
            if i not in observed:
                item['reason']='no_trades_in_window'
                continue
            item.pop('reason')
            item.update(status='passive_no_through_observed')
            if i in through:
                item.update(through[i],status='passive_trade_through')
    n=sum(r['status']!='unavailable' for r in results)
    report['status']='ok' if n==len(results) else 'partial' if n else 'unavailable'
    return report
