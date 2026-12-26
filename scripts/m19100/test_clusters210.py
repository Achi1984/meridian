import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
import shutil
import clusters210 as c
from history import LOCK

M=1704067200000
W=604800000


class Clusters(unittest.TestCase):
    def test_net_positive_count_and_tie(self):
        panel={'A':[(M,M+1,20),(M+2,M+3,-21),(M+W,M+W+1,10)],
               'B':[(M,M+1,11)]}
        self.assertEqual(c.shared(panel,0),[((2024,1),2,1),((2024,2),1,1)])

    def test_distinct_individual_and_shared(self):
        rows=[(M+i*W,M+i*W+1,i) for i in range(6)]
        panel={'A':rows,'B':[(M,M+1,50)]}
        d=c.metrics(rows,[c.shared(panel,i) for i in (0,1)])
        self.assertEqual((d['ex1_trade'],d['ex5_trades'],d['ex5_entry']),(10,0,0))
        self.assertEqual((d['ex5_shared_entry'],d['overlap_entry']),(1,4))

    def test_real_ledgers(self):
        with TemporaryDirectory() as tmp:
            for name in ['spot205.csv']+['trades_'+s+'205.csv' for s in c.SYMBOLS]:
                shutil.copy(Path(__file__).with_name(name),tmp)
            data=c.run(tmp)
            self.assertEqual(len(data),28)
            for d in data:
                if d['symbol']=='equal6':
                    self.assertAlmostEqual(d['ex5_shared_entry'],d['ex5_entry'])
                    self.assertAlmostEqual(d['ex5_shared_exit'],d['ex5_exit'])
            p=Path(tmp)/'trades_BTC205.csv'
            p.write_text(p.read_text().replace('30.340619','40.340619',1))
            with self.assertRaises(ValueError):
                c.read(Path(tmp))

    def test_lock(self):
        with self.assertRaises(ValueError):
            c.shared({'a':[(LOCK,LOCK+1,2)]},0)
