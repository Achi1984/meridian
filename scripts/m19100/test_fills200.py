from datetime import datetime,timezone
import unittest
from fills200 import replay,STEP

class TestReplay(unittest.TestCase):
    def test_strict_breakout_then_channel(self):
        start=datetime(2020,1,1,tzinfo=timezone.utc)
        data={start-i*STEP:(100,101,99,100) for i in range(25)}
        self.assertEqual(replay(data),[])
        data[start+STEP]=(101,103,101,102)
        data[start+2*STEP]=(102,102,100,100)
        event,=replay(data)
        self.assertEqual(event[:3],(start+2*STEP,start+3*STEP,'channel'))
        self.assertLessEqual(event[3]*102*1.001,10000.00000001)
