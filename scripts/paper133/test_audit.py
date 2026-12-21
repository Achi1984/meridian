import json
import unittest
from audit import audit, blob_sha, decode, inspect, SPECS, HOUR, DAY

NOW = 20808 * DAY + 18 * HOUR


def state(branch, **updates):
    version, family, role, initial, mode, variant = SPECS[branch]
    s = dict(version=version, live=False, role=role, initial=initial, mode=mode,
             start=NOW-2*DAY, observed_until=NOW-HOUR//2, status='observing',
             equity=initial, net=0, closed=0)
    if family == 'single':
        s.update(market=variant+'-USDT-SWAP',position=None)
    else:
        s.update(positions={},realized=0)
    if family in ('maker','young'):
        s.update(pending={})
    if family == 'maker':
        s.update(coverage=dict(available=['BTC'],incomplete=['SOL'],unavailable=['ETH']))
    if family == 'young':
        s.update(variant=variant,young=['NIGHT'],eligible=['NIGHT'])
    if family == 'phase':
        s.update(variant=variant,start=NOW//DAY*DAY-DAY,
                 observed_until=NOW//DAY*DAY,heartbeat=NOW-HOUR)
    s.update(updates)
    return s


def receipt(s):
    raw=json.dumps(s,sort_keys=True)
    return dict(raw=raw,blob_sha=blob_sha(raw))


class AuditTest(unittest.TestCase):
    def row(self, branch, s, now=NOW):
        return inspect(branch, receipt(s), now)

    def test_inventory_and_missing(self):
        r=audit({},NOW)
        self.assertEqual(len(r['accounts']),21)
        self.assertEqual(r['counts'],{'missing':21})
        self.assertEqual(r['qualification'],'not_evaluated')
        self.assertTrue(all('equity_usdt' not in x for x in r['accounts']))

    def test_every_identity(self):
        r=audit({b:receipt(state(b)) for b in SPECS},NOW)
        self.assertEqual(r['counts'],{'fresh':21})
        self.assertEqual(sum(x['role']=='forward' for x in r['accounts']),5)
        self.assertTrue(all(x['closed']==0 for x in r['accounts']))
        self.assertNotIn('total_capital',r)

    def test_mismatch_and_paper_only(self):
        cases=[dict(live=True),dict(initial=999),dict(version='V12.50'),dict(market='BTC-USDT-SWAP'),dict(role='forward')]
        for c in cases:
            with self.subTest(c=c):
                b='v12-algo-paper'
                self.assertEqual(self.row(b,state(b,**c))['health'],'invalid')

    def test_legacy_role_only(self):
        b='v12-algo-paper'
        s=state(b); del s['role']
        self.assertEqual(self.row(b,s)['role'],'paper')
        b='v12-etc-480'; s=state(b); del s['role']
        self.assertEqual(self.row(b,s)['health'],'invalid')

    def test_corrupt_blob_duplicate_and_nonfinite(self):
        b='v12-algo-paper'
        e=receipt(state(b)); e['raw']+=' '
        self.assertEqual(inspect(b,e,NOW)['health'],'invalid')
        for raw in ('{"live":false,"live":true}','{"p":NaN}'):
            with self.assertRaises(ValueError):
                decode(raw)

    def test_source_age_boundary(self):
        b='v12-algo-paper'
        for age, expected in ((HOUR,'fresh'),(HOUR+1,'stale'),(-1,'invalid')):
            self.assertEqual(self.row(b,state(b,observed_until=NOW-age))['health'],expected)

    def test_daily_warmup_and_deadline(self):
        b='v12-phase-switch'; start=(NOW//DAY+1)*DAY
        s=state(b,start=start,observed_until=0,status='warmup',heartbeat=NOW)
        self.assertEqual(self.row(b,s)['health'],'warmup')
        self.assertEqual(self.row(b,s,start+3*HOUR-1)['health'],'warmup')
        self.assertEqual(self.row(b,s,start+3*HOUR)['health'],'stale')
        s.update(observed_until=start,heartbeat=start+HOUR,status='observing')
        self.assertEqual(self.row(b,s,start+3*HOUR)['health'],'fresh')
        self.assertEqual(self.row(b,s,start+DAY+3*HOUR)['health'],'stale')

    def test_daily_grace_and_inconsistent_state(self):
        b='v12-phase-bull'; s=state(b)
        day=(NOW//DAY+1)*DAY
        self.assertEqual(self.row(b,s,day+2*HOUR)['health'],'fresh')
        self.assertEqual(self.row(b,s,day+3*HOUR)['health'],'stale')
        self.assertEqual(self.row(b,dict(s,status='warmup'))['health'],'invalid')

    def test_accounting_basis_and_unknown_costs(self):
        b='v12-algo-paper'
        r=self.row(b,state(b,equity=990,net=2,position={'open':1},closed=1))
        self.assertEqual((r['total_net_usdt'],r['realized_net_usdt']),(-10,2))
        self.assertIsNone(r['reported_cost_usdt'])
        self.assertIsNone(r['reported_funding_usdt'])
        b='v12-maker108'
        r=self.row(b,state(b,equity=5002,net=2,realized=-1,cost=.5,funding=-.1))
        self.assertEqual((r['realized_net_usdt'],r['total_net_usdt']),(-1,2))
        self.assertEqual(r['reported_funding_usdt'],-.1)
        self.assertEqual(self.row(b,state(b,equity=5002,net=0))['health'],'invalid')

    def test_blocked_is_not_inactive_and_risk_separate(self):
        b='v12-maker108'
        r=self.row(b,state(b,blocked=4,missed=0))
        self.assertEqual(r['activity'],'blocked_entries_observed')
        self.assertEqual(r['blocked'],4)
        self.assertEqual(r['coverage'],{'eligible':1,'universe':3})
        self.assertEqual(self.row(b,state(b,pending={'BTC':{}},blocked=4))['activity'],'pending')
        b='v12-young-adaptive'
        self.assertEqual(self.row(b,state(b,status='daily'))['activity'],'risk_pause_or_halt')
        self.assertEqual(self.row(b,state(b,eligible=['BTC']))['health'],'invalid')

    def test_unexpected_and_invalid_numbers(self):
        with self.assertRaises(ValueError): audit({'unrecognized':{}},NOW)
        b='v12-algo-paper'
        for update in (dict(closed=True),dict(equity=True),dict(cost=-1),dict(position=[]),dict(start=NOW+1)):
            self.assertEqual(self.row(b,state(b,**update))['health'],'invalid')

    def test_stale_not_turned_into_zero(self):
        b='v12-icp-paper'
        r=self.row(b,state(b,observed_until=NOW-2*HOUR,equity=997,net=-3,closed=1))
        self.assertEqual((r['health'],r['total_net_usdt']),('stale',-3))


if __name__ == '__main__':
    unittest.main()
