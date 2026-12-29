from dataclasses import replace
import unittest
from rolling import *

NOW="2027-01-15T12:00:00Z"
A="2027-01-01T00:00:00Z"
B="2027-02-01T00:00:00Z"
REG=Registration("RF02","rf02-v2","unlock",A,B,"2021-01-01T00:00:00Z",
                 "2026-12-29T00:00:00Z",86400,"a"*40,"b"*64,"c"*64,"d"*64)
REC=FreezeReceipt(digest(REG),"2026-12-29T05:30:00Z","verified-receipt-fixture")
ROWS=("2027-01-02T00:00:00Z","2027-01-01T23:59:00Z","2027-01-02T12:00:00Z","2027-01-02T12:01:00Z")
JAN_DONE=RegisteredVersion(REG,REC,"FAIL","e"*64,"2027-02-02T00:00:00Z")
REL=Release("unlock",A,B,"2027-02-02T00:00:00Z","2027-02-02T01:00:00Z","FAIL","e"*64,"f"*64,"verified-release-fixture",cohort_digest([JAN_DONE]))
MARCH=replace(REG,test_start="2027-03-01T00:00:00Z",test_end="2027-04-01T00:00:00Z",training_cutoff="2027-02-10T00:00:00Z",version="rf02-v3")
MREC=FreezeReceipt(digest(MARCH),"2027-02-10T01:00:00Z","verified-receipt-fixture")
MNOW="2027-03-10T00:00:00Z"
def ledger(now=NOW, protections=(), releases=(), versions=None, exposures=()):
    if versions is None:
        versions=[JAN_DONE if releases else RegisteredVersion(REG,REC)]
        if utc(now)>=utc(MREC.published_at): versions.append(RegisteredVersion(MARCH,MREC))
    return Registry(now,tuple(protections),tuple(releases),tuple(versions),tuple(exposures),"verified-ledger-fixture")

