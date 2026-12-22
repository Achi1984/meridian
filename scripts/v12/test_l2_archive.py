import io
import json
import tarfile
import unittest
import zipfile
from unittest.mock import patch
from urllib.error import HTTPError

import l2_archive as archive

DAY = 1794355200000


def row(t, action='snapshot', bids=((100,3),), asks=((101,2),), **kw):
    return dict(instId=archive.MARKET,ts=str(DAY+t),action=action,bids=bids,asks=asks,**kw)


def book_bytes(*events):
    return b''.join(json.dumps(r).encode()+b'\n' for r in events)


def candidate(limit=100,side=1,at=DAY):
    return dict(at=at,side=side,limit=limit)


def response(data):
    f=io.BytesIO(data)
    f.headers={}
    return f


def metadata(name):
    entry=dict(filename=name,sizeMB='1',url='https://static.okx.com/path/'+name+'?v=1001')
    return response(json.dumps(dict(code='0',data=[dict(details=[
        dict(groupDetails=[entry])])])).encode())


class ArchiveTest(unittest.TestCase):
    def test_archive_end_to_end(self):
        book=book_bytes(row(0),row(500,bids=[[99-i,2] for i in range(8)]),
                        row(1000,'update',bids=[[99,0],[100,4]],asks=[]),
                        row(1001,bids=[[60,1]],asks=[[61,1]]))
        tar=io.BytesIO()
        with tarfile.open(fileobj=tar,mode='w:gz') as f:
            entry=tarfile.TarInfo('book.data')
            entry.size=len(book)
            f.addfile(entry,io.BytesIO(book))
        tape='instrument_name,trade_id,side,price,size,created_time,source\r\n'
        for t,side,price in [(1000,'sell',90),(1002,'buy',98),(1003,'sell',100),
                             (1005,'sell',99),(1004,'sell',99.5),(archive.BAR,'buy',110)]:
            tape+=f'{archive.MARKET},{t},{side},{price},1,{DAY+t},0\r\n'
        z=io.BytesIO()
        with zipfile.ZipFile(z,'w') as f:
            f.writestr('tape.csv',tape.encode())
        with patch.object(archive,'_fetch',side_effect=[
                metadata('BTC-USDT-SWAP-L2orderbook-400lv-2026-11-11.tar.gz'),
                response(tar.getvalue()),metadata('BTC-USDT-SWAP-trades-2026-11-11.zip'),
                response(z.getvalue())]):
            result=archive.check_day(DAY,[candidate(),candidate(101),candidate(101,-1),candidate(99)])
        self.assertEqual(result['status'],'ok')
        buy,cross,sell,touch=result['results']
        self.assertEqual(buy['bids'],[[100,4],[98,2],[97,2],[96,2],[95,2]])
        self.assertEqual(buy['ask'],101)
        self.assertEqual(buy['through_ms'],DAY+1004)
        self.assertEqual(cross['status'],'post_only_cross')
        self.assertEqual(sell['status'],'passive_no_through_observed')
        self.assertEqual(touch['status'],'passive_no_through_observed')
        self.assertNotIn('https',json.dumps(result))

    def test_unreliable_books(self):
        for events in [(row(2000),),(row(0,'update'),row(1001)),
                       (row(0),row(archive.BAR+2000)),
                       (row(300,seqId=1),row(700,'update',prevSeqId=2),row(1100)),
                       (row(900,asks=[[99,1]]),row(1100)),(row(900),)]:
            target=DAY+1000+(archive.BAR if int(events[-1]['ts'])>DAY+archive.BAR else 0)
            rows=archive._book_rows(io.BytesIO(book_bytes(*events)),float('inf'),[target])
            self.assertEqual(archive._books(rows,[target]),{})

    def test_unavailable_keeps_book(self):
        error=HTTPError('private',429,'secret',{},None)
        with patch.object(archive,'_file',side_effect=[dict(filename='x'),error]), \
                patch.object(archive,'_stream',return_value=io.BytesIO(book_bytes(row(900),row(1001)))):
            report=archive.check_day(DAY,[candidate(),candidate(100,-1)])
        self.assertEqual(report['status'],'partial')
        self.assertEqual(report['results'][0]['bid'],100)
        self.assertEqual(report['results'][0]['status'],'unavailable')
        self.assertEqual(report['diagnostics'][-1]['error'],'HTTP_429')
        self.assertNotIn('secret',json.dumps(report))

    def test_invalid_candidate(self):
        for item in (candidate(at=DAY+1),candidate(float('nan')),candidate(side=0)):
            with self.assertRaises(ValueError):
                archive.check_day(DAY,[item])

    def test_trade_day_offset(self):
        with patch.object(archive,'_fetch',return_value=metadata('BTC-USDT-SWAP-trades-2026-11-12.zip')):
            self.assertIn('11-12',archive._file(1,DAY+16*3600000)['filename'])


if __name__=='__main__':
    unittest.main()
