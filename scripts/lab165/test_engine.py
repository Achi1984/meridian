import unittest
from engine import HOUR,run,shorts,_execution,_ratchet


T=20808*24*HOUR


def fixture():
    history={T+i*HOUR:(200-i,201-i,198-i,199-i) for i in range(-112,0)}
    history[T-2*HOUR]=(200,204,199,203)
    history[T-HOUR]=(203,204,196,197)
    history[T]=(197,198,195,196)
    history[T+HOUR]=(196,197,194,195)
    history[T+2*HOUR]=(210,211,209,210)
    bars=[dict(time=t+i*shorts.short.BAR,open=o,high=h,low=l,close=c,volume=1)
          for t,(o,h,l,c) in history.items() for i in range(4)]
    return bars,{t:.001 for t in history}


class Execution(unittest.TestCase):
    def test_control(self):
        bars,rates=fixture()
        for i in (1,2,3):
            end=T+i*HOUR
            ref=shorts.run(bars,rates,T,end)['compound']
            row=run(bars,rates,T,end,{T})
            for k,v in ref.items():
                if isinstance(v,list):
                    self.assertEqual(row[k],v)
                else:
                    self.assertAlmostEqual(row[k],v)
        self.assertEqual(run(bars,rates,T,end,set())['fills'],0)

    def test_post_and_queue(self):
        limit=100*1.0005
        self.assertEqual(_execution(1,100,limit,102,103),(False,None))
        self.assertEqual(_execution(1,100,100,102,limit),(True,None))
        self.assertEqual(_execution(1,100,100,102,limit+.01),(True,limit))
        self.assertEqual(_execution(2,100,100,102,limit+.01),(True,None))
        self.assertEqual(_execution(2,100,100,limit+.01,limit+.01),(True,limit))
        bars,rates=fixture()
        next(b for b in bars if b['time']==T)['high']=197.
        self.assertEqual(run(bars,rates,T,T+HOUR,{T},1)['fills'],0)

    def test_maker_costs_gap_and_funding(self):
        bars,rates=fixture()
        row=run(bars,rates,T,T+3*HOUR,{T},1)
        a=197*1.0005
        q=min(1000/a,5/(204*1.0003-a+.0002*a+.0005*204*1.0003))
        self.assertEqual((row['attempts'],row['posted'],row['fills'],row['closed']),(1,1,1,1))
        self.assertAlmostEqual(row['funding'],q*.001*(196+210))
        self.assertAlmostEqual(row['slippage'],q*210*.0003)
        for k,m in [('net',1),('stress',2)]:
            b=210*(1+m*.0003)
            self.assertAlmostEqual(row[k],q*(a-b-m*(.0002*a+.0005*b))+row['funding'])
        next(b for b in bars if b['time']==T)['high']=205.
        row=run(bars,rates,T,T+HOUR,{T},2)
        self.assertEqual((row['closed'],row['funding']),(1,0))
        self.assertAlmostEqual(row['net'],-5)

    def test_trailing_never_loosens(self):
        history={T-i*HOUR:(100,101,99,100) for i in range(23)}
        p=dict(stop=110,winner=False,risk=5)
        _ratchet(p,history,T,True,5)
        self.assertEqual(p['stop'],107)
        p['stop']=104
        _ratchet(p,history,T,True,3)
        self.assertEqual(p['stop'],104)
