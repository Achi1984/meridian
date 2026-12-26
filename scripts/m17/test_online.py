import unittest
from unittest.mock import patch

from online import END, H, MARKETS, closed, fetch, report

NOW = 1798243200000 + 4*H


def sample(h):
    rows = [[str(NOW-i*h*H),'100','101','99','100','1','100','100',str(int(i>0))]
            for i in range(100)]
    return dict(code='0', data=rows)


class Online(unittest.TestCase):
    def test_live_bar_excluded(self):
        payload = sample(1)
        payload['data'][0][4] = '200'
        self.assertEqual(closed(payload,1,NOW)[-1]['close'],100)

    def test_blocks(self):
        for index, value in [(0,'0'), (2,'99'), (4,'NaN'), (7,'0'), (8,'0')]:
            payload = sample(1)
            payload['data'][1][index] = value
            with self.assertRaises(ValueError):
                closed(payload,1,NOW)

    def test_late(self):
        with self.assertRaises(ValueError):
            closed(sample(1),1,NOW+H)

    def test_no_fetch_after_cutoff(self):
        with patch('online.now_ms',side_effect=ValueError), patch('online.subprocess.run') as cmd:
            with self.assertRaises(ValueError):
                fetch((MARKETS[0],1))
            cmd.assert_not_called()
        with self.assertRaises(ValueError):
            closed(sample(4),4,END)

    def test_no_execution(self):
        data = {(s,h): sample(h) for s in MARKETS for h in (1,4)}
        result = report(data,NOW)
        self.assertFalse(result['orders_enabled'])
        self.assertEqual(result['winners'],[])
        self.assertEqual(result['observations'],[])
        data[MARKETS[0],4]['data'][1][4] = '101'
        with self.assertRaises(ValueError):
            report(data,NOW)
