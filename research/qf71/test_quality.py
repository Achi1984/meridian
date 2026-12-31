import json
import unittest
from unittest.mock import patch
import archive
from observe import MIN, book, paper
from quality import FIRST, WEEK, SEED, report, check, select

LEVELS={k:[[str((1000+i*sign)/1000),'10'] for i in range(1,21)]
        for k,sign in [('asks',1),('bids',-1)]}
BOOKS={k:book(LEVELS,k) for k in ('ALGO','WLD')}


def sample(t=FIRST,source='1-1'):
    clock=dict(request=t+1,asof=t+2,received=t+3)
    obs={k:dict(clock,position=None,net=v[2],closed=v[1]) for k,v in SEED.items()}
    for k,b in BOOKS.items():
        obs[k+':mark']=dict(clock,mark=1.)
        obs[k+':book']=dict(clock,**b)
    return dict(schema=1,ms=t,start=t,obs=obs,source=source,quality=True)


class TestQuality(unittest.TestCase):
    def test_stale_boundary(self):
        r=sample()
        v=r['obs']['WLD']
        v['asof']=v['received']-300000
        self.assertEqual(check(r),[])
        r['obs']['ALGO:mark']['received']+=1
        self.assertIn('WLD:stale',check(r))
        v['asof']=v['received']+1
        self.assertIn('WLD:stale',check(r))

    def test_invalid_first(self):
        r=sample()
        del r['obs']['ALGO:book']
        x=report([sample(source='2-1'),r],FIRST+MIN)
        self.assertEqual((x['valid'],x['duplicates']),(0,1))
        with self.assertRaises(ValueError):
            select([r,sample()])

    def test_open_funding(self):
        d=dict(live=False,mode='paper',market='ALGO-USDT-SWAP',minutes=120,version='V12.61',
               position=dict(at=FIRST,entry=1,qty=1000,entry_fee=.5,funding=.25),
               observed_until=FIRST,closed=1,cash=1001.25,initial=1000,net=2)
        self.assertEqual(paper('ALGO-120',d)['net'],2)

    def test_bad_book(self):
        with self.assertRaises(ValueError):
            book(dict(LEVELS,bids=LEVELS['asks']),'WLD')
        r=sample()
        r['obs']['WLD:book']['fill']=True
        self.assertIn('WLD:book:invalid',check(r))
        self.assertGreater(BOOKS['WLD']['asks']['impact_bp'],0)

    def test_no_shortcuts(self):
        r=sample()
        r['obs']['WLD:mark']['asof']=FIRST-1
        self.assertIn('WLD:mark:clock',check(r))
        with self.assertRaises(ValueError):
            paper('WLD',dict(orders_placed=True))

    def test_open_inherited(self):
        r=sample()
        r['obs']['WLD']['position']=dict(start=FIRST-1,side=1,entry=2,qty=50)
        x=report([r],FIRST+MIN)
        self.assertEqual(x['last_valid_paper']['paper_mark_pnl'],-50)
        self.assertIsNone(x['last_valid_paper']['margin_free'])
        self.assertIsNone(x['weeks'][0]['result'])

    def test_no_restart(self):
        x=report([sample(FIRST+WEEK)],FIRST+WEEK+MIN)
        self.assertEqual(x['weeks'][0]['missing'],10080)
        self.assertEqual(x['weeks'][1]['paired'],0)

    def test_prestart(self):
        r=sample(FIRST-MIN)
        r['obs']['WLD']['closed']+=2
        x=report([r,sample()],FIRST+MIN)
        self.assertEqual(x['first_failure'][1],'unverified seed')

    def test_full_week(self):
        rows=(sample(t) for t in range(FIRST,FIRST+WEEK,MIN))
        x=report(rows,FIRST+WEEK)
        self.assertEqual(x['weeks'][0]['paired'],10080)
        self.assertEqual(x['weeks'][0]['result']['G']['change'],0.)

    def test_archive(self):
        run=dict(id=1,created_at='2027-01-03T23:59:00Z')
        with patch.object(archive,'runs',return_value=[run]),patch.object(
                archive,'api',return_value=b'{"artifacts":[{"expired":false,"name":"qf71-1-1"}]}'),patch.object(
                archive,'member',return_value=json.dumps(sample()).encode()):
            self.assertEqual(list(archive.collect(FIRST)),[])
            self.assertEqual(list(archive.collect(FIRST+MIN)),[sample()])
