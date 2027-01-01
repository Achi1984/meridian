import json
import unittest
from collect import replay
from report import trade,fill,summarize


class TestSeconds(unittest.TestCase):
    def test_depth(self):
        self.assertEqual(fill([(100,2),(200,10)],1000,True),(6,1000))
        with self.assertRaises(ValueError):
            fill([(100,2)],1000,True)

    def test_directions(self):
        a,b = dict(a=[(100,20)],b=[(99,20)]),dict(a=[(102,20)],b=[(101,20)])
        self.assertAlmostEqual(trade(a,b,1)['stress'],10-2010*.0022)
        self.assertAlmostEqual(trade(a,b,-1)['net'],(-3-201*.0011)*1000/99)

    def test_trim(self):
        for size in (5,19,20):
            rows=[dict(status='ok',side=(-1)**i,gross=2,net=2,stress=i+1) for i in range(size)]
            result=summarize(rows)
            self.assertEqual(result['passes'],int(size==20))
            self.assertEqual(result['double_ex5'],'' if size==5 else (size-4)/2)

    def test_first_after_and_bad_sequence(self):
        def event(t,u,changes):
            return json.dumps(dict(ts=t,type='snapshot' if u==1 else 'delta',
                data=dict(u=u,s='BTC',a=changes,b=[['99','2']]))).encode()
        before=event(1499,1,[['100','1']])
        at=event(1501,2,[['100','0'],['101','1']])
        lost=event(2000,4,[])
        late=event(4100,5,[])
        q=replay([before,at,lost,late],'BTC',0)
        self.assertTrue(q[1500]['ok'])
        self.assertEqual(q[1500]['a'],[('101','1')])
        self.assertFalse(q[3000]['ok'])
        self.assertFalse(q[3000]['valid'])

    def test_crossed(self):
        row=json.dumps(dict(ts=1500,type='snapshot',data=dict(s='BTC',u=1,a=[['99','2']],b=[['100','2']]))).encode()
        self.assertFalse(replay([row,row],'BTC',0)[1500]['ok'])
