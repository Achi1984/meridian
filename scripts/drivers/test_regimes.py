import unittest
from datetime import date, timedelta
from regimes import compare, label


def sessions():
    calendar = [date(2025,1,1) + timedelta(days=i) for i in range(160)]
    return [dict(day=d.isoformat(), close=100.) for d in calendar if d.weekday()<4]


class Regimes(unittest.TestCase):
    def test_warmup_and_ties(self):
        days = sessions()
        days[80]['close'] = 105.
        rows = list(label(days, {}).values())
        self.assertEqual(rows[19]['trend'], 'unknown')
        self.assertEqual(rows[20]['trend'], 'down')
        self.assertEqual(rows[79]['vol'], 'unknown')
        self.assertEqual(rows[80]['vol'], 'high')
        self.assertEqual(rows[80]['trend'], 'up')
        self.assertEqual(label(sessions(), {})[days[80]['day']]['vol'], 'low')
        self.assertEqual(rows[:80], list(label(days[:80], {}).values()))

    def test_calendar(self):
        days = sessions()
        rows = label(days, {'2025-03-19':'FOMC'})
        self.assertEqual(rows['2025-03-19']['macro'], 'event')
        self.assertEqual(rows['2025-03-18']['macro'], 'other')
        self.assertEqual(rows['2025-03-19']['expiry'], 'near')
        self.assertEqual(rows['2025-03-24']['expiry'], 'other')
        self.assertEqual(rows['2025-04-15']['expiry'], 'other')
        with self.assertRaises(ValueError):
            label(days + days, {})

    def test_attribution(self):
        days = sessions()[:8]
        labels = label(days, {days[0]['day']:'CPI', days[1]['day']:'FOMC'})
        trades = [dict(day=r['day'], rule='plain', net=i, stress=-i)
                  for i,r in enumerate(days)]
        rows = compare(labels, trades)
        sub = [r for r in rows if r['factor']=='macro' and r['period']=='2024-25']
        self.assertEqual(sum(r['net_contribution'] for r in sub), 3.5)
        self.assertEqual(sub[0]['n'], 2)
        self.assertIsNone(sub[0]['stress_ex5'])
        self.assertEqual(sub[0]['without_net_ex5'], 2)
        self.assertEqual(sub[0]['without_stress_ex5'], -7)
        self.assertEqual(sub[1]['stress_ex5'], -7)
        self.assertTrue(all(r['net'] is None for r in rows if r['period']=='2026'))
        with self.assertRaises(ValueError):
            compare(labels, trades + trades)
