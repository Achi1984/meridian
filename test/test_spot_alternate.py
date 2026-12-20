import sys
import unittest
from datetime import datetime, timezone, timedelta
from pathlib import Path
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "research"))
from spot_alternate import alternate, iso, address


class AlternateTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime.now(timezone.utc)
        self.stamp = iso(self.now)
        self.token = "0x"+"1"*40
        self.pool = "0x"+"2"*40
        self.rows = [dict(id="coin", symbol="abc", _pageObservedAt=self.stamp)]
        self.registry = [dict(id="coin", platforms={"ethereum": self.token})]
        self.pair = dict(chainId="ethereum", baseToken=dict(address=self.token), pairAddress=self.pool,
                         priceUsd="1", txns={"h1":dict(buys=2, sells=1)}, liquidity={"usd":12000})
        self.trades = [dict(attributes={"block_timestamp":self.stamp, "volume_in_usd":"50",
                                        side+"_token_address": self.token, "price_"+side+"_in_usd":"1.01"})
                       for side in ("from", "to")]
        self.obs = {"coin":{"market":dict(exchange="okx", symbol="ABC-USDT", base="ABC", quote="USDT",
                                          observedAt=self.stamp, identitySource="coingecko-okex-bulk"),
                            "fiveMinute":dict(exchange="okx", symbol="ABC-USDT", endAt=self.stamp,
                                              quoteCurrency="USDT", volumeQuote=200, closeQuote=1.5)}}

    def check_marks(self, obs=None):
        client = Mock()
        client.get.side_effect = [self.registry, [self.pair], {"data":self.trades}]
        return alternate(client, self.rows, {"staleAssets":["coin"]}, obs or {})["marks"]

    def test_pool(self):
        self.assertEqual(self.check_marks()["coin"]["price"], 1.01)
        self.pair["liquidity"]["usd"] = 5
        self.assertFalse(self.check_marks())

    def test_bad_trade(self):
        t = self.trades[0]["attributes"]
        for age in (610, -60):
            t["block_timestamp"] = iso(self.now-timedelta(seconds=age))
            self.assertFalse(self.check_marks())
        t["block_timestamp"] = self.stamp
        for price in ("nan","inf","1.04","0"):
            t["price_from_in_usd"] = price
            self.assertFalse(self.check_marks())

    def test_one_way(self):
        self.trades.pop()
        self.assertFalse(self.check_marks())

    def test_conflict(self):
        self.registry.append(dict(id="other", platforms={"ethereum":self.token}))
        self.assertFalse(self.check_marks())

    def test_wrong_chain(self):
        self.pair["chainId"] = "base"
        self.assertFalse(self.check_marks())
        self.assertNotEqual(address("solana","A"*32),address("solana","a"*32))

    def test_down(self):
        self.registry = TimeoutError()
        self.assertFalse(self.check_marks())

    def test_cex(self):
        self.registry = TimeoutError()
        self.assertEqual(self.check_marks(self.obs)["coin"]["currency"], "USDT")
        self.obs["coin"]["market"]["baseCoinId"] = "other"
        self.assertFalse(self.check_marks(self.obs))

    def test_ambiguous(self):
        self.rows[0]["_ambiguousRankOrId"] = True
        self.assertFalse(self.check_marks(self.obs))

    def test_cached_contracts_only(self):
        from spot_alternate import configure_registry
        client = Mock()
        client.get.return_value = self.registry
        configure_registry(client, None)
        client.registry_hook(["coin"])
        second = Mock()
        configure_registry(second, {"contractRegistry":client.contract_cache})
        second.get.side_effect = [[self.pair], {"data":self.trades}]
        result = alternate(second, self.rows, {"staleAssets":["coin"]}, {})
        self.assertIn("coin", result["marks"])
        self.assertEqual(second.get.call_count, 2)
        second.contract_cache["at"] = iso(self.now-timedelta(days=2))
        self.assertFalse(alternate(second, self.rows, {"staleAssets":["coin"]}, {})["marks"])
