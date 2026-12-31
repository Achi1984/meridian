from copy import deepcopy
import io
import json
import unittest
from unittest.mock import patch
import zipfile

import daily
from report import summarize
from shadow import ARMS, MIN, ROUTES, STEP, algo, build, candles, short, long
from test_wld import seed, T

BAR=short.BAR
END=1800000000000//short.DAY*short.DAY


def setup(engine):
    n=120 if engine is short else 240
    rows=[[t,100.,101.,99.,100.,1.,t!=END] for t in range(END-2*short.DAY,END+BAR,BAR)]
    rows[-2][1:6]=[104.,105.,99.,100.,3.]
    rates={t:0. for t in range(rows[0][0],END+BAR,8*60*MIN)}
    funding=[dict(fundingTime=t,instId='ALGO-USDT-SWAP',realizedRate=v) for t,v in rates.items()]
    history=[dict(time=t,open=o,high=h,low=l,close=c,volume=v) for t,o,h,l,c,v,_ in rows[-98:-1]]
    state=dict(minutes=n,market='ALGO-USDT-SWAP',mode='paper',live=False,initial=1000,
               version=engine.VERSIONS['ALGO'],start=engine.START,next=END,observed_until=END,
               cash=1000.,equity=1000.,net=0.,closed=0,position=None,tail=engine.fingerprint(history,rates))
    return state,rows,funding


def row(t):
    arms={}
    for name in ARMS:
        step=STEP[name.split('-')[0]]
        b=t//step*step
        arms[name]=dict(boundary=b,through=b+step,received=t+5,mark_ms=t+2,
                        paper_age_ms=t+5-b,position=None,events=[],gross=0.,open_move=0.,
                        paper=dict(position=None,closed=10))
    return dict(ms=t,start=t,source='1-1',kind='provisional_model',eligible_for_qf71=False,arms=arms)


class TestShadow(unittest.TestCase):
    def test_both_ledger_engines(self):
        for engine in (short,long):
            state,bars,rates=setup(engine)
            old=deepcopy(state)
            p,events=algo(state,bars,rates)
            self.assertEqual(p,dict(start=END,entry=100.,qty=10.,side=1))
            self.assertEqual(events[0]['action'],'entry')
            self.assertTrue(events[0]['provisional'])
            self.assertEqual(old,state)
            bars[-1][2:5]=[130.,70.,75.]
            self.assertEqual(algo(state,bars,rates)[0],p)

    def test_fixed_exit(self):
        for engine in (short,long):
            state,bars,rates=setup(engine)
            state.update(position=dict(at=END-state['minutes']*MIN,entry=100.,qty=10.,
                                       funding=0.,entry_fee=.7),cash=999.3,mark=100.,equity=998.6)
            _,events=algo(state,bars,rates)
            self.assertEqual([x['action'] for x in events],['exit','entry'])

    def test_no_repair(self):
        state,bars,rates=setup(short)
        with self.assertRaises(ValueError):
            algo(state,bars,rates[:-1])
        bars[-2][2]+=1
        with self.assertRaises(ValueError):
            algo(state,bars,rates)

    def test_bars(self):
        raw=[[END,1,1,1,1,1,1,0,'0'],[END-BAR,1,1,1,1,1,1,0,'1']]
        self.assertTrue(candles(raw,'ALGO',END)[0][-1])
        for bad in [raw[::-1],raw[1:],raw+raw]:
            with self.assertRaises(ValueError):
                candles(bad,'ALGO',END)

    def test_separate_wld_inputs(self):
        self.assertTrue(set(ARMS).isdisjoint(ROUTES))
        s=seed()
        s['last_close']=100.
        s['accounts']['baseline'].update(ledger=[],net=0.,trades=0)
        data=[[T-i*30*MIN,100,101,99,100,1,2,0,'1' if i else '0'] for i in range(49)]
        inputs={k:dict(request=T+2,received=T+5,data=d) for k,d in [('WLD',s),('WLD:bars',data)]}
        inputs['WLD:mark']=dict(request=T+1,received=T+3,mark=101.,asof=T+2)
        self.assertIsNone(build('WLD',T,inputs)['position'])
        inputs['WLD:mark']['asof']=T-1
        with self.assertRaises(ValueError):
            build('WLD',T,inputs)

    def test_compare_after_publication(self):
        before,after=row(END-MIN),row(END)
        after['arms']['WLD']['paper']['closed']+=1
        r=summarize([after,before],END-MIN,END+MIN)
        self.assertEqual([x['match'] for x in r['checks']],[True,True,False])
        self.assertEqual(r['qf71_admitted'],0)
        self.assertIsNone(r['weekly_return'])

    def test_duplicate_and_missing(self):
        first,second=row(END),row(END)
        first['arms']['ALGO-120']=dict(gap='time')
        second['start']+=1
        r=summarize([second,first],END,END+2*MIN)
        self.assertEqual((r['duplicates'],r['model_minutes'],r['missing']),(1,0,[END+MIN]))

    def test_no_eligibility(self):
        r=row(END)
        r['eligible_for_qf71']=True
        with self.assertRaises(ValueError):
            summarize([r],END,END+MIN)

    def test_daily_ingest(self):
        stream=io.BytesIO()
        with zipfile.ZipFile(stream,'w') as z:
            z.writestr('shadow.jsonl',json.dumps(row(END)))
        run=dict(id=1,created_at='2027-01-15T00:00:00Z',head_branch='main',event='schedule',
                 head_repository=dict(full_name=daily.REPO),run_attempt=1,status='completed')
        from datetime import datetime,timezone
        run['created_at']=datetime.fromtimestamp(END/1000,timezone.utc).isoformat()
        with patch.object(daily,'api',side_effect=[
                json.dumps(dict(workflow_runs=[dict(run,event='pull_request'),run])),
                json.dumps(dict(artifacts=[dict(id=2,name='qf81-1-1',expired=False)])),stream.getvalue()]):
            self.assertEqual(list(daily.collect(END,END+MIN)),[row(END)])
