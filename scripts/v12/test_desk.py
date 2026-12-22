import json
from pathlib import Path
import unittest
from unittest.mock import patch

import desk
from sweep import BAR


def book(**kw):
    return dict(dict(at=0,side=1,limit=100,book_ms=991,bid=100,ask=100.1,
                     bids=[[100,1000]],asks=[[100.1,1000]],through_ms=1300,
                     through_price=99.9,status=desk.THROUGH),**kw)


class DepthTest(unittest.TestCase):
    def test_seed(self):
        rows=json.loads(Path(__file__).with_name('ls11_evidence.json').read_text())['results']
        self.assertEqual(len(set(x['at'] for x in rows)),23)
        for x in rows:
            self.assertEqual(desk.classify(x,x['at'],x['side'],x['limit']),x['status'])

    def test_classification(self):
        for row in (None,book(book_ms=-1),book(book_ms=1001),book(through_ms=BAR),
                    book(through_ms=1000),book(through_price=100),book(side=-1),
                    book(limit=99),book(at=BAR),book(bid=101),book(ask=100)):
            self.assertEqual(desk.classify(row,0,1,100),'missing')
        self.assertEqual(desk.classify(book(),0,1,100),desk.THROUGH)
        short=book(side=-1,bid=99,through_price=101)
        self.assertEqual(desk.classify(short,0,-1,100),desk.THROUGH)

    def test_gate(self):
        self.assertEqual(desk.gate(book(),1,1,100,1.5,1)[0],'pass')
        self.assertEqual(desk.gate(book(),1,1,100,1.5,2)[0],'cost')
        self.assertEqual(desk.gate(book(bids=[[100,1]]),1,1,100,10,1)[0],'depth')
        self.assertEqual(desk.gate(book(asks=[[100.1,1]]),-1,1,100,10,1)[0],'depth')
        self.assertEqual(desk.gate(book(bids=[[100,1],[98,100]]),1,1,100,2,1)[0],'cost')

    def test_stop_first_and_missing(self):
        bars=[dict(time=0,open=100,close=100,low=97,high=110)]
        def replay(books,stop=False):
            return desk.replay(bars,dict(funding={},stopped=stop),{0:(1,100,98)},books,1,False)
        self.assertEqual(replay({})['status'],'missing')
        self.assertFalse(replay({0:book()},True)['fills'])
        result=replay({0:book()})
        self.assertEqual(result['trades'][0]['reason'],'stop')
        self.assertAlmostEqual(result['equity'],995)
        bars[0]['low']=99
        self.assertEqual(replay({0:book()})['open'],1)

    def test_refresh(self):
        bars=[dict(time=0,close=100),dict(time=BAR,close=100)]
        hit=book(at=BAR,book_ms=BAR+991,through_ms=BAR+1200)
        with patch.object(desk,'permits',return_value={}),patch.object(desk,'falling',return_value={0:True}), \
             patch.object(desk,'_signals',return_value=[(1,98)]),patch('l2_archive.check_day') as load:
            load.return_value={'results':[hit]}
            self.assertEqual(desk.refresh(bars,{'tick':.1},[hit]),[hit])
            load.assert_not_called()
            self.assertEqual(desk.refresh(bars,{'tick':.1},[]),[hit])
            load.assert_called_once_with(0,[dict(at=BAR,side=1,limit=100.)])
