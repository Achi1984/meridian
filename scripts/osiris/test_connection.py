from unittest import TestCase
from unittest.mock import Mock
from check_connection import check


class ConnectionTest(TestCase):
    def test_no_request(self):
        factory = Mock()
        self.assertEqual(check(None, factory), "KEY_MISSING_OR_INVALID")
        self.assertEqual(check("osk_fake", factory, lambda: 1798761600000), "TIME_LOCKED")
        factory.assert_not_called()

    def test_redaction(self):
        for status, expected in [(401, "AUTH_FAILED"), (403, "ACCESS_DENIED"),
                                 (429, "RATE_LIMITED"), (302, "HTTP_ERROR")]:
            send = Mock(return_value=(status, "osk_fake"))
            self.assertEqual(check("osk_fake", lambda k: send, lambda: 1780000000000), expected)
            send.assert_called_once()
        send = Mock(side_effect=ValueError("osk_fake"))
        self.assertEqual(check("osk_fake", lambda k: send, lambda: 1780000000000),
                         "REQUEST_OR_JSON_ERROR")

    def test_coverage(self):
        now = 1780000000000
        data = dict(trades=dict(FLOW=0, timestamp=now), volsurge=dict(SCORE=1, timestamp=now))
        payload = dict(data=data, exchange="binance", interval="5m", symbol="BTCUSDT")
        send = Mock(return_value=(200, payload))
        self.assertEqual(check("osk_fake", lambda k: send, lambda: now),
                         "HTTP_200 OS01_READY OS02_INCOMPLETE")
        data.update(movers=dict(PCT_5M=0, timestamp=now),
                    liquidations=dict(SHORT_5M=0, timestamp=now))
        self.assertEqual(check("osk_fake", lambda k: send, lambda: now),
                         "HTTP_200 OS01_READY OS02_READY")
