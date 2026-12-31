import unittest
from compare import build, assign, CAP, prior
from forward import paired_week, registry, FIRST, WEEK, ARMS, portfolio


def arm(n=0,p=0,lot=None):
    return dict(nominal=n,mark_pnl=p,lot=lot)


def sample(t):
    return dict(ms=t,source='a',cash_flow=0,balance=1000,opening_equity=1000,
                prior_lock=False,new_entry=False,arms={a:arm() for a in ARMS})


def fixture(start=FIRST):
    for t in range(start,start+WEEK,60000):
        yield dict(ms=t,exchange_ms=t,received_ms=t+1,source='a',rules='QF61-v1',
                   quality=True,U=dict(sample(t),rule_id='QF61-v1-U'),G=dict(sample(t),rule_id='QF61-v1-G'))


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d,cls.rows=build()

    def test_limit(self):
        for v in self.d['modes'].values():
            self.assertAlmostEqual(v['peak'],CAP)
            self.assertAlmostEqual(v['peak_stress_used'],10)
        self.assertAlmostEqual(self.d['modes']['G']['net'],14.6678512738)

    def test_equal(self):
        for key,f in [('equal_entries','sum_entries'),('equal_time_weighted','hours_usdt')]:
            r=self.d[key]
            self.assertAlmostEqual(r['U'][f],r['G'][f])
            self.assertTrue(all(v['factor']<=1 for v in r.values()))

    def test_effects(self):
        a,b=self.d['lot_effect'],self.d['lock_effect']
        self.assertAlmostEqual(a+b,self.d['net_delta'])
        self.assertAlmostEqual(a,0)
        self.assertEqual(len(self.d['by_changed_entry']),1)
        self.assertAlmostEqual(self.d['by_changed_entry'][0]['without'],0)

    def test_invariance(self):
        ts=list(prior.inputs())
        for m in ['U','lot','G']:
            full=assign(ts,m)
            for t in ts:
                k=t['arm'],t['start']
                self.assertAlmostEqual(full[k],assign([v for v in reversed(ts) if v['start']<=k[1]],m)[k])

    def test_books(self):
        self.assertEqual(len(self.d['books']),8)
        self.assertTrue(all(v['minimum_met'] and not v['fill_confirmed'] and
                            v['volume_usdt']<=CAP for v in self.d['books']))

    def test_overlap(self):
        a=sample(0)['arms']
        a['ALGO-120']=arm(50,-6,'A')
        a['ALGO-240']=arm(50,-4,'A')
        a['WLD']=arm(70,2,'W')
        self.assertTrue(portfolio(a,True)['breach'])
        a['ALGO-240']['lot']='B'
        with self.assertRaises(ValueError):
            portfolio(a,True)
        self.assertAlmostEqual(portfolio(a,False)['remaining'],.65)

    def test_calendar(self):
        self.assertEqual(registry(FIRST,{}),[])
        days=registry(FIRST+2*WEEK,{FIRST:fixture()})
        self.assertEqual([v['status'] for v in days],['shadow','unverified'])
        self.assertEqual(days[0]['values']['delta'],0)

    def test_bad_windows(self):
        t=FIRST
        for start,now,rows in [(t-WEEK,t,fixture()),(t,t+WEEK-1,fixture()),
                               (t+1,t+2*WEEK,fixture()),(t,t+WEEK,[])]:
            with self.assertRaises(ValueError):
                paired_week(start,now,rows)

    def test_pairing(self):
        for key,bad in [('source','b'),('ms',FIRST+1),('balance',float('nan')),('cash_flow',1),('rule_id','QF61-v1-U')]:
            r=fixture()
            x=next(r)
            x['G'][key]=bad
            self.assertEqual(registry(FIRST+WEEK,{FIRST:[x,*r]})[0]['status'],'unverified')
