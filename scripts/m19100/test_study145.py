import unittest
from study145 import eligible, account, qualifies, decompose, DAY


class Study(unittest.TestCase):
    def test_phase_at_entry(self):
        c={(DAY-1,'protect',7):(DAY+1,.05),(DAY,'half',7):(DAY+3,.03)}
        phase={0:'bear',DAY:'bull'}
        self.assertEqual(list(eligible(c,phase,'bear')),[(DAY-1,'protect',7)])
        with self.assertRaises(ValueError):
            eligible(c,phase,'unknown')

    def test_two_sleeves(self):
        rows=[(10,30,.1,.1,1,False)]
        short=[(10,40,-.05,-.05)]
        _,a=account(rows,short,{},14,'equal','base')
        _,b=account(rows,short,{},14,'equal_recovery','base')
        self.assertEqual(len(a),2)
        self.assertEqual(list(b),[('short',10)])
        self.assertLessEqual(sum(parts[0][1] for parts in a.values())*1.0014,1000)

    def test_separate_components(self):
        a={1:[(30,40,5)],2:[(40,40,9)]}
        b={1:[(20,40,8)],3:[(45,40,6)]}
        r=decompose([dict(delta=2,price=2,fees=0,funding=0)],a,b)
        self.assertEqual((r['difference'],r['sizing'],r['promoted'],r['displaced']),(0,1,6,-9))

    def test_gate(self):
        b=dict(own=1,total=100,dd_pct=4,common=1)
        s=dict(b,own=2,total=90)
        self.assertTrue(qualifies(s,b))
        for change in (dict(common=0),dict(own=None),dict(total=89),dict(dd_pct=4.01)):
            self.assertFalse(qualifies(dict(s,**change),b))
