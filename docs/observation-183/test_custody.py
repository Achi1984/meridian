import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import custody as c
from availability import eligible, START, HOUR


class Separation(unittest.TestCase):
    def setUp(self):
        folder=tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root=Path(folder.name)
        with c._session(self.root,None,"custodian") as request:
            self.digest=request("seal")
            self.assertEqual(len(self.digest),32)
            with self.assertRaises(PermissionError):request("seal")

    def test_denials(self):
        for role in ["reviewer_a","reviewer_b","developer","bot","unlisted","monitor"]:
            with self.subTest(role=role), c._session(self.root,self.digest,role) as req:
                for cmd in ["read","export","restore","seal","order","activate","alter","dump","custodian"]:
                    with self.assertRaises(PermissionError):req(cmd)
                if role!="monitor":
                    with self.assertRaises(PermissionError):req("health")
                else:
                    self.assertEqual(req("health"),c.blind.encode(c.OK))

    def test_restore(self):
        self.assertEqual(c.monitor(self.root,self.digest),c.OK)
        (self.root/'primary').unlink()
        self.assertEqual(c.monitor(self.root,self.digest),c.FAIL)
        with c._session(self.root,self.digest,"custodian") as req:
            self.assertEqual(req("restore"),b"RESTORED")
            with self.assertRaises(PermissionError):req("restore")
        self.assertEqual(c.monitor(self.root,self.digest),c.OK)

    def test_modified_backup(self):
        (self.root/'primary').unlink()
        backup=self.root/'backup'
        backup.chmod(0o600)
        backup.write_bytes(b'wrong')
        with c._session(self.root,self.digest,'custodian') as req:
            with self.assertRaises(PermissionError):req("restore")
        self.assertFalse((self.root/'primary').exists())

    def test_hardlink(self):
        p=self.root/'primary'
        p.unlink()
        os.link(self.root/'backup',p)
        self.assertEqual(c.monitor(self.root,self.digest),c.FAIL)

    def test_writable(self):
        (self.root/'backup').chmod(0o600)
        self.assertEqual(c.monitor(self.root,self.digest),c.FAIL)

    def test_substitute_all(self):
        for path in self.root.iterdir():
            path.chmod(0o600)
            path.write_bytes(b'changed')
            path.chmod(0o400)
        self.assertEqual(c.monitor(self.root,c.hashlib.sha256(b'changed').digest()),c.FAIL)

    def test_missing_receipt(self):
        for missing in [None,bytes(32)]:
            self.assertEqual(c.monitor(self.root,missing),c.FAIL)

    def test_symlink(self):
        p=self.root/'primary'
        p.unlink()
        p.symlink_to(self.root/'backup')
        self.assertEqual(c.monitor(self.root,self.digest),c.FAIL)
        with c._session(self.root,self.digest,'custodian') as req:
            with self.assertRaises(PermissionError):req("restore")

    def test_fail_closed(self):
        with patch.object(c,'_session',side_effect=TimeoutError):
            self.assertEqual(c.monitor(self.root,self.digest),c.FAIL)


class Availability(unittest.TestCase):
    t=START+6*HOUR
    def permit(self,kind,**args):
        defaults=dict(event=self.t,published=self.t+1,received=self.t+2,
                      stored=self.t+3,as_of=self.t+4,final=True,primary=True)
        return eligible(kind,**(defaults|args))

    def test_auction(self):
        for kind in ('opening_auction','closing_auction'):
            self.assertTrue(self.permit(kind))
            for bad in [dict(primary=False),dict(final=False),dict(published=None),
                        dict(as_of=self.t+2),dict(published=self.t+3)]:
                self.assertFalse(self.permit(kind,**bad))

    def test_no_backdating(self):
        self.assertFalse(self.permit('cash',event=self.t+10))
        self.assertTrue(self.permit('cash',event=self.t+10,as_of=self.t+10))
        self.assertFalse(self.permit('cash',stored=self.t+1000))
        self.assertFalse(self.permit('ex_date'))

    def test_fx(self):
        self.assertTrue(self.permit('fx_hour',as_of=self.t+HOUR))
        self.assertFalse(self.permit('fx_hour',as_of=self.t+HOUR+1))
        self.assertFalse(self.permit('fx_hour',final=False))
        self.assertFalse(self.permit('fx_hour',event=self.t-1))

    def test_wrong_clock(self):
        for bad in (True,START-1,START+25*HOUR):
            with self.assertRaises(ValueError):self.permit('cash',received=bad)
