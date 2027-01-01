"""Offline checks for continuous path measurement."""
from unittest import TestCase
from loss270 import BAR, DAY, fixture, measure

class Loss270(TestCase):
    def row(self,d=1,t=0,last=0,model='sl'):
        return dict(t=t,exit=last,d=d,p=100.,model=model)

    def test_fixture(self):
        rows=list(fixture())
        self.assertEqual(len(rows),11)
        self.assertEqual(sum(r['model']=='sl' for r in rows),9)
        self.assertTrue(all(x['exit']<y['t'] for x,y in zip(rows,rows[1:])))

    def test_stop_first_no_lookahead(self):
        it=iter([(0,100),(2,99),(3,102),(4,98.5),(4,110)])
        x=measure(self.row(),it)
        self.assertEqual(x['prices'],[102,98.5])
        self.assertEqual((x['before_mfe'],x['before_mae']),(.02,.01))
        self.assertEqual((x['mfe'],x['mae']),(.02,.015))
        self.assertEqual(x['first_positive_ms'],3)
        self.assertEqual(next(it),(4,110))
        self.assertTrue(x['match'])

    def test_cross_midnight_short(self):
        x=measure(self.row(-1,DAY-BAR,DAY,'tp'),
                  [(DAY-BAR,100),(DAY-1,101),(DAY,97.5)])
        self.assertTrue(x['match'])
        self.assertEqual((x['mfe'],x['mae']),(.025,.01))

    def test_no_favorable_and_overshoot(self):
        x=measure(self.row(-1),[(0,100),(4,102.)])
        self.assertEqual(x['mae'],.02)
        self.assertIsNone(x['first_positive_ms'])
        self.assertFalse(measure(self.row(),[(0,100),(4,102.5)])['match'])

    def test_invalid_path(self):
        for tape in ([(0,101)],[(0,100)],[(0,100),(BAR,98)]):
            self.assertRaises(ValueError,measure,self.row(),tape)
        self.assertRaises(ValueError,measure,self.row(last=2*BAR),[(0,100),(2*BAR,98)])
