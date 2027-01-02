import unittest
from datetime import datetime, timedelta, timezone
from fractions import Fraction

from reference import calculate, weekly


UTC = timezone.utc
FRIDAY = datetime(2026, 12, 25, 12, tzinfo=UTC)
SUNDAY = datetime(2027, 1, 3, 23, 59, tzinfo=UTC)
MONDAY = datetime(2027, 1, 4, tzinfo=UTC)


def case(entry=SUNDAY, exit_at=MONDAY, requested='29', reserved='19',
         lot='10', journal_notional='100', journal_net='-5'):
    return calculate(entry, exit_at, requested, reserved, lot, journal_notional, journal_net)


class ReferenceTest(unittest.TestCase):
    def test_floor_each_before_subtraction(self):
        row = case(requested='19', reserved='11', lot='10')
        self.assertEqual((row['requested_contracts'], row['reserved_contracts'],
                          row['missing_contracts']), (1, 1, 0))
        self.assertEqual(row['delta'], 0)
        row = case(requested='20', reserved='19.99', lot='10')
        self.assertEqual(row['missing_contracts'], 1)

    def test_net_scaled_from_original_journal_including_costs(self):
        row = case(requested='39', reserved='10', journal_net='-7.5')
        self.assertEqual(row['missing_contracts'], 2)
        self.assertEqual(row['missing_net'], Fraction(-3, 2))
        self.assertEqual(row['loss_avoided'], Fraction(3, 2))
        self.assertEqual(row['missed_profit'], 0)
        self.assertEqual(row['delta'], Fraction(3, 2))
        row = case(reserved='0', journal_net='12')
        self.assertEqual(row['missing_net'], Fraction(12, 5))
        self.assertEqual(row['missed_profit'], Fraction(12, 5))
        self.assertEqual(row['loss_avoided'], 0)
        self.assertEqual(row['delta'], Fraction(-12, 5))

    def test_open_unknown_not_zero_or_imputed(self):
        opened = case(exit_at=None, journal_net=None)
        closed = case(exit_at=SUNDAY + timedelta(seconds=1))
        self.assertIsNone(opened['missing_net'])
        self.assertIsNone(opened['carryover'])
        report = weekly([opened, closed])[('forward', week_date(2026, 12, 28))]
        self.assertEqual(report['open'], 1)
        self.assertEqual(report['known']['delta'], Fraction(1, 2))
        self.assertIsNone(report['total'])
        self.assertIsNone(case(exit_at=None, journal_net=None, reserved='29')['delta'])

    def test_entry_week_carryover_and_utc_phase(self):
        old = case(entry=FRIDAY, exit_at=FRIDAY + timedelta(days=8))
        crossing = case()
        next_week = case(entry=MONDAY, exit_at=MONDAY + timedelta(minutes=1), journal_net='3')
        local = case(entry=MONDAY.astimezone(timezone(timedelta(hours=-2))),
                     exit_at=MONDAY + timedelta(minutes=1), journal_net='0')
        report = weekly([old, crossing, next_week, local])
        self.assertEqual(old['phase'], 'technical')
        self.assertTrue(old['carryover'])
        self.assertTrue(crossing['carryover'])
        self.assertEqual(crossing['week'], week_date(2026, 12, 28))
        self.assertEqual(local['week'], week_date(2027, 1, 4))
        self.assertEqual(report[('forward', week_date(2026, 12, 28))]['carryovers'], 1)
        self.assertEqual(report[('forward', week_date(2026, 12, 28))]
                         ['carryover_known']['loss_avoided'], Fraction(1, 2))
        self.assertEqual(report[('forward', week_date(2027, 1, 4))]['cases'], 2)
        self.assertEqual(report[('forward', week_date(2027, 1, 4))]['total']['delta'],
                         Fraction(-3, 10))
        same_week_old = case(entry=datetime(2026, 12, 31, 23, tzinfo=UTC),
                             exit_at=MONDAY)
        split = weekly([same_week_old, crossing])
        self.assertEqual(set(split), {('technical', week_date(2026, 12, 28)),
                                      ('forward', week_date(2026, 12, 28))})
        self.assertEqual([group['cases'] for group in split.values()], [1, 1])

    def test_exact_utc_phase_boundary(self):
        boundary = datetime(2027, 1, 1, tzinfo=UTC)
        for entry, phase in ((boundary - timedelta(seconds=1), 'technical'),
                             (boundary, 'forward'),
                             (datetime(2027, 1, 1, 0, 30,
                                       tzinfo=timezone(timedelta(hours=1))), 'technical')):
            with self.subTest(entry=entry):
                row = case(entry=entry, exit_at=boundary + timedelta(days=1))
                self.assertEqual(row['phase'], phase)

    def test_weekly_gains_and_losses_not_netted_before_classification(self):
        loss = case(exit_at=SUNDAY + timedelta(seconds=1), journal_net='-5')
        profit = case(exit_at=SUNDAY + timedelta(seconds=1), journal_net='5')
        totals = weekly([loss, profit])[('forward', week_date(2026, 12, 28))]['total']
        self.assertEqual(totals['delta'], 0)
        self.assertEqual(totals['loss_avoided'], Fraction(1, 2))
        self.assertEqual(totals['missed_profit'], Fraction(1, 2))

    def test_invalid_inputs(self):
        for kwargs in (dict(reserved='30'), dict(requested='101'), dict(lot='0'),
                       dict(journal_notional='0'), dict(requested='NaN'),
                       dict(reserved='-1'), dict(exit_at=None),
                       dict(journal_net=None), dict(exit_at=SUNDAY),
                       dict(entry=SUNDAY.replace(tzinfo=None)),
                       dict(journal_net='Infinity')):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                case(**kwargs)


def week_date(year, month, day):
    return datetime(year, month, day, tzinfo=UTC).date()


if __name__ == '__main__':
    unittest.main()
