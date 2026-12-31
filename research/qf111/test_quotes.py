import unittest

from quotes import compare_quotes, MIN

T=MIN*2


def raw(t,p):
    book=dict(request=t,asof=t+1,received=t+2,
              asks={'levels':[[str(p+1+i),'1'] for i in range(20)]},
              bids={'levels':[[str(p-i),'1'] for i in range(20)]})
    return dict(schema=1,ms=t//MIN*MIN,start=t,obs={'WLD:book':book,'ALGO:book':book})


def compare(rows,side=1,n=2):
    return compare_quotes(rows,'WLD',side,n,T,T+2*MIN)


class TestQuotes(unittest.TestCase):
    def test_long_and_short(self):
        rows=[raw(T+2*MIN+5,95),raw(T+5,100)]
        long=compare(rows)['strict']
        self.assertEqual(long['status'],'paired')
        self.assertEqual(long['early']['vwap'],99.5)
        self.assertEqual(long['early']['impact_bp'],50)
        self.assertAlmostEqual(long['net_delta'],10*(1-.0008))
        self.assertIsNone(long['early']['fill'])
        short=compare(rows,-1)['strict']
        self.assertEqual(short['early']['vwap'],101.5)
        self.assertAlmostEqual(short['net_delta'],-10*(1+.0008))
        algo=compare_quotes(rows,'ALGO-240',1,2,T,T+2*MIN)
        self.assertAlmostEqual(algo['strict']['net_delta'],100*(1-.0007))

    def test_boundary_and_deadline(self):
        rows=[raw(T+MIN+4,100),raw(T+3*MIN+3,95)]
        r=compare_quotes(rows,'WLD',1,1,T+6,T+2*MIN+6)
        self.assertEqual(r['strict']['status'],'unavailable')
        self.assertEqual(r['diagnostic']['status'],'paired')
        rows[0]['obs']['WLD:book']['received']+=1
        self.assertIsNone(compare_quotes(rows,'WLD',1,1,T+6,T+2*MIN+6)['diagnostic']['net_delta'])

    def test_no_retry_or_lookahead(self):
        bad=raw(T+1,100)
        bad['obs']['WLD:book']['asof']=T
        x=compare([raw(T+5,99),bad,raw(T+2*MIN+5,95)])
        for p in x.values():
            self.assertEqual(p['early']['status'],'invalid_book')
            self.assertIsNone(p['net_delta'])
        self.assertEqual(compare([raw(T,99)])['strict']['early']['status'],'no_book')

    def test_size_and_conflict(self):
        self.assertEqual(compare([raw(T+1,100)],n=21)['strict']['early']['status'],'insufficient_depth')
        self.assertEqual(compare([raw(T+1,100),raw(T+1,99)])['strict']['early']['status'],'invalid_book')
        with self.assertRaises(ValueError):
            compare([],n=True)

    def test_no_reuse(self):
        self.assertEqual(compare_quotes([raw(T+4,100)],'WLD',1,1,T,T+3)['strict']['status'],'same_book')
        rows=[raw(T+2,100),raw(T+5,99)]
        self.assertEqual(compare_quotes(rows,'WLD',1,1,T,T+4)['strict']['status'],'not_early')
