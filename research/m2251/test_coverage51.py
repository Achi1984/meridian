import unittest
from coverage51 import classify


class Coverage(unittest.TestCase):
    def row(self,date='',fee='',funding=''):
        return {'Gruppe':'07 BTC Carry','Datenstand UTC':date,
                'Kosten laut Quelle':fee,'Funding laut Quelle':funding}

    def test_missing_is_not_zero(self):
        self.assertEqual(classify(self.row()),'neither')
        self.assertEqual(classify(self.row(fee='0',funding='0,0')),'both')

    def test_cutoff_vienna(self):
        with self.assertRaises(ValueError):
            classify(self.row('2026-12-31T23:00:00Z'))
