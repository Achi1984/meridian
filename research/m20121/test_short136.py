import csv
from pathlib import Path
import unittest
from unittest.mock import patch

from short136 import Book, isolated, metrics, risk51

Q = risk51.Q


class Short136(unittest.TestCase):
    def test_short_fee_and_funding(self):
        book = Book()
        with patch.object(risk51, 'path', return_value=({0:100,Q:90},{0:.1,Q:.01})):
            book.add(None,'OKX',7,0,Q,'ETH',100,10+.9-.133,True)
        self.assertAlmostEqual(book.carry,.9)
        self.assertAlmostEqual(book.fees,.133)
        self.assertAlmostEqual(book.delta[0],-.14)

    def test_window_and_overlap(self):
        a,b = risk51.WINDOWS['early']
        d = risk51.DAY
        outside = [(t,t+d,0,0,'ETH') for t in (a-d,b-d)]
        self.assertEqual(isolated(None,'early',7,outside).count,0)
        with patch.object(Book,'add',return_value=0):
            with self.assertRaises(ValueError):
                isolated(None,'early',7,[(a,a+d,0,0,'ETH')]*2)

    def test_combined_marks_and_weekly_netting(self):
        long,short = Book(),Book()
        long.delta.update({Q:-100,2*Q:150})
        long.sales[2*Q] = 50
        short.delta.update({Q:50,2*Q:-100})
        short.sales[2*Q] = -50
        v = metrics(long,.8,short)
        self.assertEqual(v[3:5],[-10,-10])
        self.assertAlmostEqual(v[5],3)
        self.assertAlmostEqual(v[6],1)
        long.missing.add(Q)
        self.assertAlmostEqual(metrics(long,.8,short)[5],1)

    def test_archive_reconciliation(self):
        with Path(__file__).with_name('short136.csv').open() as f:
            rows = {(r['era'],int(r['bp']),r['allocation']):r for r in csv.DictReader(f)}
        self.assertEqual(len(rows),12)
        for era,bp,ref,original in [('early',7,69.9574187,132.725004),
                                   ('early',14,33.4363301,108.80645),
                                   ('OKX',7,799.7479628,-170.859142),
                                   ('OKX',14,732.2013106,-206.370529)]:
            s = rows[era,bp,'short']
            self.assertAlmostEqual(float(rows[era,bp,'defensive']['net']),ref)
            self.assertAlmostEqual(float(rows[era,bp,'cash']['net']),.8*ref,6)
            self.assertAlmostEqual(float(s['short_net']),original*.2,6)
            self.assertAlmostEqual(float(s['net']),.8*ref+original*.2,6)
