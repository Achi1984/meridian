import io
import json
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import exits
import capture
from test_quotes import raw

M=60000
T=1800000000000
A='WLD'


def trade():
    return dict(arm=A,start=T-30*M,end=T+30*M,exit_bar_ms=T,side=1,entry=50.,qty=2.,
                exit=49.,entry_known=T+2,known=T+31*M,exit_known=T+31*M,
                fees=.08,slippage=.02,funding=0.,net=-2.1,reason='stop',clock='paper_receipt')


def row(i):
    t=T+i*M
    arms={a:dict(received=t+5,mark_ms=t+1,boundary=T-30*M,events=[],position=None)
          for a in ('ALGO-120','ALGO-240',A)}
    if i<1:
        arms[A]['position']=dict(side=1,start=T-30*M,qty=2.,entry=50.)
    else:
        arms[A]['events']=[dict(at=T,action='exit',reason='stop',provisional=i<30,side=1)]
    return dict(kind='provisional_model',eligible_for_qf71=False,ms=t,source='1-1',start=t,arms=arms)


def run(rows,books=None):
    if books is None:
        books=[raw(T+M+10,50),raw(T+31*M+10,49)]
    return exits.compare([trade()],{},{},rows,books,T,T+32*M)['exits'][0]


class TestExits(unittest.TestCase):
    def test_receipt_pair(self):
        e=run([row(0),row(1),row(2),row(1)])
        self.assertEqual(e['status'],'early')
        self.assertEqual(e['lead_ms'],30*M-5)
        self.assertEqual(e['contracts'],2)
        self.assertAlmostEqual(e['quotes']['strict']['net_delta'],2*(1-.0008))

    def test_first_signal_only(self):
        e=run([row(0),row(1),row(2)],[raw(T+2*M+6,53),raw(T+31*M+10,49)])
        self.assertEqual(e['quotes']['strict']['status'],'unavailable')

    def test_missing_and_catchup(self):
        self.assertEqual(run([row(1)])['status'],'gap_before_detection')
        self.assertEqual(run([row(0)])['status'],'journal_only')
        self.assertEqual(run([row(30)])['status'],'catchup')
        self.assertEqual(run([row(32-1)])['status'],'late_or_equal')

    def test_wrong_position_or_reason(self):
        r=row(0)
        r['arms'][A]['position']['start']-=M
        self.assertEqual(run([r,row(1)])['status'],'unverified_prior_position')
        r=row(1)
        r['arms'][A]['events'][0]['reason']='target'
        self.assertEqual(run([row(0),r])['status'],'reason_changed')

    def test_isolated_archive(self):
        stream=io.BytesIO()
        with zipfile.ZipFile(stream,'w') as z:
            z.writestr('shadow.jsonl',json.dumps(row(0)))
            z.writestr('exit-books.jsonl',json.dumps(dict(raw(T+5,50),source='1-1')))
        ts=exits.dt.datetime.fromtimestamp(T/1000,exits.dt.timezone.utc).isoformat()
        r=dict(id=1,created_at=ts,run_attempt=1,event='schedule',head_branch='main',
               head_repository=dict(full_name=exits.REPO),status='completed')
        with patch.object(exits,'api',side_effect=[
                json.dumps(dict(workflow_runs=[dict(r,event='pull_request'),r])),
                json.dumps(dict(artifacts=[dict(name='qf81-1-1',id=2,expired=False)])),
                stream.getvalue(),json.dumps(dict(workflow_runs=[]))]):
            rows,books=exits.inputs(T,T+M)
        self.assertEqual((len(rows),len(books)),(1,1))

    def test_capture_reader(self):
        with tempfile.NamedTemporaryFile() as f, patch.object(capture.os,'kill',side_effect=ProcessLookupError):
            f.write((json.dumps(row(0))+'\n').encode())
            f.flush()
            self.assertEqual(list(capture.follow(f.name,1,'1-1')),[row(0)])
            with self.assertRaises(ValueError):
                list(capture.follow(f.name,1,'2-1'))
