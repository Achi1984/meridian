from datetime import date,timedelta
from unittest import TestCase

from daily import run,summary_row


def event(i, **kwargs):
    day = date(2025,1,6) + timedelta(days=(i//4)*7+i%4)
    d = dict(day=str(day),market='NQ',btc=2,eth=1,btc_vol=3,eth_vol=3,
             btc_oi=1,eth_oi=1,move=10,entry=20000,exit=20010)
    d.update(kwargs)
    return d


class DailyTest(TestCase):
    def test_grid_and_cost(self):
        rows,s,_ = run([event(0),event(0,market='ES',move=-10,eth=-1,entry=5000,exit=5010)])
        self.assertEqual(len(s),120)
        self.assertFalse(any(r['both_pass'] for r in s))
        self.assertTrue(all(r['trim_bp'] is None for r in s))
        self.assertEqual(len(rows),16)
        for r in rows:
            expected = 0.625 if r['market']=='NQ' else 2.2
            self.assertAlmostEqual(r['cost_bp'],expected)
            self.assertAlmostEqual(r['stress_bp'],r['net_bp']-expected)
            self.assertEqual(r['side']=='long',(r['market']=='ES')==(r['strategy']=='reverse'))

    def test_selection(self):
        rows,_,_ = run([event(0,move=9.99),event(1,btc=0,eth_oi=None),
                        event(2,btc=0,eth=-1),event(3,eth=-1,btc_oi=0)])
        self.assertEqual(len(rows),4)
        self.assertEqual({r['group'] for r in rows},{'eth','btc'})
        self.assertEqual({r['filter'] for r in rows},{'base'})

    def test_history(self):
        events = [event(i,eth=i,move=i*2+3,eth_vol=i) for i in range(28)]
        events[0]['move'] = -150
        events.append(event(28,eth=28,move=20,eth_vol=400,btc_vol=4,btc_oi=None))
        rows,_,d = run(reversed(events))
        self.assertEqual(d[-1]['train_n'],26)
        self.assertEqual(d[-1]['eth_median12'],21.5)
        self.assertAlmostEqual(d[-1]['eth_prediction'],59)
        self.assertIsNone(d[11]['eth_prediction'])
        self.assertIsNone(d[12]['btc_prediction'])
        end = [r for r in rows if r['day']==events[-1]['day']]
        self.assertEqual({r['filter'] for r in end if r['group']=='both'},{'base','volume'})
        self.assertEqual(len([r for r in end if r['group']=='eth']),10)

    def test_risk(self):
        k=('NQ','eth','base','reverse','2026')
        trades=[dict(side='long' if i%2 else 'short',net_bp=20,stress_bp=100 if i<3 else -1)
                for i in range(20)]
        result=summary_row(k,trades)
        self.assertEqual(result['trim_bp'],-1)
        self.assertEqual(result['status'],'failed')
        self.assertEqual(summary_row(k,trades[1:])['status'],'too_small')
        for r in trades:
            r['stress_bp']=1
        self.assertEqual(summary_row(k,trades)['status'],'pass')

    def test_bad_rows(self):
        for events in ([event(0),event(0)], [event(0,day='2025-01-05')],
                       [event(0,btc_oi=float('nan'))], [event(0,entry=0)]):
            with self.assertRaises(ValueError):
                run(events)
