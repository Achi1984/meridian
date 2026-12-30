import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import lab
from alternate import trade_mark
from datetime import datetime,timezone


class ResearchTest(unittest.TestCase):
    def test_strict_grid(self):
        candles=[[str(i*lab.BAR),'1','2','1','2','3','0','0','1'] for i in range(32)]
        rate=[{'instId':lab.MARKET,'fundingTime':'0','realizedRate':'0.0001'}]
        with patch('lab.time.sleep'), patch('lab.get', side_effect=[candles,rate]):
            bars, charges=lab.history(0,lab.STEP)
            self.assertEqual((len(bars),charges),(32,{0:.0001}))
        with patch('lab.time.sleep'), patch('lab.get', side_effect=[candles[:-1],rate]):
            with self.assertRaises(ValueError):
                lab.history(0,lab.STEP)

    @patch('lab.utc_now', return_value=datetime(2027,1,2,tzinfo=timezone.utc))
    def test_journal(self, clock):
        bars=[dict(time=i*lab.BAR,open=100,close=100,low=99,high=101,volume=1) for i in range(960)]
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            (root/'operations.json').write_text('{"research_enabled":false}')
            with patch('lab.history',return_value=(bars,{})):
                lab.main(root/'empty',root,True)
            data=json.loads((root/'report.json').read_text())
            self.assertEqual(data['evidence'],'development_only')
            self.assertTrue(json.loads((root/'operations.json').read_text())['research_enabled'])
            self.assertEqual(data['trials'],26)
            self.assertEqual(len(data['research']['rows']),26)
            self.assertIsNone(data['research']['rows'][-1]['net'])
            self.assertEqual(data['research']['split'],7*lab.DAY)
            with patch('lab.history',side_effect=ValueError('bad')):
                lab.main(root/'empty',root,True)
            self.assertEqual(len((root/'trials.jsonl').read_text().splitlines()),27)
            self.assertFalse(json.loads((root/'report.json').read_text())['research']['rows'])
            (root/'STOP').touch()
            with patch('lab.history') as h:
                lab.main(root/'empty',root,True)
                h.assert_not_called()

    def test_alternate_trade(self):
        t=datetime.now(timezone.utc)
        addr='0x'+'1'*40
        events=[dict(attributes={'block_timestamp':t.isoformat(),'volume_in_usd':100,
                                 side+'_token_address':addr,'price_'+side+'_in_usd':10})
                for side in ['from','to']]
        def check():
            return trade_mark(dict(data=events),'ethereum',addr,'pool',10,t)
        self.assertEqual(check()['price'],10)
        events[1]['attributes']['price_to_in_usd']=15
        self.assertIsNone(check())
        events.pop()
        self.assertIsNone(check())

    def test_loss_free(self):
        value = lab.measure(dict(status='ok',variant='LS01',equity=1100,drawdown=0,open=0,
                                 trades=[dict(exit_time=i,net=1) for i in range(100)]),'holdout')
        self.assertTrue(value['no_losses'])
        self.assertIsNone(value['pf'])

    def test_votes_scope(self):
        bars=[dict(time=i*lab.BAR,open=100,close=100,low=99,high=101,volume=1) for i in range(960)]
        with patch('lab.votes_for',return_value={0:True,8*lab.DAY:False}), patch('lab.run',wraps=lab.run) as simulate:
            lab.experiment(bars,{},{},[])
        self.assertEqual(simulate.call_args_list[5].args[3],{0:True})
        self.assertEqual(simulate.call_args_list[11].args[3],{8*lab.DAY:False})

    def test_quality_evidence(self):
        partial = dict(ranked=999,missing_ranks=[501],status='Unvollständig, nur Beobachtung',
                       fresh=946,stale=53,complete=1,attempted=1,mapped=1,
                       results={'asset':dict(rank=502,bars5m=[0]*12)})
        self.assertTrue(lab.verified_sample(partial))
        for bad in (dict(status='complete'),dict(missing_ranks=[]),dict(stale=54),
                    dict(complete=0),dict(missing_ranks=[502]),dict(results={})):
            self.assertFalse(lab.verified_sample(dict(partial,**bad)))
