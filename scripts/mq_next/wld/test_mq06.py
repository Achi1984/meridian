import unittest
from unittest.mock import patch
from datetime import datetime
import json

if __package__:
    from . import mq06 as m
else:
    import mq06 as m


class WLD(unittest.TestCase):
    def test_lock(self):
        m.gate(m.LIMIT - 1)
        with self.assertRaises(ValueError):
            m.gate(m.LIMIT)
        with patch.object(m,'datetime') as clock:
            clock.now.return_value = datetime(2027,1,1,tzinfo=m.TZ)
            with self.assertRaises(ValueError):
                m.load('source.json')

    def test_book(self):
        q = [(100,1,2,9,9),(101,3,4,4,5)]
        self.assertEqual(m.quote_price(100,1,q,102,5),(101,4))
        self.assertEqual(m.quote_price(100,-1,q,102,4),(101,3))
        self.assertIsNone(m.quote_price(100,-1,q,102,5))
        self.assertIsNone(m.quote_price(100,-1,q,101,2))
        self.assertIsNone(m.quote_price(100,-1,[],101,2))
        with self.assertRaises(ValueError):
            m.quote_price(100,1,[(101,10,9,5,5)],102,4)

    def test_no_future_channel(self):
        x=[[i*m.STEP,2,3,1,2] for i in range(48)]
        x.append([48*m.STEP,3,5,2,4])
        self.assertEqual(m.schedule(x,1),{50*m.STEP:1})

    def test_stop_first(self):
        tape,pos=m.replay([[m.STEP,100,115,90,100]],{}, {m.STEP:1})
        self.assertIsNone(pos)
        self.assertEqual(tape[0]['reason'],'stop')

    def test_position_carry(self):
        tape,pos=m.replay([[m.STEP,100,100,100,100],[2*m.STEP,100,100,90,97]],
                          {m.STEP:0.03,2*m.STEP:0.01},{m.STEP:1})
        self.assertAlmostEqual(tape[0]['funding_paid'],.01/1.0005)
        self.assertIsNone(pos)

    def test_snapshot(self):
        result=m.run()
        self.assertEqual(result,json.loads((m.HERE/'results.json').read_text()))
        self.assertIsNone(result['executable_net'])
        self.assertEqual(result['late'],18)
        self.assertTrue(all(x['without_top3']<0 for x in result['scenarios'].values()))
