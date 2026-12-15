import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from launch_liquidity_study import SIZE, USDC, WSOL, run


class MatchedStudyTest(unittest.TestCase):
    def test_four_arms_share_quotes_and_track_rejected_winner(self):
        clock = [1000]
        def sleep(seconds):
            clock[0] += seconds

        def discover(watch):
            return [dict(mint=m, pool=m, created='test', buys=b, sells=4)
                    for m, b in [('a', 14), ('b', 8)]]

        def evidence(row, read, at):
            return dict(status='pass' if row['mint']=='a' else 'reject')

        calls = set()
        def quote(src, dst, qty):
            if dst == WSOL:
                return 1
            if src == USDC:
                return 100
            key = (clock[0], src)
            self.assertNotIn(key, calls)
            calls.add(key)
            if clock[0] == 1060:
                return 16_000_000
            if clock[0] == 1120:
                return 15_000_000
            return SIZE if clock[0] < 1600 else 25_000_000

        with TemporaryDirectory() as tmp:
            report = Path(tmp)/'summary.json'
            log = io.StringIO()
            run(report, log, discover=discover, buyers=evidence, quote=quote,
                now=lambda:clock[0], sleep=sleep)
            s = json.loads(report.read_text())['accounts']
            self.assertAlmostEqual(s['baseline']['realizedNetUsdc'], 9.8)
            self.assertAlmostEqual(s['liquidity']['realizedNetUsdc'], -10.2)
            self.assertAlmostEqual(s['buyer']['realizedNetUsdc'], 4.9)
            self.assertAlmostEqual(s['combined']['realizedNetUsdc'], -5.1)


    def test_wait_control_and_buyer_share_first_eligible_quote(self):
        for status in ('pass', 'reject', 'unknown'):
            with self.subTest(status=status), TemporaryDirectory() as tmp:
                clock = [180]
                assessments, buys = [], []
                row = dict(mint='m', pool='p', created='1970-01-01T00:00:00Z',
                           buys=9, sells=3)

                def sleep(seconds):
                    clock[0] += seconds

                def quote(src, dst, qty):
                    if dst == WSOL:
                        return 1
                    if src == USDC:
                        buys.append(clock[0])
                        return clock[0]
                    return SIZE

                def evidence(row, read, at):
                    assessments.append(at)
                    return dict(status=status if at >= 300 else 'unknown')

                report = Path(tmp)/'summary.json'
                log = io.StringIO()
                run(report, log, discover=lambda _: [row], buyers=evidence,
                    quote=quote, now=lambda: clock[0], sleep=sleep)
                self.assertEqual(assessments, [180, 300])
                self.assertEqual(buys, [180, 300])
                events = [json.loads(line) for line in log.getvalue().splitlines()]
                paired = [e for e in events if e.get('phase') == 'afterFiveMinutes'
                          and e['event'] == 'entry']
                self.assertTrue(all(e['at'] == 300 and e['qty'] == 300 for e in paired))
                self.assertEqual([e['arm'] for e in paired],
                                 ['baseline', 'buyer'] if status == 'pass' else ['baseline'])
                accounts = json.loads(report.read_text())['afterFiveMinutes']['accounts']
                self.assertEqual(accounts['baseline']['closed'], 1)
                self.assertEqual(accounts['buyer']['closed'], int(status == 'pass'))

    def test_all_arms_skip_and_later_peak_is_observed_without_a_fill(self):
        clock = [0]
        def sleep(seconds):
            clock[0] += seconds

        def quote(src, dst, qty):
            if dst == WSOL or src == USDC:
                return 100
            self.assertEqual(qty, 100)
            return 18_000_000 if clock[0] == 0 else 28_000_000

        with TemporaryDirectory() as tmp:
            report = Path(tmp)/'summary.json'
            row = dict(mint='m', pool='p', created='test', buys=10, sells=2)
            run(report, io.StringIO(), discover=lambda watch: [row],
                buyers=lambda *args: dict(status='reject'), quote=quote,
                now=lambda: clock[0], sleep=sleep)
            result = json.loads(report.read_text())
            path = result['candidatePaths']['m']
            self.assertEqual(path['observedQuotes'], 11)
            self.assertEqual(path['bestAt'], 60)
            self.assertEqual(path['lastQuoteAt'], 600)
            self.assertAlmostEqual(path['bestNetUsdc'], 7.9)
            self.assertEqual(set(path['arms'].values()), {'entryQuote'})
            self.assertTrue(all(a['entries'] == 0 for a in result['accounts'].values()))

    def test_production_reader_stitches_receipts_before_delayed_entry(self):
        from test_buyer_evidence import ROW, trade
        from bisect import bisect_right
        from buyer_evidence import BuyerWindow
        with TemporaryDirectory() as tmp:
            now = [1120]
            fetches = []
            row = dict(ROW, buys=10, sells=2)
            # Launch coverage exists at discovery, then 300 trades span ~33 seconds.
            stamps = list(range(1000, 1121)) + [1120+i/9 for i in range(1, 1622)]
            tape = [trade(i, 'ABCD'[i % 4], at=at) for i, at in enumerate(stamps)]
            quote_times = []

            def quote(src, dst, qty):
                quote_times.append(now[0])
                return 100 if src == USDC else SIZE

            def page(at):
                return {'data': tape[:bisect_right(stamps, at)][-300:]}

            def read(url, age):
                fetches.append(now[0])
                return page(now[0])

            def sleep(seconds):
                now[0] += seconds

            report = Path(tmp)/'summary.json'
            log = io.StringIO()
            run(report, log, discover=lambda _: [row], read=read,
                quote=quote,
                now=lambda: now[0], sleep=sleep)
            self.assertEqual(fetches, list(range(1120, 1301, 20)))
            self.assertTrue(all((at-1120) % 60 == 0 for at in quote_times))
            minute = BuyerWindow()
            for at in range(1120, 1301, 60):
                minute_result = minute.observe(row, lambda *args: page(at), at)
            self.assertEqual(minute_result['reason'], 'snapshotGap')
            events = list(map(json.loads, log.getvalue().splitlines()))
            mature = next(e for e in events if e['event'] == 'buyerEvidence'
                          and e['phases'] == ['afterFiveMinutes'])
            self.assertEqual((mature['status'], mature['observedTrades']), ('pass', 1740))
            self.assertEqual(mature['gapSeconds'], 0)
            self.assertLess(mature['pageSpanSeconds'], 34)
            self.assertEqual(json.loads(report.read_text())['afterFiveMinutes']
                             ['accounts']['buyer']['entries'], 1)
