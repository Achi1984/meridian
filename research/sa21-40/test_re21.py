import unittest
from datetime import date, timedelta
from re21 import path, attribution, report


def leg(w,r,c=0):
    return w,r,c,1+w*r-c


class Attribution(unittest.TestCase):
    def test_symmetric(self):
        a={1:leg(.5,.2),2:leg(.7,.1,.001)}
        b={1:leg(.8,.3),2:leg(.3,-.05,.002)}
        ab=attribution(a,b,[1,2])
        ba=attribution(b,a,[1,2])
        for k in ['gap_usd','weight_usd','source_usd','overlay_usd']:
            self.assertAlmostEqual(ab[k],-ba[k])
        self.assertAlmostEqual(ab['gap_usd'],1000*(1.1*1.069-1.24*.983))

    def test_single_source(self):
        a={1:leg(.5,.20)}
        b={1:leg(.5,.15)}
        result=attribution(a,b,[1])
        self.assertAlmostEqual(result['source_usd'],25)
        self.assertEqual(result['weight_usd'],0)
        self.assertEqual(result['overlay_usd'],0)

    def test_next_close(self):
        ds=[str(date(2020,1,1)+timedelta(days=i)) for i in range(95)]
        prices=[1.]*95
        prices[91:]=[2.]*4
        p=path(ds,prices,0.)
        self.assertEqual(list(p)[0],'2020-04-01')
        self.assertEqual(list(p.values())[-1][4],1000.)
        self.assertEqual(list(p.values())[1][0],1.)

    def test_snapshot(self):
        cases,annual=report()
        self.assertEqual((len(cases),len(annual)),(8,48))
        for row in cases+annual:
            self.assertAlmostEqual(row['source_usd']+row['weight_usd']+row['overlay_usd'],row['gap_usd'])
        for row in cases:
            for model in ['81','134']:
                wealth=1000.
                for part in annual:
                    if all(row[k]==part[k] for k in ('era','cost','lag')) and part['year']!=row['omit']:
                        wealth*=part['end'+model]/1000
                self.assertAlmostEqual(wealth,row['rest'+model])
