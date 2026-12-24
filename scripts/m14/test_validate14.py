import unittest
from validate14 import MODEL, verify

class OfflineValidation(unittest.TestCase):
    def setUp(self):
        k=MODEL+'/OKX/TESTUSDT/2026-12-26'
        t='2026-12-26T00:00:00Z'
        self.s=[dict(id=k,venue='OKX',coin='TESTUSDT',entry=t,qty='2')]
        self.f=[dict(id=k,event='s',time=t,side='sell',qty='2',price='10',fee='.02',
                 quote='2026-12-25T23:59:59.500Z',bid='10',ask='10.1',bid_qty='2'),
                dict(id=k,event='b1',time='2026-12-26T08:00:00Z',side='buy',qty='1',price='9',fee='.009'),
                dict(id=k,event='b2',time='2026-12-26T16:00:00Z',side='buy',qty='1',price='8',fee='.008')]
        self.p=[dict(id=k,event='p',time=self.f[1]['time'],mark='9',rate='-.001',cash='-.018')]
        self.a=[dict(id=k,count=1,fees='.037',funding='-.018',net='2.945')]

    def check(self):
        return verify(self.s,self.f,self.p,self.a)

    def test_quality_only(self):
        self.assertEqual(self.check(),dict(reconciled=1,approved=False,status='quality_only'))

    def test_bounds_and_binding(self):
        for row,field,new in [(self.s[0],'entry','2026-12-24T00:00:00Z'),
             (self.s[0],'entry','2026-12-27T00:00:00Z'),(self.s[0],'id','unregistered'),
             (self.f[0],'quote',self.f[0]['time']),(self.f[0],'quote','2026-12-25T23:59:58Z'),
             (self.f[0],'bid_qty','1'),(self.f[0],'price','9'),(self.f[1],'event','s'),
             (self.f[1],'qty','.9'),(self.f[1],'side','sell'),(self.p[0],'cash','.018'),
             (self.a[0],'net','NaN'),(self.a[0],'fees','0'),(self.a[0],'funding','0')]:
            with self.subTest(field=field,new=new):
                previous=row[field]
                row[field]=new
                with self.assertRaises(ValueError): self.check()
                row[field]=previous

    def test_incomplete(self):
        for seq in [self.s,self.f,self.p,self.a]:
            r=seq.pop()
            with self.assertRaises(ValueError): self.check()
            seq.append(r)
