import csv
from pathlib import Path
import unittest


class Annual(unittest.TestCase):
    def test_baseline_and_pairs(self):
        path=Path(__file__).with_name('results.csv')
        with path.open() as f:
            rows=list(csv.DictReader(f))
        book={(r['group'],r['period'],r['rule']):r for r in rows}
        self.assertEqual(len(book),132)
        self.assertEqual(len(rows),len(book))
        base=book['core','year','base_plain']
        self.assertEqual((base['trades'],base['wins']),('785','296'))
        self.assertAlmostEqual(float(base['end']),69.379033,places=4)
        for (group,period,key),row in book.items():
            self.assertLessEqual(int(row['trades'])+int(row['missing']),int(row['signals']))
            self.assertLessEqual(int(row['wins']),int(row['trades']))
            if '_pair_' in key and key.endswith('_plain'):
                prefix=key.rsplit('_',1)[0]
                other=book[group,period,prefix+'_'+prefix.split('_')[-1]]
                for k in ['signals','trades','missing']:
                    self.assertEqual(row[k],other[k])

    def test_report(self):
        with Path(__file__).with_name('results.csv').open() as f:
            rows=list(csv.DictReader(f))
        def positive(r):
            return all(float(r[k])>150 for k in ('end','stress','minus3'))
        winners={(r['group'],r['rule']) for r in rows if r['period']=='year' and positive(r)}
        self.assertEqual(winners,{('ALGO','regime_plain'),('SOL','burst_follow')})
        self.assertEqual(sum(int(r['missing']) for r in rows),1)
