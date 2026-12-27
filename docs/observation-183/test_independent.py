"""Independent, synthetic-only checks for the locked collector. No network or data path."""
import unittest
from copy import deepcopy

import blind

MARKER = 'SYNTHETIC_UNDISCLOSED_MARKER'


class Boundary(unittest.TestCase):
    def health(self, box):
        report = box.health()
        self.assertIs(type(report), dict)
        self.assertEqual(set(report), {'state', 'integrity', 'coverage', 'timeliness'})
        self.assertNotIn(MARKER, repr(report))
        for value in report.values():
            self.assertIsInstance(value, (str, bool))
        return report

    def test_denial_before_input_processing(self):
        class Trap:
            def __iter__(self):
                raise AssertionError("collector touched unapproved input")
            def __repr__(self):
                raise AssertionError("collector formatted unapproved input")
        with blind.simulation() as box:
            before = self.health(box)
            for args in ((), (Trap(),), (Trap(), Trap())):
                with self.assertRaises(PermissionError):
                    box.ingest(*args)
            self.assertEqual(before, self.health(box))

    def test_unrecognized_fields(self):
        with blind.simulation() as box:
            packet = deepcopy(blind.fixture()[0])
            packet['payload_extra'] = MARKER
            with self.assertRaises((ValueError, PermissionError)) as raised:
                box.append(packet)
            self.assertNotIn(MARKER, str(raised.exception))
            self.health(box)

    def test_post_seal_denial(self):
        with blind.simulation() as box:
            for record in blind.fixture():
                box.append(deepcopy(record))
            box.seal()
            before = self.health(box)
            for record in (blind.fixture()[0], blind.fixture()[-1]):
                with self.assertRaises((ValueError, PermissionError, RuntimeError)):
                    box.append(deepcopy(record))
            with self.assertRaises(PermissionError):
                box.ingest(blind.fixture())
            self.assertEqual(before, self.health(box))

    def test_isolation(self):
        with blind.simulation() as left, blind.simulation() as right:
            before = self.health(right)
            for packet in blind.fixture():
                left.append(packet)
            left.seal()
            self.assertEqual(before, self.health(right))

    def test_revision_clocks(self):
        for field in ('published', 'received'):
            with self.subTest(field=field), blind.simulation() as box:
                base = blind.fixture()[0]
                box.append(base)
                revised = dict(base, version=2, stored=base['stored'] + 100)
                revised[field] -= 200
                with self.assertRaises(ValueError):
                    box.append(revised)
                self.assertEqual(self.health(box)['integrity'], 'FAIL')

    def test_amendment_never_repairs_late_first_arrival(self):
        with blind.simulation() as box:
            samples = blind.fixture()
            first = samples[0]
            box.append(dict(first, stored=first['close'] + blind.LIMIT + 1))
            box.append(dict(first, version=2, published=first['close'] + 6000,
                            received=first['close'] + 6001, stored=first['close'] + 6002))
            for record in samples[1:]:
                box.append(record)
            self.assertEqual(self.health(box)['timeliness'], 'LATE')
            with self.assertRaises(ValueError):
                box.seal()

    def test_untrusted_record_types(self):
        for field, value in (('version', True), ('stored', float('nan')),
                             ('payload', MARKER), ('source', MARKER)):
            with self.subTest(field=field), blind.simulation() as box:
                with self.assertRaises(ValueError) as err:
                    box.append(dict(blind.fixture()[0], **{field:value}))
                self.assertNotIn(MARKER, str(err.exception))
                self.assertEqual(self.health(box)['integrity'], 'FAIL')

    def test_strict_packet_timeline(self):
        p = blind.fixture()[0]
        for field, value in (('published',p['close']-1),('received',p['published']-1),
                             ('stored',p['received']-1),('stored',blind.END+blind.DAY)):
            with self.subTest(field=field), blind.simulation() as box:
                with self.assertRaises(ValueError):
                    box.append(dict(p, **{field:value}))

    def test_sealed_journal_read_only(self):
        import sqlite3
        with blind.simulation() as box:
            for record in blind.fixture():
                box.append(record)
            box.seal()
            with self.assertRaises(sqlite3.OperationalError):
                box._db.execute('DELETE FROM journal')

if __name__ == '__main__':
    unittest.main()
