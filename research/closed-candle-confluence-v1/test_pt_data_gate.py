import unittest
from copy import deepcopy
from closed_candle_confluence import DAY_MS, CUTOFF_MS
from pt_data_gate import preflight, INSTRUMENTS


def fixture():
    h='a'*64
    return {'venue':'fixture','start_ms':CUTOFF_MS-4*DAY_MS,'end_ms':CUTOFF_MS-3*DAY_MS,'as_of_ms':CUTOFF_MS-2*DAY_MS,
            'source_commit':'b'*40,'protocol_sha256':h,'source_review_receipt_sha256':h,
            'series':[{'instrument':s,'warmup_bars':300,'final_bars':96,'final_receipts':96,'gap_bars':0,
                       'bos_opportunities':3,'eligible_quotes':3,'funding_receipts':3,'fee_receipts':3,
                       'ohlcv_sha256':h,'receipt_sha256':h,'quote_sha256':h,'funding_sha256':h,'fee_sha256':h}
                      for s in sorted(INSTRUMENTS)]}


class GateTests(unittest.TestCase):
    def test_complete_metadata_never_authorizes(self):
        r=preflight(fixture())
        self.assertEqual(r['status'],'METADATA_COMPLETE_UNVERIFIED')
        self.assertFalse(r['historical_run_authorized']);self.assertFalse(r['execution_authorized'])
        self.assertEqual(r['expected_final_bars_per_series'],96)

    def test_missing_instrument_and_duplicate(self):
        f=fixture();f['series'].pop()
        self.assertIn('six_instrument_scope_incomplete',preflight(f)['errors'])
        f['series'].append(f['series'][0])
        self.assertEqual(preflight(f)['status'],'BLOCKED_INCOMPLETE_METADATA')

    def test_missing_receipts_and_unpaired(self):
        for k,v in [('final_receipts',95),('gap_bars',1),('eligible_quotes',2),('funding_receipts',0),('fee_receipts',2),('warmup_bars',249),('bos_opportunities',97)]:
            f=fixture();f['series'][0][k]=v
            self.assertEqual(preflight(f)['status'],'BLOCKED_INCOMPLETE_METADATA')

    def test_protected_dates_and_wrong_alignment(self):
        for k,v in [('as_of_ms',CUTOFF_MS),('as_of_ms',CUTOFF_MS-3*DAY_MS),('end_ms',CUTOFF_MS),('start_ms',CUTOFF_MS-4*DAY_MS+1)]:
            f=fixture();f[k]=v
            self.assertIn('window_invalid_or_protected',preflight(f)['errors'])

    def test_review_and_digests_required(self):
        for k in ['source_commit','protocol_sha256','source_review_receipt_sha256']:
            f=fixture();f.pop(k)
            self.assertEqual(preflight(f)['status'],'BLOCKED_INCOMPLETE_METADATA')
        f=fixture();f['series'][0]['receipt_sha256']='bad'
        self.assertEqual(preflight(f)['status'],'BLOCKED_INCOMPLETE_METADATA')

    def test_invalid_types_do_not_authorize(self):
        for value in (None,[],{'series':None},fixture()):
            if isinstance(value,dict) and value.get('series'):
                value=deepcopy(value);value['series'][0]['instrument']=[]
            self.assertFalse(preflight(value)['historical_run_authorized'])
            self.assertEqual(preflight(value)['status'],'BLOCKED_INCOMPLETE_METADATA')


if __name__=='__main__': unittest.main()
