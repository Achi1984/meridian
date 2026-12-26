import unittest
from probe import Probe


class TestProbe(unittest.TestCase):
    def setUp(self):
        self.now = 1780000000000
        self.symbol = "SOLUSDT"
        self.data = {g: {"timestamp": self.now, field: x} for g, field, x in [
            ("trades", "FLOW", .1), ("volsurge", "SCORE", 1),
            ("movers", "PCT_5M", 1), ("liquidations", "SHORT_5M", 42)]}
        self.body = dict(exchange="binance", interval="5m", symbol=self.symbol, data=self.data)
        self.status = 200
        self.probe = Probe(self.fake, lambda: self.now)

    def fake(self, url):
        self.assertEqual(url, "https://osiristrader.com/api/v1/metrics/SOLUSDT?interval=5m")
        return self.status, self.body

    def flags(self):
        r = self.probe.sample(self.symbol)
        return r["OS01"], r["OS02"]

    def test_rules(self):
        self.assertEqual(self.flags(), (True, True))
        self.data["liquidations"]["SHORT_5M"] = 0
        self.assertEqual(self.flags(), (True, False))
        self.data["trades"]["FLOW"] = 0
        self.assertEqual(self.flags(), (False, False))

    def test_independent(self):
        del self.data["volsurge"]
        self.assertEqual(self.flags(), (None, True))

    def test_time(self):
        for age, expected in [(90000, True), (90001, None), (-1, None)]:
            self.data["trades"]["timestamp"] = self.now - age
            self.assertEqual(self.flags(), (expected, expected))

    def test_invalid(self):
        for x in [None, True, "1", float("nan"), float("inf"), 1.1]:
            self.data["trades"]["FLOW"] = x
            self.assertEqual(self.flags(), (None, None))

    def test_identity(self):
        self.body["exchange"] = "okx"
        self.assertRaises(ValueError, self.flags)
        self.assertRaises(ValueError, self.probe.sample, "../SOLUSDT")

    def test_lock(self):
        self.now = 1798761600000
        self.assertRaises(ValueError, self.flags)
        self.assertFalse(self.probe.calls)

    def test_quotas(self):
        for i in range(10):
            for j in range(10):
                self.flags()
            self.assertRaises(RuntimeError, self.flags)
            self.now += 60000
        self.assertRaises(RuntimeError, self.flags)
        self.assertEqual(len(self.probe.calls), 100)

    def test_stop(self):
        self.status = 429
        self.assertRaises(RuntimeError, self.flags)
        self.status = 200
        self.assertRaises(RuntimeError, self.flags)
        self.assertEqual(len(self.probe.calls), 1)

    def test_https_mock(self):
        from unittest.mock import Mock
        from probe import https_transport
        factory = Mock()
        conn = factory.return_value
        reply = conn.getresponse.return_value
        reply.status = 200
        reply.read.return_value = b'{}'
        send = https_transport("synthetic", factory)
        url = "https://osiristrader.com/api/v1/metrics/SOLUSDT?interval=5m"
        self.assertEqual(send(url), (200, {}))
        factory.assert_called_once_with("osiristrader.com", timeout=8)
        conn.request.assert_called_once_with("GET", "/api/v1/metrics/SOLUSDT?interval=5m",
                                             headers={"Authorization": "Bearer synthetic"})
        conn.close.assert_called_once()
        reply.status = 302
        self.assertEqual(send(url), (302, None))
        self.assertRaises(ValueError, send, "https://example.org/")
