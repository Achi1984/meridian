import hashlib
import json
import unittest
from trio import evaluate,render,HOUR,SPAN,COINS,short

END=20808*24*HOUR
FIRST=END-SPAN-120*HOUR


def fixture(end,change=None):
    bars=[dict(time=t,open=100,high=101,low=99,close=100) for t in range(FIRST,end,short.BAR)]
    panel={c:dict(coin=c,step=8,end=end,bars=bars,rates=dict.fromkeys(range(FIRST,end,8*HOUR),0)) for c in COINS}
    if change:
        change(panel)
    raw=json.dumps(panel).encode()
    return dict(version='V12.150',end=end,observed=end,gaps={},archive_sha256=hashlib.sha256(raw).hexdigest()),raw


class TrioTest(unittest.TestCase):
    def test_isolated_wait_and_forward(self):
        p=evaluate(*fixture(END),None,END+100)
        self.assertIsNone(p['forward'])
        self.assertEqual(p['launch'],END+HOUR)
        r=evaluate(*fixture(END+2*HOUR),p,END+2*HOUR)
        self.assertEqual(r['history'],p['history'])
        self.assertEqual(r['forward']['start'],END+HOUR)
        self.assertEqual(r['forward']['totals']['compound']['equity'],1000)
        self.assertIn('Vorwärtslauf',render(r))

    def test_revision_and_tampering(self):
        p=evaluate(*fixture(END),None,END)
        self.assertRaises(ValueError,evaluate,*fixture(END),dict(p,launch=END),END)
        self.assertRaises(ValueError,evaluate,*fixture(END,lambda a:a['BTC']['bars'][-1].update(close=99)),p,END)
        report,raw=fixture(END)
        self.assertRaises(ValueError,evaluate,report,raw+b' ',None,END)

    def test_coverage(self):
        for change in (lambda a:a['ICP']['rates'].pop(FIRST),lambda a:a['ETC']['bars'].pop()):
            self.assertRaises(ValueError,evaluate,*fixture(END,change),None,END)
        self.assertRaises(ValueError,evaluate,*fixture(END),None,END-1)
        self.assertRaises(ValueError,evaluate,*fixture(END),None,END+4*HOUR)
