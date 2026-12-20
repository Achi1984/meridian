import copy
import unittest
from unittest.mock import patch

import scanner

STAMP = '2026-12-20T13:06:00Z'
NOW = scanner._ms(STAMP)
END = NOW // scanner.STEP * scanner.STEP
LIVE = dict(instId='ABC-USDT', state='live', instType='SPOT', baseCcy='ABC', quoteCcy='USDT')


def universe():
    assets = [dict(id=str(n), rank=n) for n in range(1, 1001)]
    market = dict(exchange='okx', symbol='ABC-USDT', base='ABC', quote='USDT',
                  identitySource='coingecko-okex-ticker', observedAt=STAMP)
    assets[100].update(symbol='abc', intervals=dict(market=market), observedAt=STAMP,
                       fresh=True, metrics=dict(priceUsd=2))
    return dict(observedAt=STAMP, assets=assets, coverage=dict(
        rankCoverage=dict(status='complete'), alternatePrices=dict(marks={'102': {}})))


def bars():
    return [[str(END - i * scanner.STEP),'2','3','1','2','0','0','10','1']
            for i in range(1, 13)]


class ScannerTest(unittest.TestCase):
    @patch('scanner._get')
    def test_partial_and_closed(self, get):
        d = universe()
        original = copy.deepcopy(d)
        get.side_effect = [[LIVE], bars()]
        out = scanner.scan(d, NOW)
        self.assertEqual(d, original)
        self.assertEqual((out['fresh'], out['stale'], out['alternate']), (1,999,1))
        self.assertEqual(out['complete'], 1)
        self.assertEqual(out['results']['101']['amihud_5m'],0)
        self.assertEqual(out['results']['101']['last15m'], [END-4*scanner.STEP,2,3,1,2,30])

    @patch('scanner._get')
    def test_no_fetch_on_invalid(self, get):
        d = universe()
        self.assertFalse(scanner.scan(d, NOW+scanner.HOUR)['attempted'])
        d['assets'][1]['rank'] = 1
        self.assertFalse(scanner.scan(d, NOW)['ranked'])
        get.assert_not_called()

    @patch('scanner._get')
    def test_reject_ambiguous(self, get):
        d = universe()
        d['assets'][0]['intervals'] = d['assets'][100]['intervals']
        get.return_value = [LIVE]
        self.assertFalse(scanner.scan(d, NOW)['attempted'])

    @patch('scanner._get')
    def test_fail_closed(self, get):
        for index, value in [(8,'0'), (0,str(END)), (1,'nan'), (3,'4'), (7,'-1')]:
            rows = bars()
            rows[1][index] = value
            get.side_effect = [[LIVE], rows]
            self.assertFalse(scanner.scan(universe(), NOW)['complete'])
        get.side_effect = [OSError('provider')]
        self.assertEqual(scanner.scan(universe(), NOW)['errors']['missing_instruments'], 1)

    @patch('scanner._get')
    def test_partial_never_invents_missing_rank(self, get):
        d = universe()
        d['assets'].pop(500)
        d['coverage']['rankCoverage']['status']='partial'
        get.side_effect = [[LIVE],bars()]
        out=scanner.scan(d,NOW)
        self.assertEqual((out['ranked'],out['missing_ranks'],out['complete']),(999,[501],1))
        d['coverage']['duplicateIds']=['101']
        self.assertEqual(scanner.scan(d,NOW)['attempted'],0)

    @patch('scanner._page')
    @patch('scanner._get')
    def test_expansion(self, get, page):
        d = universe()
        del d['assets'][100]['intervals']
        old = copy.deepcopy(d)
        row = dict(base='ABC', coin_id='101', market={'identifier':'okex'},
                   target_coin_id='tether', target='USDT', is_stale=False,
                   is_anomaly=False, last_fetch_at=STAMP)
        page.side_effect = [[row], []]
        get.side_effect = [[LIVE],bars()]
        out = scanner.scan(d, NOW, expand=True)
        self.assertEqual((out['expanded_ids'], out['complete']), (['101'],1))
        self.assertEqual(len(set(out['pages'])), 2)
        self.assertEqual(d, old)
        page.side_effect = [[row], [dict(row, coin_id='another')]]
        out = scanner.scan(d, NOW, expand=True)
        self.assertEqual((out['conflicts'],out['attempted']), (['101'],0))
        page.side_effect = [[dict(row,last_fetch_at='2026-12-19T13:06:00Z')], []]
        self.assertEqual(scanner.scan(d,NOW,expand=True)['attempted'],0)

    @patch('scanner._page')
    @patch('scanner._get')
    def test_partial_expansion_blocks_conflicting_ids_and_ranks(self, get, page):
        d = universe()
        d['assets'].pop(500)
        d['coverage'].update(rankCoverage=dict(status='partial'),
                             duplicateIds=['102'], duplicateRanks=[103])
        entries = []
        for i,base in [(102,'X'),(103,'Y'),(104,'Z')]:
            d['assets'][i-1]['symbol'] = base
            entries.append(dict(base=base,coin_id=str(i),market={'identifier':'okex'},
                                target_coin_id='tether',target='USDT',is_stale=False,
                                is_anomaly=False,last_fetch_at=STAMP))
        original = copy.deepcopy(d)
        page.side_effect = [entries,[]]
        get.side_effect = [[LIVE]+[dict(LIVE,baseCcy=b,instId=b+'-USDT') for b in 'XYZ'],
                           bars(),bars()]
        out = scanner.scan(d, NOW, expand=True)
        self.assertEqual(d,original)
        self.assertEqual(out['status'],'Unvollständig, nur Beobachtung')
        self.assertEqual(out['missing_ranks'],[501])
        self.assertEqual(out['errors']['ambiguous_identity'],2)
        self.assertEqual(out['expanded_ids'],['104'])
        self.assertEqual(set(out['results']),{'101','104'})
        self.assertEqual(out['fresh'],1)
        self.assertEqual(get.call_count,3)
        self.assertEqual(page.call_count,2)

    @patch('scanner._page')
    @patch('scanner._get')
    def test_stale_partial_never_requests_tickers(self, get, page):
        d = universe()
        d['assets'].pop()
        self.assertFalse(scanner.scan(d,NOW+scanner.HOUR,expand=True)['attempted'])
        page.assert_not_called()
        get.assert_not_called()


class Priority(unittest.TestCase):
    def test_existing_before_extra(self):
        old = [dict(id=i) for i in range(35)]
        extra = [dict(id=i+35,v12_new=True) for i in range(150)]
        a = scanner.prioritize(extra+old,0)
        b = scanner.prioritize(extra+old,3*scanner.HOUR)
        self.assertEqual(a[:35],old)
        self.assertEqual(len(a),120)
        self.assertEqual(len({i['id'] for i in a+b}),185)

    def test_overflow_rotates_both_groups(self):
        old = [dict(id=i) for i in range(130)]
        extra = [dict(id=i+130,v12_new=True) for i in range(8)]
        a = scanner.prioritize(extra+old,0)
        b = scanner.prioritize(extra+old,3*scanner.HOUR)
        self.assertEqual(len(a),120)
        self.assertEqual(sum(bool(x.get('v12_new')) for x in a),4)
        self.assertEqual(len({x['id'] for x in a+b}),138)
