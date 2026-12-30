import unittest

from runner_review import phase, reconcile


def fixture():
    decision = dict(asset='example', status='paper_entry', detectedAt=1)
    trade = dict(eventId='demo', asset='example', symbol='X-USDT', entryAt=2, sellBase='99.8',
                 costUSDT='100', entryQuote=dict(ordersSent=0, status='observed', quote='USDT',
                    instrument='X-USDT', bookTimeMs=2, unspentQuote='0', budget='100',
                    feeBpsAssumption='20', buyBase='100', buyFeeBase='0.2',
                    unsellableBaseDust='0', sellBase='99.8'),
                 lastExitQuote=dict(at=3, grossUSDT='100', netUSDT='99.8', fullSizeBase='99.8'))
    account = dict(positions={'X-USDT': trade}, closed=[], decisions={'demo': decision},
                   feeBpsPerSide=20, startedAt=0, asOf=5, cashUSDT='900')
    quote = dict(source='full_size_exit', reason=None, quoteAt=3, ageMs=2, netUSDT='99.8')
    report = dict(complete=True, marks={'X-USDT': quote}, cashUSDT='900',
                  realizedUSDT='0', liquidationEquityUSDT='999.8', unrealizedUSDT='-0.2')
    return account, report


class RunnerReview(unittest.TestCase):
    def test_open_price_is_not_realized(self):
        account, report = fixture()
        positions, journal, metrics = reconcile(account, report, {})
        self.assertEqual(len(positions), 1)
        self.assertFalse(journal)
        self.assertEqual(metrics['realizedUSDT'], 0)
        self.assertEqual(metrics['netUSDT'], '-0.2')
        self.assertEqual(metrics['missingReferenceClose'], ['demo'])

    def test_reject_mismatch_and_old_price(self):
        for field, value in [('ageMs', 12), ('netUSDT', '99.81'), ('reason', 'failed')]:
            account, report = fixture()
            report['marks']['X-USDT'][field] = value
            with self.assertRaises(ValueError):
                reconcile(account, report, {})
        account, report = fixture()
        account['asOf'] = 60004
        report['marks']['X-USDT']['ageMs'] = 60001
        with self.assertRaises(ValueError):
            reconcile(account, report, {})

    def test_closed_reconciled_once(self):
        account, report = fixture()
        position = account['positions'].pop('X-USDT')
        trade = dict(position, exitAt=3, reason='stop', netPnlUSDT='-0.2')
        account.update(closed=[trade], cashUSDT='999.8')
        report.update(marks={}, cashUSDT='999.8', realizedUSDT='-0.2', unrealizedUSDT='0')
        self.assertEqual(reconcile(account, report, {})[2]['closed'], 1)
        trade['netPnlUSDT'] = '-0.1'
        with self.assertRaises(ValueError):
            reconcile(account, report, {})

    def test_no_post_signal_vote(self):
        vote = dict(reason='passed', observedAt=5, end=4, rising=15, peers=20)
        self.assertEqual(phase('demo', dict(detectedAt=6), {'demo': vote}), 'passed')
        with self.assertRaises(ValueError):
            phase('demo', dict(detectedAt=5), {'demo': vote})
