"""Read-only secondary marks. Never substitute market cap, volume or signal history."""
import math
import re
import time
from collections import defaultdict
from datetime import datetime, timezone

# Isolated adaptation of #2159 (473c3943), no hooks in the production publisher.
import json
from urllib.parse import urlencode
from urllib.request import urlopen, Request

CG = "https://api.coingecko.com/api/v3"
FRESH_SECONDS = 1800
MARKET_FRESH_SECONDS = 72 * 3600


def iso(dt):
    return dt.isoformat()


def parse(value):
    try:
        dt = datetime.fromisoformat(value)
        return dt if dt.tzinfo else None
    except (ValueError, TypeError):
        return None


class Client:
    def get(self, root, path, params=None, *, timeout=5):
        url = root + path + ("?" + urlencode(params) if params else "")
        with urlopen(Request(url, headers={"User-Agent": "Meridian-V12/1"}), timeout=timeout) as r:
            return json.loads(r.read(16_000_000))


DEX = "https://api.dexscreener.com"
GT = "https://api.geckoterminal.com/api/v2"
# CoinGecko platform -> DEX Screener, GeckoTerminal.
CHAINS = {"ethereum": ("ethereum", "eth"), "solana": ("solana", "solana"),
          "base": ("base", "base"), "binance-smart-chain": ("bsc", "bsc"),
          "arbitrum-one": ("arbitrum", "arbitrum"), "polygon-pos": ("polygon", "polygon_pos"),
          "avalanche": ("avalanche", "avax"), "optimistic-ethereum": ("optimism", "optimism")}


def address(chain, value):
    if not isinstance(value, str):
        return None
    if chain == "solana":
        return value if re.fullmatch("[1-9A-HJ-NP-Za-km-z]{32,44}", value) else None
    return value.lower() if re.fullmatch("0x[a-fA-F0-9]{40}", value) else None


def positive(value):
    try:
        n = float(value)
        return n if not isinstance(value, bool) and math.isfinite(n) and n > 0 else 0
    except (ValueError, TypeError, OverflowError):
        return 0


def recent(stamp, now, seconds):
    at = parse(stamp)
    return at is not None and 0 <= (now-at).total_seconds() <= seconds


def trade_mark(data, chain, token, pool, reference, now):
    sides = {}
    for item in data["data"]:
        t = item["attributes"]
        stamp = t.get("block_timestamp")
        if not recent(stamp, now, 600) or positive(t.get("volume_in_usd")) < 10:
            continue
        for side in ("from", "to"):
            if address(chain, t.get(side+"_token_address")) != token:
                continue
            price = positive(t.get("price_"+side+"_in_usd"))
            if not price or abs(price/reference - 1) > .03:
                continue
            if side not in sides or parse(stamp) > sides[side][0]:
                sides[side] = (parse(stamp), price)
    if len(sides) == 2:
        stamp, price = max(sides.values())
        return dict(source="geckoterminal+dexscreener", chain=chain, contract=token,
                    pool=pool, price=price, currency="USD", observedAt=iso(stamp))


def registry_snapshot(client, ranked):
    """Keep only unique network/address mappings. Never cache prices."""
    now = iso(datetime.now(timezone.utc))
    try:
        registry = client.get(CG, "/coins/list", {"include_platform": "true"}, timeout=8)
        owners = defaultdict(set)
        if not isinstance(registry, list) or not registry:
            raise ValueError()
        for coin in registry:
            for chain, raw in (coin.get("platforms") or {}).items():
                if chain in CHAINS and (key := address(chain, raw)):
                    owners[chain, key].add(coin["id"])
        contracts = [[chain, key, next(iter(ids))] for (chain, key), ids in owners.items()
                     if len(ids) == 1 and not ids.isdisjoint(ranked)]
        return {"at": now, "attempt": now, "contracts": contracts}
    except Exception as exc:
        return {"attempt": now, "error": type(exc).__name__}


