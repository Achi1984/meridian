import unittest
from unittest.mock import patch,Mock
import universe as u


class Ranking(unittest.TestCase):
    def test_quote_not_contracts(self):
        api=Mock()
        names=['BTC','USDC','DOGE','SOL','SOXL']
        api.instruments.return_value={c:c+'-USDT-SWAP' for c in names}
        api._get.return_value=[dict(instId=c+'-USDT-SWAP',instType='SWAP',instCategory='1' if c!='SOXL' else '2',vol24h=n*1000)
                               for n,c in enumerate(names)]
        api.now.return_value=100*u.DAY+5
        api.bars.side_effect=lambda c,t,n:[dict(quote={'BTC':20,'DOGE':1,'SOL':0}[c])]*n
        order,end,skipped=u.ranked(api)
        self.assertEqual(order,[('BTC',1920),('DOGE',96)])
        self.assertEqual(end,100*u.DAY)
        self.assertIn('SOL',skipped)
        self.assertEqual(api.bars.call_count,3)

    def test_lag_and_missing_book(self):
        start,end=u.DAY,2*u.DAY
        def part(task):
            symbol,name,day=task
            rows={'15m':{t:.4 for t in range(day,day+u.DAY,u.BAR)},
                  'metrics':{t:t/u.STEP+1 for t in range(day,day+u.DAY,u.STEP)},
                  'bookDepth':{}}
            return name,rows[name],{},{}
        books={t:.7 for t in range(start,end,u.BAR)}
        with patch.object(u.depth,'part',part),patch.object(u.depth,'bids',return_value=books):
            rows,ev=u.features('DOGE',start,end)
            self.assertEqual(len(rows),96)
            self.assertAlmostEqual(rows[start]['oi_change'],288/285-1)
            books.pop(start)
            self.assertRaises(ValueError,u.features,'DOGE',start,end)

    def test_skip_missing_and_preserve_rank(self):
        order=[(str(i),100-i) for i in range(22)]
        def market(c,start,end):
            return (None,'missing') if c=='1' else (([],{},{},{}),None)
        with patch.object(u,'ranked',return_value=(order,100*u.DAY,{})),patch.object(u,'market',market),patch('builtins.print'):
            rows=list(u.load(u.DAY,25*u.DAY))
            self.assertEqual(len(rows),20)
            self.assertEqual(rows[-1][-1]['rank'],21)
            self.assertEqual(rows[-1][-1]['excluded'],{'1':'missing'})
            self.assertEqual(rows[0][-1]['excluded'],{})
