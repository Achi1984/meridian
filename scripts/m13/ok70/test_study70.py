import unittest
from datetime import date
import pandas as pd
from study70 import amount,Budget,HERE

class Study(unittest.TestCase):
    def test_exact_threshold(self):
        self.assertEqual(amount(50,[500]*60,0,'liquid'),5)
        self.assertEqual(amount(50,[499]*60,0,'liquid'),0)
        self.assertEqual(amount(50,[200]*30+[1000]*30,0,'liquid'),6)
        self.assertEqual(amount(50,[5000]*59+[800],1,'both'),8)

    def test_missing(self):
        for v in [[0]*60,[1000]*59,[None]*60,[float('nan')]*60]:
            self.assertEqual(amount(50,v,0,'both'),0)
            self.assertEqual(amount(50,v,1,'weekly'),25)

    def test_iso_week_only_fills(self):
        keys=[(c,date.fromisoformat(d)) for c,d in zip('ABCD',['2024-12-30','2024-12-30','2025-01-02','2025-01-06'])]
        v={k:[1e5]*60 for k in keys}
        v[keys[0]]=[]
        cap=Budget('both',v)
        self.assertEqual([cap(50,k) for k in keys],[0,50,25,50])
        with self.assertRaises(ValueError): cap.audit([])

    def test_audit(self):
        a=pd.read_csv(HERE/'results.csv')
        self.assertEqual(len(a),24)
        self.assertFalse(a.approved.any())
        self.assertEqual(len(pd.read_csv(HERE/'family.csv')),112)
        b=pd.read_csv(HERE/'stress.csv')
        rows=b[(b.leg=='entry') & b['mode'].isin(['liquid','both'])]
        self.assertEqual(len(rows),4)
        self.assertEqual(rows.over1.sum(),0)
        self.assertTrue((rows.n==rows.known).all())
