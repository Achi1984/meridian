import unittest
import bar120 as bar

D=bar.DAY
T=1733011200000+5*D
COINS=['TEST'+str(i) for i in range(25)]


def fixture(alt=1,btc=1):
    return {c:{T-j*D:500-j*(btc if c=='BTC' else alt) for j in range(202)}
            for c in COINS+['BTC']}


class BarTests(unittest.TestCase):
    def test_confirmed(self):
        for direction,phase in ((1,'bull'),(-1,'bear')):
            s=fixture(direction,direction)
            prev=bar.frame(s,COINS,T-D)
            self.assertEqual(prev['phase'],'neutral')
            self.assertEqual(bar.frame(s,COINS,T,prev)['phase'],phase)
            self.assertEqual(bar.frame(s,COINS,T+D,prev)['phase'],'neutral')
            self.assertEqual(bar.frame(s,COINS,T-D,prev)['phase'],'neutral')

    def test_mixed(self):
        s=fixture(-1)
        row=bar.frame(s,COINS,T,bar.frame(s,COINS,T-D))
        self.assertEqual((row['btc'],row['alts'],row['phase']),(100,0,'neutral'))

    def test_no_future(self):
        s=fixture()
        cap={str(T-5*D):{'date':'20241124','members':COINS}}
        r=bar.history(s,cap)[T]
        for c in s:
            s[c][T]=0.1
        self.assertEqual(bar.history(s,cap)[T],r)
        cap[str(T-5*D)]['date']='20241201'
        with self.assertRaises(ValueError):
            bar.history(s,cap)

    def test_flat(self):
        s=fixture(0,0)
        row=bar.frame(s,COINS,T,bar.frame(s,COINS,T-D))
        self.assertEqual((row['score'],row['phase']),(50,'neutral'))

    def test_missing(self):
        for coin in [COINS[0],'BTC']:
            s=fixture()
            del s[coin][T-17*D]
            self.assertEqual(bar.frame(s,COINS,T)['phase'],'unknown')

    def test_current(self):
        s=fixture()
        class Mock:
            confirm='1'
            def instruments(self): return {c:c for c in s}
            def now(self): return T+123456
            def _get(self,path,instId,bar,after,limit):
                return [[str(t),0,0,0,str(x),0,0,0,self.confirm] for t,x in s[instId].items() if t<after][:limit]
        feed=Mock()
        self.assertEqual(bar.current(feed,COINS),bar.frame(s,COINS,T,bar.frame(s,COINS,T-D)))
        feed.confirm='0'
        self.assertEqual(bar.current(feed,COINS)['phase'],'unknown')

    def test_peak_lag(self):
        s=fixture()
        for c in COINS:
            s[c][T-3*D]=1500
        r=bar.compare(s,COINS,{T-i*D:{'phase':'neutral'} for i in range(1,6)},T-5*D,T)
        self.assertEqual(r['lag'],2)


if __name__=='__main__':
    unittest.main()