class RollingTests(unittest.TestCase):
    def test_calendar(self):
        self.assertEqual(next_month(utc("2028-02-01T00:00:00Z")),utc("2028-03-01T00:00:00Z"))
        self.assertEqual(next_month(utc("2027-12-01T00:00:00Z")),utc("2028-01-01T00:00:00Z"))
    def test_cutover(self):
        self.assertTrue(registration_valid(REG,REC,"2026-12-31T23:59:59Z"))
        pre="2026-12-31T23:59:59Z"
        self.assertFalse(development_allowed(REG,REC,ledger(pre),pre,"2026-12-20T12:00:00Z","2026-12-20T11:00:00Z","2026-12-21T11:00:00Z","2026-12-21T11:00:00Z"))
        self.assertFalse(evaluation_allowed(REG,REC,ledger(pre),pre,*ROWS))
        self.assertTrue(registration_valid(REG,REC,A))
        self.assertTrue(registration_valid(REG,REC,NOW))
    def test_midnight_and_bad_receipt(self):
        self.assertFalse(registration_valid(REG,replace(REC,published_at=A),NOW))
        self.assertFalse(registration_valid(REG,replace(REC,published_at="2027-01-02T00:00:00Z"),NOW))
        self.assertFalse(registration_valid(REG,replace(REC,registration_sha256="0"*64),NOW))
        self.assertFalse(registration_valid(replace(REG,version="changed"),REC,NOW))
    def test_frozen_candidate(self):
        for id in ["M19.183","m19-183-copy","M19183"]:
            r=replace(REG,candidate=id)
            self.assertFalse(registration_valid(r,replace(REC,registration_sha256=digest(r)),NOW))
    def test_purge(self):
        r=replace(REG,training_cutoff="2026-12-31T12:00:00Z")
        self.assertFalse(registration_valid(r,FreezeReceipt(digest(r),"2026-12-31T13:00:00Z","fixture"),NOW))
    def test_month_alignment(self):
        for change in (dict(test_start="2027-01-01T00:01:00Z"),dict(test_end="2027-01-31T23:59:59Z"),dict(max_horizon_seconds=True),dict(code_commit="x")):
            r=replace(REG,**change)
            self.assertFalse(registration_valid(r,replace(REC,registration_sha256=digest(r)),NOW))
    def test_evaluator_positive(self):
        self.assertTrue(evaluation_allowed(REG,REC,ledger(),NOW,*ROWS))
    def test_clock_and_label(self):
        d,k,o,ok=ROWS
        self.assertFalse(evaluation_allowed(REG,REC,ledger(),NOW,d,"2027-01-02T00:01:00Z",o,ok))
        self.assertFalse(evaluation_allowed(REG,REC,ledger(),NOW,d,k,o,"2027-01-16T00:00:00Z"))
        self.assertFalse(evaluation_allowed(REG,REC,ledger(),NOW,d,k,"2027-01-04T00:00:00Z","2027-01-04T00:00:00Z"))
        self.assertFalse(evaluation_allowed(REG,REC,ledger(),NOW,"2026-12-31T23:59:59Z",k,o,ok))
    def test_window_end_and_max_horizon(self):
        now="2027-02-03T00:00:00Z"
        self.assertFalse(evaluation_allowed(REG,REC,ledger(now),now,"2027-01-31T00:00:00Z","2027-01-30T23:00:00Z",B,B))
        self.assertFalse(evaluation_allowed(REG,REC,ledger(now),now,"2027-01-31T12:00:00Z","2027-01-31T11:00:00Z","2027-01-31T13:00:00Z","2027-01-31T14:00:00Z"))
    def test_training_before_cutover(self):
        self.assertTrue(development_allowed(REG,REC,ledger(),NOW,"2026-12-20T12:00:00Z","2026-12-20T11:00:00Z","2026-12-21T11:00:00Z","2026-12-21T11:00:00Z"))
        self.assertFalse(development_allowed(REG,REC,ledger(),NOW,*ROWS))
    def test_jan_released_only_for_later_version(self):
        self.assertTrue(development_allowed(MARCH,MREC,ledger(MNOW,releases=[REL]),MNOW,*ROWS))
        self.assertFalse(development_allowed(MARCH,MREC,ledger(MNOW),MNOW,*ROWS))
        self.assertFalse(development_allowed(REG,REC,ledger(MNOW,releases=[REL]),MNOW,*ROWS))
    def test_no_independent_reuse(self):
        self.assertFalse(evaluation_allowed(REG,REC,ledger(MNOW,releases=[REL]),MNOW,*ROWS))
    def test_unfinalized_and_duplicate_release(self):
        for releases in ([replace(REL,released_at=A)],[replace(REL,finalized_at="2027-03-01T00:00:00Z")],[REL,REL],[replace(REL,outcome="PENDING")],[replace(REL,report_sha256="")]):
            self.assertFalse(development_allowed(MARCH,MREC,ledger(MNOW,releases=releases),MNOW,*ROWS))
    def test_wrong_scope_and_overlap(self):
        self.assertFalse(development_allowed(MARCH,MREC,ledger(MNOW,releases=[replace(REL,scope="other")]),MNOW,*ROWS))
        kept=Protection("unlock",A,"2027-07-01T00:00:00Z","legacy frozen cohort")
        self.assertFalse(development_allowed(MARCH,MREC,ledger(MNOW,[kept],[REL]),MNOW,*ROWS))
        self.assertFalse(evaluation_allowed(REG,REC,ledger(NOW,[kept]),NOW,*ROWS))
    def test_other_scope_not_global_lock(self):
        p=Protection("funding-carry",A,"2027-07-01T00:00:00Z","prior cohort")
        self.assertTrue(evaluation_allowed(REG,REC,ledger(NOW,[p]),NOW,*ROWS))
        self.assertTrue(development_allowed(MARCH,MREC,ledger(MNOW,[p],[REL]),MNOW,*ROWS))
        self.assertFalse(evaluation_allowed(REG,REC,ledger(NOW,[replace(p,scope="*")]),NOW,*ROWS))
    def test_nonfinal_available_or_during_unreleased_month(self):
        d,k,o,ok=ROWS
        self.assertFalse(development_allowed(MARCH,MREC,ledger(MNOW,releases=[REL]),MNOW,d,k,o,"2027-02-03T00:00:00Z"))
    def test_missing_stale_registry_and_timezone(self):
        self.assertFalse(evaluation_allowed(REG,REC,None,NOW,*ROWS))
        self.assertFalse(evaluation_allowed(REG,REC,ledger(A),NOW,*ROWS))
        self.assertFalse(evaluation_allowed(REG,REC,ledger(),NOW,ROWS[0].removesuffix("Z"),*ROWS[1:]))
        self.assertFalse(evaluation_allowed(REG,REC,ledger(),NOW,"2027-01-02T01:00:00+01:00",*ROWS[1:]))
    def test_protected_warmup_and_exposure(self):
        p=Protection("unlock","2026-12-29T00:00:00Z","2026-12-31T23:59:30Z","legacy warmup")
        d,k,o,ok=ROWS
        self.assertFalse(evaluation_allowed(REG,REC,ledger(NOW,[p]),NOW,d,"2026-12-30T12:00:00Z",o,ok))
        leak=Exposure("unlock",A,B,"2027-01-03T00:00:00Z","leak-fixture")
        self.assertFalse(evaluation_allowed(REG,REC,ledger(NOW,exposures=[leak]),NOW,*ROWS))
    def test_protection_clearance_and_observed_release(self):
        p=Protection("unlock",A,B,"legacy")
        self.assertFalse(development_allowed(MARCH,MREC,ledger(MNOW,[replace(p,cleared=True)],[REL]),MNOW,*ROWS))
        cleared=replace(p,cleared=True,clearance_ref="verified-clearance-fixture",cleared_at="2027-02-02T00:00:00Z")
        self.assertTrue(development_allowed(MARCH,MREC,ledger(MNOW,[cleared],[REL]),MNOW,*ROWS))
        late=replace(cleared,cleared_at="2027-02-25T00:00:00Z")
        self.assertFalse(development_allowed(MARCH,MREC,ledger(MNOW,[late],[REL]),MNOW,*ROWS))
        before=Protection("unlock","2026-12-01T00:00:00Z","2026-12-25T00:00:00Z","prior",True,"clear","2027-01-15T00:00:00Z")
        self.assertFalse(development_allowed(REG,REC,ledger(NOW,[before]),NOW,"2026-12-20T12:00:00Z","2026-12-20T11:00:00Z","2026-12-21T11:00:00Z","2026-12-21T11:00:00Z"))
        exposed=Exposure("unlock",A,B,"2027-01-03T00:00:00Z","exposure-fixture")
        self.assertFalse(development_allowed(MARCH,MREC,ledger(MNOW,releases=[REL],exposures=[exposed]),MNOW,*ROWS))
        observed=replace(REL,outcome="OBSERVED_ONLY")
        self.assertTrue(development_allowed(MARCH,MREC,ledger(MNOW,releases=[observed],exposures=[exposed]),MNOW,*ROWS))
    def test_registration_registry_exact(self):
        self.assertFalse(evaluation_allowed(REG,REC,ledger(NOW,versions=[]),NOW,*ROWS))
        clone=replace(REG,test_end="2027-03-01T00:00:00Z")
        bad=RegisteredVersion(clone,replace(REC,registration_sha256=digest(clone)))
        self.assertFalse(evaluation_allowed(REG,REC,ledger(NOW,versions=[RegisteredVersion(REG,REC),bad]),NOW,*ROWS))
        self.assertTrue(registration_valid(clone,bad.receipt,NOW)) # preregistered multiple whole months supported
    def test_release_binds_all_cohort_members(self):
        second=replace(REG,candidate="RF05")
        second_rec=replace(REC,registration_sha256=digest(second))
        open_second=RegisteredVersion(second,second_rec)
        self.assertFalse(development_allowed(MARCH,MREC,ledger(MNOW,releases=[REL],versions=[JAN_DONE,open_second,RegisteredVersion(MARCH,MREC)]),MNOW,*ROWS))
        self.assertFalse(development_allowed(MARCH,MREC,ledger(MNOW,releases=[replace(REL,cohort_sha256="0"*64)]),MNOW,*ROWS))
        self.assertFalse(evaluation_allowed(REG,REC,ledger(MNOW,versions=[JAN_DONE]),MNOW,*ROWS))
    def test_missing_source_hash(self):
        r=replace(REG,training_manifest_sha256="")
        self.assertFalse(registration_valid(r,replace(REC,registration_sha256=digest(r)),NOW))

if __name__=="__main__":unittest.main()
