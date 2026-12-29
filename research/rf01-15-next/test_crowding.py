import unittest
from receipts import create_receipt
from crowding import screen

DEC='2026-06-01T12:00:00Z'
BASE=dict(asset_id='SYNTH',venue='OKX',instrument='SYNTH-USDT-SWAP',token_unit='SYNTH')
def row(kind,**payload):
    return create_receipt(kind=kind,event_at=DEC,published_at=DEC,known_at=DEC,source_uri='https://example.invalid/synthetic',source_sha256='0'*64,locator='synthetic only',payload={**BASE,**payload})
def fixture(rate=.0003,end_price=99,**fund):
    f=dict(rate=rate,rate_unit="FRACTION",actual_settlement=True,latest_confirmed=True,schedule_complete=True,previous_settlement_at='2026-06-01T00:00:00Z',settlement_at='2026-06-01T08:00:00Z',next_scheduled_at='2026-06-01T16:00:00Z');f.update(fund)
    return dict(funding=row('FUNDING',**f),oi=row('OI',window_start='2026-05-31T12:00:00Z',window_end=DEC,start_oi=100,end_oi=101,oi_unit='CONTRACT',start_oi_unit='CONTRACT',end_oi_unit='CONTRACT'),market=row('MARKET',quote='USDT',window_start='2026-06-01T08:00:00Z',window_end=DEC,start_price=100,end_price=end_price),identity=row('IDENTITY',status='TRADING',instrument_type='LINEAR_PERP',quote='USDT',listed_at='2026-01-01T00:00:00Z'),synthetic_only=True)
class Crowding(unittest.TestCase):
    def test_symmetric_inclusive_boundary(self):
        self.assertEqual(screen(DEC,**fixture())['direction'],'SHORT')
        self.assertEqual(screen(DEC,**fixture(-.0003,101))['direction'],'LONG')
        self.assertEqual(screen(DEC,**fixture(.0002999))['direction'],'FLAT')
    def test_actual_variable_interval(self):
        f=fixture(.00015,previous_settlement_at='2026-06-01T04:00:00Z')
        self.assertEqual(screen(DEC,**f)['direction'],'SHORT')
    def test_missing_stale_or_future_settlement(self):
        for change in (dict(actual_settlement=False),dict(rate_unit="PERCENT"),dict(schedule_complete=False),dict(next_scheduled_at=DEC),dict(settlement_at='2026-06-01T13:00:00Z'),dict(next_scheduled_at='2027-01-01T00:00:00Z')):
            self.assertEqual(screen(DEC,**fixture(**change))['verdict'],'UNAVAILABLE')
    def test_wrong_identity_and_oi_units(self):
        f=fixture();f['oi']=row('OI',venue='BINANCE');self.assertEqual(screen(DEC,**f)['verdict'],'UNAVAILABLE')
        f=fixture();f['oi']=row('OI',window_start='2026-05-31T12:00:00Z',window_end=DEC,start_oi=100,end_oi=101,oi_unit='CONTRACT',start_oi_unit='CONTRACT',end_oi_unit='USDT');self.assertEqual(screen(DEC,**f)['verdict'],'UNAVAILABLE')
    def test_listing_and_terminal_guard(self):
        f=fixture();f["identity"]=row("IDENTITY",status="TRADING",instrument_type="LINEAR_PERP",quote="USDT",listed_at=DEC);self.assertEqual(screen(DEC,**f)["verdict"],"UNAVAILABLE")
        self.assertEqual(screen("2026-12-31T12:00:00Z",**fixture())["verdict"],"UNAVAILABLE")
    def test_no_trade_or_2027(self):
        f=fixture();self.assertFalse(screen(DEC,**f)['execution_authorized']);self.assertFalse(screen(DEC,**f)['actual_pnl_available']);f['synthetic_only']=False;self.assertEqual(screen(DEC,**f)['verdict'],'UNAVAILABLE');self.assertEqual(screen('2027-01-01T00:00:00Z',**fixture())['verdict'],'UNAVAILABLE')
