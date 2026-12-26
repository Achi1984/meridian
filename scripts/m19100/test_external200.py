import unittest
from external200 import bitcoin,india,stamp,D,summarize


class ExternalLedger(unittest.TestCase):
    def test_fifo_partial_inventory(self):
        def fill(side,q,p,day):
            amount = D(p)*q
            return dict(date=f'2025-01-{day:02d}',symbol='X',shares=q,price=p,side=side,
                        gross_value=amount,transaction_cost=amount/500,
                        net_cash_flow=(amount if side=='SELL' else -amount)-amount/500)
        rows=[fill('BUY',3,10,1),fill('BUY',5,20,2),fill('SELL',4,15,3)]
        trades,n=india(rows)
        self.assertEqual((n,trades[0][1],trades[0][2],trades[0][3]),(1,10,D('0.22'),42))
        with self.assertRaises(ValueError):
            india(rows[2:])

    def test_week_stress(self):
        dates=[stamp(f'2025-01-{d:02d}') for d in (1,8,15,22,29)]+[stamp('2025-02-05')]
        r=summarize('demo','all',[(d,D(i),D(1),4) for i,d in enumerate(dates)],0)
        self.assertEqual((r['net1'],r['net2'],r['ex5_1'],r['ex5_2']),(9,3,-1,-2))

    def test_wien(self):
        with self.assertRaises(ValueError):
            stamp('2026-12-31T23:00:00+00:00')

    def test_btc_fees(self):
        row=dict(entry_time='2024-01-01T04:00:00+00:00',exit_time='2024-01-01T08:00:00+00:00',
                 entry_price='100',exit_price='120',entry_notional_usdt='100',exit_notional_usdt='120',
                 entry_fee_usdt='.1',exit_fee_usdt='.12',qty_btc='1',gross_pnl_usdt='20',
                 net_pnl_usdt='19.78',size_fraction_of_equity='.01',is_open='False',hours_held=4,bars_held=1)
        self.assertEqual(bitcoin([row])[0][0][2],D('.22'))
        with self.assertRaises(ValueError):
            bitcoin([dict(row,net_pnl_usdt='20')])
