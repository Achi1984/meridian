import io
import json
import unittest
from unittest.mock import patch
import zipfile

import audit
from audit import FIRST, MIN, ARMS, forward, reconcile, moves
from events import journal, latency, outstanding, receipt_peak
from budget import replay, CAP


def row(t=FIRST):
    return dict(ms=t,start=t+1,source='1-1',kind='provisional_model',eligible_for_qf71=False,
                arms={k:dict(mark_ms=t+1,received=t+5,mark=100.,events=[],position=None,
                             boundary=FIRST) for k in ARMS})


def leg(arm='ALGO-120'):
    return dict(arm=arm,start=FIRST,end=FIRST+120*MIN,entry_known=FIRST+20*MIN,
                exit_known=FIRST+145*MIN,known=FIRST+145*MIN,entry=100.,qty=10.,side=1,
                net=1.,fees=1.,slippage=0.,funding=0.)


class TestAudit(unittest.TestCase):
    def test_duplicates(self):
        r=row()
        event=dict(at=FIRST,provisional=True,action='entry',side=1)
        r['arms'][ARMS[0]]['events']=[event]
        later=row(FIRST+MIN)
        later['arms'][ARMS[0]]['events']=[event]
        x=reconcile(journal([leg()],{}),[later,r,r],FIRST,FIRST+2*MIN)
        self.assertEqual((x['duplicates'],x['repeat_events']),(1,1))
        self.assertEqual(x['counts'],{'observed_before_receipt':1})

    def test_same_sample_collision(self):
        r=row()
        r['arms']['WLD']['events']=[dict(at=FIRST,provisional=True,action='entry',side=1)]*2
        with self.assertRaises(ValueError):
            reconcile({},[r],FIRST,FIRST+MIN)

    def test_no_repair(self):
        r=row()
        later=row()
        later['start']+=1
        later['arms'][ARMS[0]]['events']=[dict(at=FIRST,provisional=True,action='entry',side=1)]
        r['arms'][ARMS[0]]=dict(gap='clock')
        x=reconcile(journal([leg()],{}),[later,r],FIRST,FIRST+2*MIN)
        self.assertEqual((x['missing'],x['counts']),(1,{'journal_only':1}))
        self.assertEqual(x['arm_gaps'],{'ALGO-120':1})

    def test_wld_round_trip(self):
        t=dict(leg('WLD'),end=FIRST+30*MIN,exit_bar_ms=FIRST,entry_known=FIRST+31*MIN,
               exit_known=FIRST+31*MIN,qty=1.)
        legs=journal([t],{})
        r=row()
        r['arms']['WLD']['events']=[dict(at=FIRST,provisional=True,action=x,side=1) for x in ('entry','exit')]
        self.assertEqual(reconcile(legs,[r],FIRST,FIRST+MIN)['counts'],{'observed_before_receipt':2})
        self.assertEqual(latency(legs)['WLD']['exit']['median_minutes'],1.)

    def test_same_commit_second(self):
        r=row()
        r['arms']['ALGO-120']['events']=[dict(at=FIRST,provisional=True,action='entry',side=1)]
        legs=journal([dict(leg(),entry_known=FIRST+999)],{})
        self.assertEqual(reconcile(legs,[r],FIRST,FIRST+MIN)['counts'],{'late_or_equal':1})

    def test_disagree(self):
        r=row()
        r['arms']['WLD']['events']=[dict(at=FIRST,provisional=True,action='entry',side=-1)]
        x=reconcile({('WLD','entry',FIRST,1):FIRST+MIN},[r],FIRST,FIRST+MIN)
        self.assertEqual(x['counts'],{'journal_only':1,'unconfirmed':1})
        r['eligible_for_qf71']=True
        with self.assertRaises(ValueError):
            reconcile({},[r],FIRST,FIRST+MIN)

    def test_delayed_release_distinct_from_observed(self):
        a=leg()
        b=dict(leg('ALGO-240'),start=a['end'],end=FIRST+360*MIN,
               entry_known=FIRST+150*MIN,known=FIRST+390*MIN,exit_known=FIRST+390*MIN)
        m=replay([a,b])
        self.assertAlmostEqual(outstanding([a,b],{},m)['G']['peak_nominal'],2*CAP)
        self.assertAlmostEqual(receipt_peak([a,b],{},m)['G']['peak_nominal'],CAP)

    def test_positions_must_match(self):
        a=leg()
        m=replay([a])
        r=row()
        self.assertEqual(moves([a],{},m,[r],FIRST,FIRST+MIN)['matched_active_minutes'],0)
        r['arms']['ALGO-120']['position']=a
        for arm in ARMS[:2]:
            r['arms'][arm]['mark']=93.
        result=moves([a],{},m,[r],FIRST,FIRST+MIN)
        self.assertEqual(result['conditional_before_costs']['U']['threshold_samples'],1)
        self.assertFalse(result['eligible_for_qf71'])

    def test_unknown_is_not_flat(self):
        r=forward([],FIRST+MIN)
        self.assertEqual(r['weeks'][0]['missing'],1)
        self.assertIsNone(r['continuous_prefix']['observed'])

    def test_only_scheduled(self):
        buf=io.BytesIO()
        with zipfile.ZipFile(buf,'w') as z:
            z.writestr('shadow.jsonl',json.dumps(row()))
        run=dict(id=1,created_at='2027-01-04T00:00:00Z',head_branch='main',event='schedule',
                 head_repository=dict(full_name=audit.ledger.REPO),run_attempt=1,status='completed')
        with patch.object(audit,'api',side_effect=[
                json.dumps(dict(workflow_runs=[dict(run,run_attempt=2),dict(run,event='push'),run])),
                json.dumps(dict(artifacts=[dict(name='qf81-1-1',id=4,expired=False)])),buf.getvalue()]):
            self.assertEqual(list(audit.shadow_rows(FIRST,FIRST+MIN)),[row()])