def collect_marks(client, rows, stale, observations, now):
    wanted = set(stale)
    targets = {r["id"]: r for r in rows if r["id"] in wanted and not r.get("_ambiguousRankOrId")
               and recent(r.get("_pageObservedAt"), now, FRESH_SECONDS)}
    marks, reasons = {}, {i: "unverified_rank" for i in wanted}
    for ident in targets:
        obs = observations.get(ident) or {}
        m, bar = obs.get("market") or {}, obs.get("fiveMinute") or {}
        # intervals() keys verified matches by canonical ID, stripping baseCoinId.
        venue = m.get("exchange")
        sources = {"okx": ("coingecko-okex-bulk", "coingecko-okex-ticker"),
                   "binance": ("coingecko-binance-ticker",), "kucoin": ("coingecko-kucoin-ticker",)}
        base = targets[ident]["symbol"].upper()
        if (venue in ("okx", "binance", "kucoin") and m.get("quote") == "USDT"
                and m.get("baseCoinId", ident) == ident and m.get("base") == base
                and m.get("identitySource") in sources[venue]
                and m.get("symbol") == base+("USDT" if venue == "binance" else "-USDT")
                and recent(m.get("observedAt"), now, MARKET_FRESH_SECONDS)
                and bar.get("exchange") == venue and bar.get("symbol") == m.get("symbol")
                and bar.get("quoteCurrency") == "USDT" and recent(bar.get("endAt"), now, 600)
                and positive(bar.get("volumeQuote")) >= 100 and positive(bar.get("closeQuote"))):
            marks[ident] = dict(source=venue+"-5m", symbol=m["symbol"], currency="USDT",
                                price=positive(bar["closeQuote"]), observedAt=bar["endAt"])
            reasons.pop(ident)
        else:
            reasons[ident] = "registry_unavailable"
    pending = set(targets)-set(marks)
    if not pending:
        return marks, reasons
    deadline = time.monotonic()+22

    def get(root, path, params=None):
        if time.monotonic() >= deadline:
            raise TimeoutError()
        return client.get(root, path, params, timeout=5)

    cache = getattr(client, "contract_cache", None)
    if not isinstance(cache, dict):
        cache = registry_snapshot(client, targets)
        now = datetime.now(timezone.utc)
    if not recent(cache.get("at"), now, 86400):
        return marks, reasons
    owners = {(chain, key): {ident} for chain, key, ident in cache["contracts"]
              if chain in CHAINS and address(chain, key) == key and key}
    groups = defaultdict(dict)
    for ident in pending:
        reasons[ident] = "no_unique_supported_contract"
    for (chain, key), ids in owners.items():
        if len(ids) == 1 and (ident := next(iter(ids))) in pending:
            groups[chain][key] = ident
            reasons[ident] = "not_scanned"
    pools = {}
    slot = int(now.timestamp())//300
    chains = sorted(groups)
    if chains:
        offset = slot % len(chains)
        chains = chains[offset:]+chains[:offset]
    # Scan all supported networks while within the shared deadline.
    evidence = defaultdict(int)
    for chain in chains:
        dex, network = CHAINS[chain]
        keys = sorted(groups[chain])
        start = slot % len(keys)
        batch = {key: groups[chain][key] for key in (keys[start:]+keys[:start])[:30]}
        try:
            pairs = get(DEX, "/tokens/v1/"+dex+"/"+",".join(batch))
            if not isinstance(pairs, list):
                raise ValueError()
            for ident in batch.values():
                reasons[ident] = "no_matching_base_pool"
            for pair in pairs:
                key = address(chain, (pair.get("baseToken") or {}).get("address"))
                pool = address(chain, pair.get("pairAddress"))
                liquidity = positive((pair.get("liquidity") or {}).get("usd"))
                price = positive(pair.get("priceUsd"))
                tx = (pair.get("txns") or {}).get("h1") or {}
                if pair.get("chainId") != dex or key not in batch or not pool or not price:
                    continue
                ident = batch[key]
                evidence[ident] = max(evidence[ident], 1)
                if liquidity < 10000:
                    continue
                evidence[ident] = 2
                if not positive(tx.get("buys")) or not positive(tx.get("sells")):
                    continue
                if ident not in pools or liquidity > pools[ident][0]:
                    pools[ident] = (liquidity, chain, network, key, pool, price)
        except Exception:
            for ident in batch.values():
                reasons[ident] = "dex_unavailable"
    for ident, level in evidence.items():
        reasons[ident] = "liquidity_unconfirmed_or_low" if level == 1 else "no_two_way_hour"
    candidates = sorted(pools)
    for ident in candidates:
        reasons[ident] = "pending_trade_check"
    if candidates:
        start = slot % len(candidates)
        for ident in (candidates[start:]+candidates[:start])[:4]:
            liquidity, chain, network, key, pool, price = pools[ident]
            try:
                data = get(GT, "/networks/"+network+"/pools/"+pool+"/trades")
                mark = trade_mark(data, chain, key, pool, price, datetime.now(timezone.utc))
                if mark:
                    marks[ident] = dict(mark, liquidityUsd=liquidity)
                    reasons.pop(ident)
                else:
                    reasons[ident] = "no_confirmed_two_way_trades"
            except Exception:
                reasons[ident] = "trades_unavailable"
    return marks, reasons


def diagnose(snapshot):
    rows = [dict(a, _pageObservedAt=a.get('rankObservedAt')) for a in snapshot['assets']]
    obs = {a['id']: a.get('intervals') for a in rows}
    stale = [a['id'] for a in rows if a.get('fresh') is False]
    marks, unresolved = collect_marks(Client(), rows, stale, obs, datetime.now(timezone.utc))
    return dict(marks=marks, unresolved=unresolved)

