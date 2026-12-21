from base64 import b64encode
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from watch import ACCOUNTS,FORWARD,collect,fetch,render,verdict

NOW=1797853500000


def fake(endpoint):
    if endpoint.startswith('actions/'):
        return {'workflow_runs':[dict(conclusion='success')]}
    name = endpoint.split('ref=v12-')[1]
    version,minutes,start = ACCOUNTS[name]
    state=dict(version=version,minutes=minutes,start=start,live=False,mode='paper',
               market=name.split('-')[0].upper()+'-USDT-SWAP',initial=1000,closed=0,
               net=0,equity=1000,position=None,observed_until=NOW,next=NOW,
               role='forward' if name in FORWARD else 'paper')
    return {'content':b64encode(json.dumps(state).encode()).decode()}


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

    def test_history(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            checks=collect(root,fake)
            page,alerts=render(root,NOW,checks)
            self.assertFalse(alerts)
            self.assertEqual(page.count('| aktuell |'),9)
            self.assertEqual(page.count('| Vorwärtstest |'),2)
            hist=root/'board/history.json'
            old=hist.read_bytes()
            p=root/'ledgers/ltc-240/state.json'
            p.write_text(p.read_text().replace('forward','paper'))
            (root/'ledgers/ena-240/state.json').unlink()
            checks['algo-paper']=['failure','failure']
            self.assertEqual(len(render(root,NOW,checks)[1]),3)
            self.assertEqual(hist.read_bytes(),old)
            checks=collect(root,fake)
            self.assertEqual(len(render(root,NOW+3600001,checks)[1]),9)
            self.assertFalse(render(root,NOW,checks)[1])
