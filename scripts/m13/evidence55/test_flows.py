import io, math, unittest, zipfile
from archive import parse
from flows import flows
from reconcile import participation


def tape(text):
    data=io.BytesIO()
    with zipfile.ZipFile(data,'w') as z:
        z.writestr('abc.csv',text)
    return data.getvalue()


class Checks(unittest.TestCase):
    def test_strictly_prior(self):
        raw=tape('instrument_name,price,size,created_time\nA,2,3,399999\nA,3,2,400000\nA,1,1,3999999\nA,4,3,4000000\n')
        self.assertEqual(parse(raw,'A',4000000),('observed',2,2,3,7))
        with self.assertRaises(ValueError):
            parse(raw,'B',4000000)

    def test_legacy_header(self):
        raw=tape('size/数量,price/价格,created_time/时间\n2,1,400000\n')
        self.assertEqual(parse(raw,'A',4000000)[-1],2)

    def test_unknown(self):
        self.assertTrue(math.isnan(participation(1,1,float('nan'))))
        self.assertTrue(math.isnan(participation(1,0,1)))
        self.assertAlmostEqual(participation(5,500,10),.1)

    def test_end_payment(self):
        path=([100,90,80],None,{1:-1.,2:-2.},None,None)
        r=dict(amount='100',minutes='2',partial='1',bp='10',fees='.185',funding='-2',net='12.815')
        values,_=flows(path,r)
        self.assertAlmostEqual(values['gross'],15)
        self.assertAlmostEqual(values['funding'],-2)

    def test_reject_inconsistent(self):
        with self.assertRaises(AssertionError):
            flows(([100,90],None,{},None,None),
                dict(amount='100',minutes='1',partial='',bp='10',fees='.19',funding='0',net='10'))
