import csv
import unittest
from pathlib import Path


def rows(name):
    with Path(__file__).with_name(name+'.csv').open(newline='') as stream:
        return list(csv.DictReader(stream))


class Coverage(unittest.TestCase):
    def test_inventory(self):
        catalog = rows('catalog')
        self.assertEqual(len(catalog), 3024)
        ids = {int(r['number']) for r in catalog}
        self.assertEqual(ids, set(range(1,3030)) - {668,1007,1056,1058,1060})

    def test_fingerprints(self):
        source = rows('map_sources')
        self.assertEqual(len(source),870)
        catalog = {r['number']:r['body_sha256'] for r in rows('catalog')}
        for row in source:
            self.assertEqual(row['body_sha256'],catalog[row['number']])

    def test_open(self):
        scopes = rows('map')
        self.assertEqual(len(scopes),1643)
        self.assertEqual(len(rows('unresolved')),38)
        self.assertEqual([r for r in scopes if r['resolution'] != 'work_package'],rows('unresolved'))
