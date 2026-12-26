import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
import shutil
import csv
import leaders200 as l


class Leaders(unittest.TestCase):
    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        for name in ('early185.csv','scores190.csv','scores195.csv'):
            shutil.copy(Path(__file__).with_name(name),self.root)
        with (self.root/'scores195.csv').open() as f:
            sample=[r for r in csv.DictReader(f) if r['mode']=='193']
        self.rows=[dict(r,mode=m) for m in l.MODES[10:] for r in sample]

    def test_matrix(self):
        l.write(self.root/'scores200.csv',self.rows)
        result=l.run(self.root)
        self.assertEqual(len(result),196)
        self.assertEqual([r['mode'] for r in result[::14]],list(l.MODES))
        self.assertEqual(result[0]['pass_183'],'False')
        self.assertIsNone(result[14]['pass_183'])
        self.assertEqual(sum(r['ex5']=='' for r in result if r['mode']=='181'),4)

    def test_invalid(self):
        for rows in (self.rows[1:],self.rows+self.rows[:1],self.rows+[dict(self.rows[0],mode='algo')]):
            l.write(self.root/'scores200.csv',rows)
            with self.assertRaises(ValueError):
                l.matrix(self.root)
