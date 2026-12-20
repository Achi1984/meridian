import unittest
from unittest.mock import patch
from io import BytesIO

from desk import classify, replay, THROUGH, EXPIRE
from forward import advance
from l2_archive import _trades
from study import BAR, DAY, START, imbalance, validate


class StudyTest(unittest.TestCase):
    def test_strict_arrival_and_tape(self):
        items=[dict(at=0,limit=100,side=1,delay_ms=d) for d in (100,250)]
        tape=b'instrument_name,side,price,created_time\nBTC-USDT-SWAP,sell,99,250\nBTC-USDT-SWAP,sell,100,251\n'
        seen,through=_trades(BytesIO(tape),float('inf'),items)
        self.assertEqual(seen,{0,1})
        self.assertEqual(set(through),{0})
        r=dict(items[0],book_ms=101,bid=100,ask=101,status=THROUGH,**through[0])
        self.assertEqual(classify(r,0,1,100,100),'missing')
        r['book_ms']=100
        self.assertEqual(classify(r,0,1,100,100),THROUGH)
        self.assertEqual(classify(r,0,1,100,250),'missing')
        with self.assertRaises(ValueError):
            validate({0:(1,100,99)},[])

    def test_direction(self):
        b=dict(bids=[[5,56]],asks=[[6,44]])
        self.assertTrue(imbalance(b,1))
        self.assertFalse(imbalance(b,-1))

    def test_trailing_next_bar(self):
        r=dict(at=0,side=1,limit=100,book_ms=999,bid=100,ask=101,
               status=THROUGH,through_ms=1500,through_price=99.9)
        for side in (1,-1):
            order=dict(r,side=side,bid=99,through_price=100-side*.1)
            bars=[dict(time=0,open=100,low=99 if side==1 else 97,
                       high=103 if side==1 else 101,close=100+side*3),
                  dict(time=BAR,open=100+side*3,low=97,high=103,close=100)]
            result=replay(bars,dict(funding={}),{0:(side,100,100-side*2)},
                          {0:order},1,False,trailing=True)
            t,=result['trades']
            self.assertEqual(t['exit_time'],2*BAR)
            self.assertEqual(t['last_trail'],100+side)
            self.assertGreater(t['net'],0)

    @patch('forward.history')
    def test_forward_cutoff(self,history):
        state=advance(None,START+2*DAY-1)
        history.assert_not_called()
        bars=[dict(time=t,open=100,high=101,low=99,close=100,volume=1)
              for t in range(START-DAY,START+DAY,BAR)]
        history.return_value=bars,dict.fromkeys(range(START-DAY,START+DAY,32*BAR),0.)
        new=advance(state,START+2*DAY)
        self.assertEqual(new['end'],START+DAY)
        self.assertEqual(len(new['accounts']),16)
        self.assertEqual(new,advance(new,START+2*DAY))
        history.assert_called_once_with(START-DAY,START+DAY)
        with self.assertRaises(ValueError):
            advance(dict(new,revision='changed'),START+3*DAY)

    def test_incomplete_or_duplicate_tape(self):
        items=[dict(at=0,limit=100,side=1,delay_ms=5000,volume=1.5)]
        tape=b'instrument_name,side,price,created_time,size,trade_id\nBTC-USDT-SWAP,buy,101,6000,1,1\n'
        with self.assertRaisesRegex(ValueError,'volume_mismatch'):
            _trades(BytesIO(tape),float('inf'),items)
        for ident in (b'1',b'2'):
            full=tape+b'BTC-USDT-SWAP,sell,99,8000,0.5,'+ident+b'\n'
            if ident==b'1':
                with self.assertRaisesRegex(ValueError,'identity'):
                    _trades(BytesIO(full),float('inf'),items)
            else:
                self.assertEqual(_trades(BytesIO(full),float('inf'),items)[1][0]['through_ms'],8000)

    def test_freeze_costs(self):
        state=advance(None,START)
        with patch.dict('forward.COST',fee_bps=6):
            with self.assertRaisesRegex(ValueError,'cohort changed'):
                advance(state,START)
