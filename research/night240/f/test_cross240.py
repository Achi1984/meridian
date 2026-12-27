"""Standalone evidence checks on the two frozen PRs. No strategy imports."""
import os
import unittest
from pathlib import Path
import numpy as np
import pandas as pd
from test_control240 import guard, read, archive, bounds, QUARTER, WEEK

ROOT = Path(__file__).resolve().parent
REF = Path(os.environ.get('RE_REF','ref'))
D = ROOT.parent/'d'
E = ROOT.parent/'e'


def table(path):
    guard()
    return pd.read_csv(path)


def settle(frame, book, rule, lag, cost, end):
    curve = np.ones(len(frame))*1000
    wealth = 1000
    results = []
    moved = 0
    for buy,sell in zip(book.entry,book.exit):
        left = frame.index.get_loc(buy)
        price = frame.at[buy,1]
        if rule=='week':
            close = min(buy+WEEK,sell)
        elif rule in ('stop','target'):
            path = frame.loc[buy:sell-1,4]
            hits = path[path<=.9*price] if rule=='stop' else path[path>=1.2*price]
            close = min(hits.index[0]+QUARTER+lag,sell) if len(hits) else sell
        else:
            close = sell
        moved += close!=sell
        final = close==end
        right = len(frame)-1 if final else frame.index.get_loc(close)
        exit_price = frame.iloc[-1][4] if final else frame.at[close,1]
        stake = wealth/2 if rule=='half' else wealth
        curve[left:right] = wealth + stake*(frame[4].values[left:right]/price/(1+cost)-1)
        gain = stake*((exit_price/price)*(1-cost)/(1+cost)-1)
        results.append((close,gain))
        wealth += gain
        curve[right:] = wealth
        if rule=='pause' and gain<0:
            break
    return curve,pd.Series(dict(results)),moved


class Independent(unittest.TestCase):
    def test_journal(self):
        raw = table(REF/'trades.csv')
        for col in ['entry','exit']:
            raw[col] = pd.to_datetime(raw[col],utc=True).astype('int64')//10**6
        extra = table(D/'re40.csv').query("rule!='original'")
        quotes = {c:archive(c,'spot') for c in ('BTC','ETH')}
        self.assertEqual(len(extra),180)
        for (era,model,bp,delay,rule),cases in extra.groupby(['era','model','bp','delay','rule']):
            start,end = bounds(era)
            ledgers = {}
            for c,q in quotes.items():
                book = raw.query("coin==@c and model==@model and bp==@bp and delay==@delay and era==@era")
                self.assertTrue((book.entry<book.exit).all())
                self.assertTrue((book.entry.iloc[1:].values>book.exit.iloc[:-1].values).all())
                ledgers[c] = settle(q.loc[start:end-1],book,rule,delay*60000,bp/10000,end)
            (x,a,n),(y,b,m) = ledgers.values()
            ledgers['Mix'] = ((x+y)/2,pd.concat([a,b])/2,n+m)
            for row in cases.itertuples():
                curve,pnl,k = ledgers[row.coin]
                self.assertEqual((row.earlier,row.n),(k,len(pnl)))
                equity = np.r_[1000,curve]
                dd = (1-equity/np.maximum.accumulate(equity)).max()*100
                weekly = pnl.groupby(pd.to_datetime(pnl.index,unit='ms').to_period('W')).sum()
                def drop(z):
                    return z.sum()-z.clip(lower=0).nlargest(5).sum()
                np.testing.assert_allclose([row.net,row.dd_pct,row.no5,row.no5weeks],
                    [pnl.sum(),dd,drop(pnl),drop(weekly)],rtol=0,atol=5.1e-7)

    def test_catalog(self):
        data = table(REF/'catalog.csv')
        self.assertEqual(list(data.id),list(range(1,188)))
        self.assertEqual(data.category.nunique(),11)
        bots = data[data.category=='Live bot']
        self.assertEqual(len(bots),24)
        self.assertTrue(bots.commit.str.fullmatch('[a-f0-9]{40}').fillna(False).all())
        self.assertFalse(table(REF/'rank.csv').screen.any())

    def test_decisions(self):
        refs = read('scores210').set_index(['venue','period','bp','base','variant'])
        cases = table(E/'windows235.csv')
        self.assertEqual(len(cases),112)
        for x in cases.itertuples():
            for tag,key,mode in [('algo','algo','original'),('rotation','183','original'),
                                 ('own',x.base,'original'),('atr',x.base,'atr')]:
                base = refs.loc[(x.venue,x.period,x.bp,key,mode)]
                passed = (x.net>0 and x.net>=.9*base.net and x.closed_dd<=base.closed_dd
                          and x.ex5>0 and x.ex5>base.ex5 and getattr(x,'ex_'+tag)>0)
                self.assertEqual(getattr(x,'pass_'+tag),bool(passed))


if __name__=='__main__':
    unittest.main()
