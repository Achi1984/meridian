"""Offline transition tests. All post-seed observations are synthetic."""
from copy import deepcopy
import unittest

from pair import ARMS, CAP, FIRST, MINUTE, SEED, WEEK, Pair, allocate


def row(t=FIRST):
    return dict(ms=t,exchange_ms=t+1,received_ms=t+2,source='test',quality=True,
                arms={k:dict(closed=v[1],net=v[2],position=None,mark=100.) for k,v in SEED.items()})


def next_minute(r):
    s = deepcopy(r)
    for k in ('ms','exchange_ms','received_ms'):
        s[k] += MINUTE
    return s


def enter(r,arm):
    r['arms'][arm]['position'] = dict(start=r['ms'],side=1,entry=100.)


def close(r,arm,net):
    a = r['arms'][arm]
    a['position'] = None
    a['closed'] += 1
    a['net'] += net


class TestPair(unittest.TestCase):
    def test_changed_nominal(self):
        r = row()
        enter(r,'WLD')
        r['arms']['WLD']['position']['qty'] = 2.
        with self.assertRaises(ValueError):
            Pair().step(r)

    def test_limit_and_partial_release(self):
        requests = {'ALGO-120':90.,'ALGO-240':60.,'WLD':50.}
        u = allocate(requests,{},False)
        g = allocate(requests,{},True)
        self.assertAlmostEqual(sum(u.values()),CAP)
        self.assertAlmostEqual(sum(g.values()),140.)
        self.assertAlmostEqual(g['ALGO-120'],54.)
        self.assertAlmostEqual(g['ALGO-240'],36.)
        new = allocate({'ALGO-120':90.,'WLD':60.},{'ALGO-240':36.},True)
        self.assertEqual(new,{'WLD':60.})

    def test_joint_timestamps(self):
        r,p = row(),Pair()
        for a in ARMS:
            enter(r,a)
        out = p.step(r)
        for k in ('U','G'):
            legs = out[k]['arms']
            self.assertAlmostEqual(sum(v['nominal'] for v in legs.values()),CAP)
            self.assertEqual(legs['ALGO-120']['lot']==legs['ALGO-240']['lot'],k=='G')
            self.assertEqual(out[k]['rule_id'],'QF61-v1-'+k)
        self.assertGreater(out['G']['arms']['WLD']['nominal'],out['U']['arms']['WLD']['nominal'])

    def test_separate_exit_and_reentry(self):
        r,p = row(),Pair()
        for a in ARMS[:2]:
            enter(r,a)
        old = p.step(r)['G']['arms']['ALGO-120']['nominal']
        s = next_minute(r)
        close(s,'ALGO-120',20.)
        out = p.step(s)
        self.assertAlmostEqual(out['G']['balance'],1000+old*.02)
        self.assertAlmostEqual(p.variance['ALGO-120'],.94*SEED['ALGO-120'][3]+.06*.02**2)
        t = next_minute(s)
        enter(t,'ALGO-120')
        out = p.step(t)
        self.assertTrue(out['U']['new_entry'])
        self.assertFalse(out['G']['new_entry'])
        v = next_minute(t)
        close(v,'ALGO-120',10.)
        self.assertAlmostEqual(p.step(v)['G']['balance'],1000+old*.02)

    def test_inherited_and_history(self):
        p = Pair(history={'WLD':[2.]})
        r = row()
        close(r,'WLD',2.)
        enter(r,'WLD')
        r['arms']['WLD']['position']['start']-=MINUTE
        self.assertFalse(p.step(r)['U']['new_entry'])
        old = p.variance['WLD']
        s = next_minute(r)
        close(s,'WLD',-3.)
        self.assertEqual(p.step(s)['U']['balance'],1000.)
        self.assertAlmostEqual(p.variance['WLD'],.94*old+.06*.03**2)

    def test_lock_until_flat(self):
        p,r = Pair(),row()
        enter(r,'ALGO-120')
        p.step(r)
        s = next_minute(r)
        for a in ARMS[:2]:
            s['arms'][a]['mark'] = 90.
        p.step(s)
        t = next_minute(s)
        close(t,'ALGO-120',-100.)
        enter(t,'WLD')
        out = p.step(t)
        self.assertTrue(out['G']['prior_lock'])
        self.assertFalse(out['G']['new_entry'])
        self.assertFalse(p.locked['G'])

    def test_prior_equity(self):
        r,p = row(FIRST+WEEK-MINUTE),Pair()
        enter(r,'WLD')
        r['arms']['WLD']['mark'] = 110.
        out = p.step(r)
        pnl = out['U']['arms']['WLD']['mark_pnl']
        s = next_minute(r)
        self.assertAlmostEqual(p.step(s)['U']['opening_equity'],1000.+pnl)

    def test_fail_closed(self):
        for issue in ('gap','missing','late','count','bad_net','mark','quality','future','unknown'):
            p = Pair()
            p.step(row())
            s = row(FIRST+MINUTE)
            if issue=='gap':
                s=next_minute(s)
            if issue=='missing':
                s['arms'].pop('WLD')
            if issue=='late':
                enter(s,'WLD')
                s['arms']['WLD']['position']['start']=FIRST
            if issue=='count':
                s['arms']['WLD']['closed']+=1
            if issue=='bad_net':
                s['arms']['WLD']['net']+=.1
            if issue=='mark':
                s['arms']['WLD']['mark']=float('nan')
            if issue=='quality':
                s['quality']=False
            if issue=='future':
                s['exchange_ms']+=MINUTE
            if issue=='unknown':
                s['arms']['ALGO-120']['mark']=101.
            with self.assertRaises(ValueError,msg=issue):
                p.step(s)
            with self.assertRaises(ValueError):
                p.step(row(FIRST+MINUTE))
