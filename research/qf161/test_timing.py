import unittest
from timing import ARMS, MIN, latency, monitor, probe, full_size, compare_quotes


def book(req, source='extra', size=1):
    b = dict(request=req, received=req+2, asof=req+1,
             bids=dict(levels=[[100-i,size] for i in range(20)]),
             asks=dict(levels=[[101+i,size] for i in range(20)]))
    r = dict(ms=0, start=req, source=source, schema=1,
             obs={'ALGO:book': b,'WLD:book': b})
    if source=='extra':
        r['trigger']=0
    return r


def model():
    return dict(ms=0, start=1, source='extra', kind='provisional_model', eligible_for_qf71=False,
                arms={a: dict(received=10,mark_ms=8) for a in ARMS})


class Test(unittest.TestCase):
    def test_equal(self):
        self.assertEqual(probe([book(10)], 'WLD',10), ('no_book',None))

    def test_latency(self):
        self.assertEqual(probe([book(14)],'WLD',10),('quoted',6))
        self.assertEqual(latency(range(1,21)),dict(p50=10,p95=19,maximum=20))
        self.assertIsNone(latency([]))

    def test_late(self):
        self.assertEqual(probe([book(MIN-2)],'WLD',10)[0],'invalid_book')

    def test_stale_not_replaced(self):
        b=book(11)
        b['obs']['WLD:book']['asof']=10
        self.assertEqual(probe([book(22),b],'WLD',10)[0],'invalid_book')

    def test_conflict(self):
        self.assertEqual(probe([book(12),book(12,size=2)],'WLD',10)[0],'invalid_book')

    def test_missing(self):
        d=monitor([],[],0,MIN,set())
        self.assertEqual(d['joint']['longest'],1)

    def test_trigger(self):
        b=book(22)
        b['trigger']=MIN
        with self.assertRaises(ValueError):
            monitor([model()],[b],0,MIN,{'extra'})

    def test_gap_not_repaired(self):
        r=model()
        r['arms']['WLD']={'gap':'price'}
        d=monitor([r],[book(12)],0,MIN,{'extra'})
        self.assertEqual(d['joint']['observed'],0)
        self.assertEqual(d['arms']['WLD']['combined'],{})

    def test_paired_grid(self):
        d=monitor([model()],[book(7,'regular'),book(14)],0,2*MIN,{'extra'})
        self.assertEqual(d['joint']['observed'],1)
        self.assertEqual(d['arms']['WLD']['changes'],{'no_book -> quoted':1})

    def test_depth(self):
        r=compare_quotes([book(11)],'WLD',1,21,10,20)['strict']
        self.assertEqual(r['early']['status'],'insufficient_depth')
        self.assertIsNone(r['net_delta'])

    def test_costs(self):
        for side, gross in [(1,199),(-1,203)]:
            a=compare_quotes([book(12),book(25)],'WLD',side,2,10,20)['strict']
            self.assertEqual(a['status'],'paired')
            self.assertAlmostEqual(a['early']['net'],side*gross-gross*.0008)

    def test_no_reservation(self):
        e=dict(arm='WLD',selection='first',reserved=0,
               windows={'journal':{'strict':dict(early={'contracts':2},late={'contracts':2})}})
        self.assertEqual(full_size({'exits':[e]},[])[0]['status'],'not_replayable')

    def test_replay_mismatch(self):
        pair=compare_quotes([book(12),book(25)],'WLD',1,2,10,20)['strict']
        e=dict(arm='WLD',selection='first',reserved=200,status='confirmed',
               position_side=1,model_seen=10,journal_seen=20,windows={'journal':{'strict':pair}})
        with self.assertRaises(ValueError):
            full_size(dict(begin=0,end=MIN,exits=[e]),[])
