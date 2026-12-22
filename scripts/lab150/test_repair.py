import json
import unittest
from unittest.mock import patch

from repair import analyze,render,legacy,FEE,SLIP,HOUR,reconcile

T=20800*24*HOUR
NOW=T+20*HOUR


def pair(value):
    return {'fixed':value,'compound':value}


def ledger(unpaid=False):
    enter=100*(1-SLIP)
    exit_price=99
    fee=FEE*(enter+exit_price)
    cash=0 if unpaid else .1
    net=enter-exit_price-fee+cash
    gap=T+8*HOUR if unpaid else T+7*HOUR
    trade=dict(entryBar=T+5*HOUR,exitBar=T+9*HOUR,entry=enter,exit=exit_price,
               unverifiedFundingHours=[gap],fees=pair(fee),net=pair(net),funding=pair(cash))
    def bot(rows,profit):
        return dict(position=None,trades=rows,**pair(dict(balance=1000+profit,equity=1000+profit,
                    peak=1000+profit, drawdown=0.,closed=len(rows))))
    data=dict(instrument='BTC-USDT-SWAP',version=1,phase='running',start=T,
              cursor=NOW,asOf=NOW,bots={'Long':bot([],0),'Short':bot([trade],net)})
    raw=json.dumps(data)
    return dict(raw=raw,blob_sha=legacy.audit.blob_sha(raw))


def fake(endpoint,**params):
    if endpoint=='public/funding-rate-history':
        return [dict(instId='BTC-USDT-SWAP',fundingTime=str(T+i*HOUR),realizedRate='.001')
                for i in (16,8,0)]
    return [[str(T+i*HOUR),'100','102','98','101','0','0','0','1'] for i in range(9,4,-1)]


class RepairTest(unittest.TestCase):
    def test_confirm_without_double_count(self):
        with patch('repair.fetch',side_effect=fake):
            r=analyze(ledger(),NOW)
        self.assertEqual(r['status'],'reconciled')
        row=r['rows'][0]
        self.assertAlmostEqual(row['repaired_net'],row['booked_unchecked'])
        self.assertAlmostEqual(row['doubled_fee_net'],row['repaired_net']-FEE*(99.97+99))
        self.assertEqual(row['covered'],0)
        self.assertIn('Lückenstunden 1',render(r))
        with patch('repair.fetch',side_effect=AssertionError):
            self.assertEqual(analyze(ledger(),NOW,r),r)

    def test_missing_settlement_adjustment(self):
        with patch('repair.fetch',side_effect=fake):
            r=analyze(ledger(True),NOW)
        self.assertAlmostEqual(r['rows'][0]['funding_adjustment'],.1)
        self.assertAlmostEqual(r['rows'][1]['funding_adjustment'],.1)
        self.assertEqual(list(r['repairs'].values())[0]['due_in_gaps'],[T+8*HOUR])

    def test_failed_checks_stay_unknown(self):
        for fault in ('gap','future','wrong_inst','price','bar','wrong_rate','absence'):
            def bad(endpoint,**params):
                rows=fake(endpoint)
                if fault=='absence':
                    raise OSError()
                if endpoint.startswith('public'):
                    if fault=='gap': del rows[1]
                    if fault=='future': rows[0]['fundingTime']=NOW+HOUR
                    if fault=='wrong_inst': rows[0]['instId']='ETH-USDT-SWAP'
                    if fault=='wrong_rate': rows[1]['realizedRate']=.01
                else:
                    if fault=='price': rows[-1][1]='101'
                    if fault=='bar': rows[0][-1]='0'
                return rows
            with self.subTest(fault=fault),patch('repair.fetch',side_effect=bad):
                r=analyze(ledger(),NOW)
                self.assertEqual(r['status'],'incomplete')
                self.assertIsNone(r['rows'][0]['repaired_net'])

    def test_long_pays_and_entry_excluded(self):
        t=dict(entryBar=T,exitBar=T+8*HOUR,entry=100*(1+SLIP),exit=99,
               fees=pair(FEE*(99+100*(1+SLIP))),funding=pair(0),unverifiedFundingHours=[T+8*HOUR])
        proof=dict(instrument='BTC-USDT-SWAP',observed=NOW,
                   rates=[[T+i*HOUR,.001] for i in (0,8,16)],
                   opens=[[T+i*HOUR,100] for i in range(9)])
        self.assertAlmostEqual(reconcile(t,1,proof,NOW)['corrections']['fixed'],-.1)
        proof['observed']=NOW+1
        self.assertRaises(ValueError,reconcile,t,1,proof,NOW)

    def test_failed_shorts_cannot_starve_later_trades(self):
        data=json.loads(ledger()['raw'])
        short=data['bots']['Short']
        trade=short['trades'][0]
        short['trades']=[dict(trade,entryBar=T+i*5*HOUR, exitBar=T+(i*5+4)*HOUR,
                              unverifiedFundingHours=[T+(i*5+2)*HOUR]) for i in range(6)]
        for mode in ('fixed','compound'):
            balance=1000+6*trade['net'][mode]
            short[mode].update(closed=6,balance=balance,equity=balance,peak=balance)
        later=T+50*HOUR
        data.update(cursor=later,asOf=later)
        raw=json.dumps(data)
        receipt=dict(raw=raw,blob_sha=legacy.audit.blob_sha(raw))
        with patch('repair.acquire',side_effect=OSError()) as get:
            first=analyze(receipt,later)
            self.assertEqual(get.call_count,5)
            get.reset_mock()
            again=analyze(receipt,later,first)
            self.assertEqual(get.call_count,5)
            self.assertIn(short['trades'][5],[a.args[0] for a in get.call_args_list])
            self.assertEqual(len(again['unresolved']),6)

    def test_blob_identity(self):
        self.assertEqual(analyze(dict(ledger(),blob_sha='0'*40),NOW)['status'],'invalid')
        self.assertEqual(analyze(ledger(),NOW-1)['status'],'invalid')
