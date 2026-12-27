from unittest import TestCase
from receive52 import ms,verify,STEP

class TestReceipt(TestCase):
    def test_floor(self):
        self.assertEqual(ms('2000-01-01T00:00:00.1239999Z text'),946684800123)
    def test_position(self):
        with self.assertRaises(ValueError):verify({'position':{},'next':0},{},{})
    def test_changed_hash(self):
        state=dict(position=None,next=97*STEP,cash=1,observed_until=97*STEP,
                   live=False,mode='paper',market='ALGO-USDT-SWAP',tail='broken')
        times=range(0,97*STEP,STEP)
        with self.assertRaises(ValueError):verify(state,{t:dict(time=t) for t in times},{t:0 for t in times})
