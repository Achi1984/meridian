import gzip
import io
import unittest
from collect import tape,TIMES
from report import execute,signal,summarize,fill

class TestFade(unittest.TestCase):
    def setUp(self):
        self.book={'b':[[99,50]],'a':[[100,50]]}

    def test_limit_touch_not_fill(self):
        for side,field,p in ((1,'sell',99),(-1,'buy',100)):
            for through in (None,p,p+side):
                self.assertEqual(execute(self.book,self.book,{field:through},side,'maker')['filled'],0)
            x=execute(self.book,self.book,{field:p-side},side,'maker')
            self.assertAlmostEqual(x['net'],-1.3)
            self.assertAlmostEqual(x['stress'],-2.6)

    def test_taker(self):
        x=execute(self.book,self.book,{},1,'taker')
        self.assertAlmostEqual(x['net'],-10-1990*.0011)
        self.assertEqual(fill([(100,2),(200,10)],1000,True),(6,1000))
        with self.assertRaises(ValueError):
            fill([(100,2)],1000,True)

    def test_filters(self):
        now=dict(mid=101,high=102,low=100,a=[[101,50]],b=[[100,10]])
        r=dict(quotes={'0':dict(mid=100),'30000':now},tape=dict(vol=[100,30]))
        x=signal(r,30)
        self.assertEqual(x['side'],-1)
        self.assertTrue(x['book'] and x['volume'] and x['exhaust'])
        now['mid']=100.1
        self.assertIsNone(signal(r,30))

    def test_nonfill_denominator(self):
        rows=[dict(filled=int(i>0),side=1,net=i,stress=i) for i in range(6)]
        x=summarize(rows)
        self.assertEqual((x['per_signal'],x['per_fill'],x['double_ex5']),(2.5,3,''))

    def test_tape_boundaries(self):
        q={s*1000+500:{'t':s*1000+500} for s in TIMES}
        data=b'timestamp,side,size,price\n-1,Sell,1,100\n0,Buy,1,110\n30,Buy,1,101\n30.5,Sell,1,88\n35.5,Sell,1,97\n35.501,Sell,1,80\n911,Buy,1,100\n'
        r=tape(io.BytesIO(gzip.compress(data)),0,q)
        self.assertEqual(r['vol'],[100,110])
        self.assertEqual(r['windows'][30]['sell'],97)

    def test_book_clock(self):
        from collect import replay
        import json
        def data():
            for i,t in enumerate(range(-3000,1801000,500)):
                p=100 if t<0 else 101 if t<=30000 else 105
                yield json.dumps(dict(ts=t,type='snapshot',data=dict(s='BTC',u=i,
                    b=[[p-1,10]],a=[[p+1,10]]))).encode()
        q=replay(data(),'BTC',0)
        self.assertEqual(q[0]['mid'],100)
        self.assertEqual(q[30000]['high'],101)
        self.assertEqual(q[30500]['a'][0][0],106)
        self.assertEqual(q[1800500]['t'],1800500)

    def test_trimmed_gate(self):
        rows=[dict(filled=1,side=(-1)**i,net=3,stress=1) for i in range(20)]
        self.assertEqual(summarize(rows)['passes'],1)
        self.assertEqual(summarize(rows[:-1])['passes'],0)
        for x in rows[:15]:
            x['stress']=-1
        self.assertEqual(summarize(rows)['passes'],0)

    def test_book_rejects_gaps_and_crossing(self):
        import json
        from collect import replay
        def event(t,u,px):
            return json.dumps(dict(ts=t,type='snapshot' if u==1 else 'delta',
                data=dict(s='BTC',u=u,b=[[px,10]],a=[[100,10]]))).encode()
        before=event(-2500,1,99)
        for after in (event(-1800,3,99),event(-1800,2,100),event(-1400,2,99)):
            with self.assertRaisesRegex(ValueError,'gap or crossed'):
                replay([before,after],'BTC',0)
