import unittest
from cash import MIN, postings


class PostingTest(unittest.TestCase):
    def setUp(self):
        self.r=dict(inst='X', bars={str(i):[2,3,2,1] for i in range(5)},
                    rates={'0':-.01,'1':.01,'2':-.01,'3':.01,'4':.01},
                    offset=dict.fromkeys(map(str,range(5)),0))

    def test_partial_and_exit(self):
        p=list(postings(self.r,{},100,3*MIN,MIN))
        self.assertEqual([x['cash'] for x in p],[1,-.5,.5])
        self.r['offset']['3']=1
        self.r['offset']['1']=1
        p=list(postings(self.r,{},100,3*MIN,MIN))
        self.assertEqual([x['cash'] for x in p],[.5,-.5])

    def test_delayed_first_payment(self):
        self.r['offset']['0']=9000
        self.r['bars']['7200']=[999]*4
        with self.assertRaises(KeyError):
            list(postings(self.r,{},100,3*MIN,MIN))
        p=list(postings(self.r,{'X':4},100,3*MIN,MIN))
        self.assertEqual(p[0]['cash'],-2)
        self.assertEqual(p[0]['ms'],9000)

    def test_corrupt_payment(self):
        self.r['rates']['2']=float('nan')
        with self.assertRaises(ValueError):
            list(postings(self.r,{},100,4*MIN,None))
