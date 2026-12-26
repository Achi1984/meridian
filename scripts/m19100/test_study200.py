import unittest
from study200 import decide,pair,future,DAY

class Study(unittest.TestCase):
    def test_exact(self):
        data={s:(1,1,v) for s,v in zip('ABCDE',(1.2,1.1,1.01,1,.9))}
        self.assertEqual(decide('bear','A',data),(False,True,True,'A','E'))
        self.assertFalse(decide('bull','C',data)[2])
        data['A']=(1,1.1,1.21)
        self.assertFalse(decide('sideways','A',data)[1])
        data['C']=(1,1,1)
        self.assertFalse(decide('bull','A',data)[2])

    def test_pair(self):
        returns={'H':(.1,.08,-.13,-.15),'L':(-.1,-.12,.07,.05)}
        out=pair((1,2),'H','L',returns)
        self.assertAlmostEqual(out[2],.085)
        self.assertAlmostEqual(out[3],.065)
        with self.assertRaises(ValueError):
            pair((1,2),'L','L',returns)

    def test_diagnostic(self):
        s={i*DAY:'sideways' for i in range(8)}
        s[7*DAY]='bear'
        self.assertIsNone(future(0,s,7*DAY))
        self.assertTrue(future(0,s,8*DAY))
