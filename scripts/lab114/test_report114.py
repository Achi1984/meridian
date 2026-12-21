from unittest import TestCase
from report114 import groups, panels, ROOT, summary
from tempfile import TemporaryDirectory
from pathlib import Path
import json

class TestRanks(TestCase):
    def test_age(self):
        members={'OLD':[2,'old','2023-12-02',5], 'YOUNG':[4,'young','2023-12-03',3]}
        g=groups(members,['YOUNG','OLD'],1733011200000)
        self.assertEqual(g['old'],{'OLD'})
        self.assertEqual(g['young'],{'YOUNG'})
        self.assertEqual(g['established'],{'OLD'})
        members['OLD'][2]='2024-12-02'
        self.assertRaises(ValueError,groups,members,[],1733011200000)

    def test_snapshots(self):
        vol=json.loads((ROOT.parent/'lab108/ranks.json').read_text())
        p,c=panels({},dict(rankings=vol))
        self.assertEqual(len(p['cap50']),24)
        self.assertEqual(len(c),144)
        for i in range(24):
            self.assertEqual(sum(r['ranked'] for r in c[i*6:i*6+6] if r['group'] in ('old','young')),50)

    def test_summary(self):
        with TemporaryDirectory() as d:
            rows=[dict(group='volume100',side='long',method='maker',risk='fixed',fills=2,
                  net=1,stress=0,dd=2,gross=2,cost=1,funding=0,halted=0,window=w)
                  for w in ('24m','first','last')]
            from report114 import GROUPS
            summary(rows,[dict(group=k,available=1) for k in GROUPS],Path(d))
            self.assertIn('maker',(Path(d)/'RESULTS.md').read_text())
