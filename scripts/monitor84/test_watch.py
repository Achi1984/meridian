import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from watch import ACCOUNTS,FORWARD,collect,fetch,render,verdict

NOW=1797857100000


def fake(endpoint):
    if endpoint.startswith('actions/'):
        return {'workflow_runs':[dict(conclusion='success')]}
    name = endpoint.split('ref=v12-')[1]
    version,minutes,start = ACCOUNTS[name]
    state=dict(version=version,minutes=minutes,start=start,live=False,mode='paper',
               market=name.split('-')[0].upper()+'-USDT-SWAP',initial=1000,closed=0,
               net=0,equity=1000,position=None,observed_until=NOW,next=NOW,
               role='forward' if name in FORWARD else 'paper')
    return state


class Watch(unittest.TestCase):
    def test_recovery(self):
        self.assertTrue(verdict(['failure','failure'])[1])
        self.assertFalse(verdict(['failure','success'])[1])
        self.assertEqual(verdict(['success','failure']),('Wieder aktiv',False))
        self.assertTrue(verdict(None)[1])

    @patch('watch.time.sleep')
    @patch.dict('os.environ',{'GITHUB_REPOSITORY':'unit/test'})
    @patch('watch.subprocess.check_output',side_effect=[b'bad',b'bad',b'{}'])
    def test_retry(self,call,sleep):
        self.assertEqual(fetch('path'),{})
        self.assertEqual(call.call_count,3)

    @patch.dict('os.environ',{'GITHUB_REPOSITORY':'unit/test'})
    @patch('watch.subprocess.check_output')
    def test_deadline(self,call):
        with patch('watch.time.monotonic',side_effect=[0]+[241]*(2*len(ACCOUNTS))):
            with tempfile.TemporaryDirectory() as d:
                root=Path(d)
                checks=collect(root)
                self.assertEqual(len(render(root,NOW,checks)[1]),13)
                call.assert_not_called()

    @patch.dict('os.environ',{'GITHUB_REPOSITORY':'unit/test'})
    @patch('watch.subprocess.check_output')
    def test_large_raw(self,call):
        call.return_value=json.dumps({'data':'x'*1100000}).encode()
        self.assertEqual(len(fetch('contents/state.json')['data']),1100000)
        self.assertIn('Accept: application/vnd.github.raw+json',call.call_args.args[0])

    def test_expand_preserves_nine_histories(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            checks=collect(root,fake)
            past={k:dict(first=NOW-1800000,last=NOW-900000,net=0,equity=1000,
                         closed=0,peak=1100,worst=12)
                  for k in ACCOUNTS if not k.endswith('-480')}
            self.assertEqual(len(past),9)
            hist=root/'board/history.json'
            hist.parent.mkdir()
            hist.write_text(json.dumps(past))
            page,alerts=render(root,NOW,checks)
            self.assertFalse(alerts)
            self.assertIn('9 Paperbots und 4 Vorwärtstests',page)
            data=json.loads(hist.read_text())
            for key in past:
                self.assertEqual(data[key],dict(past[key],last=NOW))
            for coin,version,role in [('ena','V12.85','paper'),('ltc','V12.86','paper'),
                                      ('icp','V12.87','forward'),('etc','V12.87','forward')]:
                key=coin+'-480'
                self.assertEqual(ACCOUNTS[key],(version,480,1797856200000))
                self.assertEqual(data[key]['first'],NOW)
                self.assertEqual(key in FORWARD,role=='forward')
                self.assertIn('workflows/'+key+'.yml',page)
                path=root/'ledgers'/key/'state.json'
                s=json.loads(path.read_text())
                s['role']='forward' if role=='paper' else 'paper'
                path.write_text(json.dumps(s))
            self.assertEqual(len(render(root,NOW,checks)[1]),4)

    def test_history(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            checks=collect(root,fake)
            page,alerts=render(root,NOW,checks)
            self.assertFalse(alerts)
            self.assertEqual(page.count('| aktuell |'),13)
            self.assertEqual(page.count('| Vorwärtstest |'),4)
            hist=root/'board/history.json'
            old=hist.read_bytes()
            p=root/'ledgers/ltc-240/state.json'
            p.write_text(p.read_text().replace('forward','paper'))
            (root/'ledgers/ena-240/state.json').unlink()
            checks['algo-paper']=['failure','failure']
            self.assertEqual(len(render(root,NOW,checks)[1]),3)
            self.assertEqual(hist.read_bytes(),old)
            checks=collect(root,fake)
            self.assertEqual(len(render(root,NOW+3600001,checks)[1]),13)
            self.assertFalse(render(root,NOW,checks)[1])
