import unittest
from audit80 import *
class Checks(unittest.TestCase):
    def test_journals(self):
        manifest={(b,f):h for b,ref,f,h in (line.split() for line in (root/'raw80/single.tsv').read_text().splitlines())}
        for b in read('raw80/refs.json'):
            for f in (root/'raw80'/b).glob('*.json'):
                self.assertEqual(hashlib.sha256(f.read_bytes().rstrip()).hexdigest(),manifest[(b,f.name)])
        rows=ranking()
        self.assertEqual(sum(r['closed'] for r in rows),71)
        self.assertEqual(sum(bool(r['closed']) for r in rows),17)
    def test_overlap(self):
        def exits(k):
            return {(t['coin'],t['at']):t for f in (root/'raw80'/('v12-'+k+'-5000')).glob('*.json') for t in json.loads(f.read_bytes()) if t['action']=='exit'}
        p,c=exits('portfolio'),exits('corr')
        self.assertEqual(len(c),8)
        self.assertTrue(all(p[k]==v for k,v in c.items()))
        self.assertEqual(p.keys()-c.keys(),{('ICP',1797979500000)})
    def test_cub(self):
        c=read('current75/cub.json')
        self.assertEqual([x['legs'] for x in gold(c)],[2,3])
        c['trades'].append(next(t for t in c['trades'] if t['symbol']=='XAU/USD'))
        with self.assertRaises(ValueError):gold(c)
    def test_gold_net(self):
        c=read('current75/cub.json')
        next(t for t in c['trades'] if t['symbol']=='XAU/USD')['fees']=1
        with self.assertRaises(ValueError):gold(c)
    def test_execution(self):
        g=read('gate60.json')
        timing=read('receive52.json')
        r=execution(g,timing)
        self.assertEqual(sum(x['excess']<=0 for x in r),3)
        self.assertTrue(all(x['stress_excess']>0 for x in r))
        g['rows'][0]['enter'][0][1]+=1
        with self.assertRaises(ValueError):execution(g,timing)
    def test_old(self):
        self.assertFalse(old()['current'])
    def test_missing(self):
        self.assertTrue(all('closed_dd' not in x for x in ranking() if not x['closed']))
    def test_release(self):
        self.assertFalse(audit()['release'])
