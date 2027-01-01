import unittest
from unittest.mock import patch
from io import BytesIO
from zipfile import ZipFile
from hashlib import sha256
import prints as p


class Tape(unittest.TestCase):
    def test_times_and_flags(self):
        rows=[['id','price','qty','quote_qty','time','is_buyer_maker'],
              [1,9,1,9,p.START+1000,'true'],
              [2,8,2,16,(p.START+p.BAR-1)*1000,'False'],
              [3,7,1,7,p.START+p.BAR,'False']]
        self.assertEqual(p._parse(rows,0,[0]),{0:[(1000,9.,True),(899999,8.,False)]})
        for row in [[4,7,1,7,p.START,'false'],[5,7,1,7,p.START+96*p.BAR,'true']]:
            with self.assertRaises(ValueError):
                p._parse(rows+[row],0,[0])
        for price,maker in [('NaN','false'),(0,'false'),(8,'?')]:
            with self.assertRaises(ValueError):
                p._parse([[1,price,1,7,p.START,maker]],0,[0])

    def test_digest(self):
        buf=BytesIO()
        with ZipFile(buf,'w') as archive:
            archive.writestr('a.csv',f'1,3,7,21,{p.START},true\n')
        raw=buf.getvalue()
        with patch.object(p,'_read',side_effect=[b'wrong',raw]):
            self.assertEqual(p._load((0,[0]))[-1],'SHA-256 mismatch')
        with patch.object(p,'_read',side_effect=[sha256(raw).hexdigest().encode(),raw]):
            self.assertEqual(p._load((0,[0]))[2],{0:[(0,3.,True)]})
