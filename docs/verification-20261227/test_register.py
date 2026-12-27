import csv
import tempfile
import unittest
from pathlib import Path
from collections import Counter
import register as reg


class Register(unittest.TestCase):
    def test_pins(self):
        content=reg.checked(reg.ROOT/'register_sources.sha256',reg.MANIFEST)
        self.assertEqual(len(content.splitlines()),63)
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'invalid'
            p.write_text(content+' ')
            with self.assertRaises(ValueError):
                reg.checked(p,reg.MANIFEST)

    def test_alias(self):
        with self.assertRaisesRegex(ValueError,'dangling duplicate'):
            reg.records({reg.M13:[],reg.REP:[{'original':'lost'}]},{})

    def test_repeat(self):
        rows=list(reg.inventory({'first':[{'a':'1','b':'2'}],'later':[{'b':'2','a':'1'}]}))
        self.assertEqual(rows[1][2],rows[0][0])

    def test_open(self):
        with (reg.ROOT/'trials.csv').open(encoding='utf8') as f:
            rows=list(csv.DictReader(f))
        self.assertEqual(len({r['id'] for r in rows}),138)
        self.assertTrue(all(r['approval']=='blocked' for r in rows))
        self.assertEqual(Counter(r['role'] for r in rows),dict(event=56,account=21,pair=8,alias=27,primary=1,diagnostic=15,rule=10))
        self.assertEqual(sum(r['verdict']=='reject' for r in rows),9)
