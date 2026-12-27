import json
import unittest
from decimal import Decimal as D
from verify30 import DAY, verify


def frame(prev, seq, bids, asks, t=10, market='WLD-USDT-SWAP'):
    def rows(values):
        return [[str(p), str(n), '0', '1'] for p,n in values]
    event = dict(prevSeqId=prev, seqId=seq, ts=str(DAY+t), bids=rows(bids), asks=rows(asks))
    raw = json.dumps(dict(action='snapshot' if prev == -1 else 'update',
                          arg=dict(instId=market,channel='books'),data=[event]))
    return dict(instrument=market, received=DAY+t+1, raw=raw)


class RawAudit(unittest.TestCase):
    def setUp(self):
        self.opening = frame(-1, 2, [(2,'0.2'),(1,'0.1')], [(3,2),(4,5)])

    def test_exact_replacement_deletion_jump_and_heartbeat(self):
        seq = [self.opening, frame(2, 80, [(2,0),(1,8)], [(3,0)], 40),
               frame(80, 80, [], [], 55)]
        self.assertEqual(verify(seq), [(D(2),D(3),D('0.3'),D(7))]+[(1,4,8,5)]*2)

    def test_second_symbol(self):
        row = verify([frame(-1,0,[(1,5)],[(2,3)],market='ALGO-USDT-SWAP')])[0]
        self.assertTrue(all(isinstance(v,D) for v in row))

    def test_reject_gap_reset_duplicate_and_cross(self):
        for bad in (frame(3,4,[],[]),frame(2,0,[],[]),frame(2,2,[(1,7)],[]),
                    frame(2,5,[(1,8),('1.0',2)],[]),frame(2,3,[(3,1)],[]), self.opening):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                verify([self.opening,bad])

    def test_reject_invalid_values_and_symbol(self):
        for bad in (frame(2,3,[(2,'NaN')],[]),frame(2,3,[(2,-1)],[]),
                    frame(2,3,[],[],market='ALGO-USDT-SWAP'),
                    frame(2,3,[],[],9),frame(2,3,[],[],86400000),
                    dict(self.opening,raw='{"data":[],"data":[]}')):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                verify([self.opening,bad])
