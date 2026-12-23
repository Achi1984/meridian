import unittest
from quality import incomplete, listing_status

class Quality(unittest.TestCase):
    def test_missing_legacy_with_known_initial_balance(self):
        for state in ('missing','invalid','stale'):
            self.assertTrue(incomplete(dict(role='legacy',health=state,initial_usdt=1000)))

    def test_covered_zero_is_valid(self):
        row=dict(role='legacy',health='stale',initial_usdt=1000,observed_ms=2,start_ms=1,
                 source_blob_sha='abc',covered_closed=0,covered_realized_usdt=None,path='a')
        self.assertFalse(incomplete(row))
        del row['covered_closed']
        self.assertTrue(incomplete(row))

    def test_unsettled_flags(self):
        for extra in ({'fundingPending':2,'invalid':0},{'fundingPending':0,'invalid':1},{}):
            label, note=listing_status(dict(listings=3,**extra))
            self.assertEqual(label,'vorläufig')
            self.assertIn('Funding ausstehend',note)
            self.assertIn('ungeklärte Listings',note)

    def test_no_listings_distinct(self):
        self.assertEqual(listing_status(dict(listings=0,fundingPending=0,invalid=0))[0],'keine Listings')
        self.assertEqual(listing_status(dict(listings=2,fundingPending=0,invalid=0))[0],'ausgewertet')
