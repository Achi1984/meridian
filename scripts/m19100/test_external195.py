import unittest
from external195 import stamp,learn,stats,money,parse,SOURCES,modal


class Journal(unittest.TestCase):
    def test_digest(self):
        with self.assertRaises(ValueError):
            parse(next(iter(SOURCES)),b'altered')

    def test_vienna_cutoff(self):
        stamp('31/12/2026 17:59:59')
        with self.assertRaises(ValueError):
            stamp('31/12/2026 18:00:00')

    def test_tied_modes(self):
        self.assertEqual(modal([-3,-2,-2,-3,-5]),(-3,2,(-3,-2)))

    def test_no_later_observations(self):
        t=stamp('01/05/2026 11:00:00')
        s=stamp('01/08/2026 11:00:00')
        rows=[(t,t,1,money('$100.00'),'Long'),(t,t,1,money('-$80.00'),'Long')]
        later=[(s,s,1,money('$50.00'),'Short')]*4
        model=learn(rows+later)
        self.assertEqual(model,learn(rows))
        summary=stats('demo','later',later,model)
        self.assertEqual(summary['hits'],0)
        self.assertEqual(summary['usd_20'],120)
        self.assertIsNone(summary['ex5_0'])

    def test_week_removal(self):
        rows=[]
        for day in ['01/05','08/05','15/05','22/05','29/05','05/06']:
            t=stamp(day+'/2026 11:00:00')
            rows.append((t,t,1,100 if rows else -50,'Long'))
        r=stats('demo','early',rows,learn(rows))
        self.assertEqual((r['ex5_0'],r['ex5_10'],r['ex5_20']),(-50,-60,-70))
