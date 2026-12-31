import unittest,json
from observe import SLOT,coverage,MARKETS
from depth import walk
from pathlib import Path
class Tests(unittest.TestCase):
    def test_grid(self):
        def row(t,source='schedule'):
            return dict(start=t,source=source,observations={k:dict(usable=True,raw=dict(received=t+1000)) for k in MARKETS})
        a=row(1000)
        a['observations']['WLD-USDT-SWAP']={'gap':'error'}
        r=coverage([row(2000),a,row(SLOT+300001),row(2*SLOT,'push')],0,3*SLOT)
        self.assertEqual((r['expected'],r['duplicates'],r['late'],r['missing']),(3,1,1,1))
        self.assertEqual(list(r['usable'].values()),[1,0])
        self.assertIsNone(r['verified_fills'])
    def test_raw(self):
        data=json.loads(Path(__file__).with_name('initial.json').read_text())
        for inst,stake in MARKETS.items():
            item=data['observations'][inst]
            for a in item['sides']:
                self.assertEqual(a,walk(item['raw'],a['side'],stake))
                self.assertIsNone(a['fill'])
