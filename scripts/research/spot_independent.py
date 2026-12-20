"""Independent observations. Never insert into the ranked market or trade feed."""
from collections import Counter, defaultdict
from datetime import datetime, timezone

from spot_alternate import address, positive, recent
from spot_discovery import FRESH_SECONDS, iso

PAPRIKA = "https://api.coinpaprika.com"
LLAMA = "https://api.llama.fi"
NETWORKS = {"ethereum": "ethereum", "bsc": "binance-smart-chain", "base": "base",
            "arbitrum": "arbitrum-one", "avax": "avalanche", "solana": "solana",
            "polygon": "polygon-pos", "optimism": "optimistic-ethereum"}


def label(row, key):
    value = row.get(key)
    return value.strip().casefold() if isinstance(value, str) else ""


def contract_catalog(client, rows, now):
    """Match explicit provider IDs and symbols. Reject conflicting contracts."""
    data = client.get(LLAMA, "/protocols", timeout=6)
    if not isinstance(data, list) or not data:
        raise ValueError("invalid catalog")
    targets = {r["id"]: label(r, "symbol") for r in rows if not r.get("_ambiguousRankOrId")}
    owners, addresses = defaultdict(set), defaultdict(set)
    matched = set()
    for item in data:
        if not isinstance(item, dict):
            continue
        raw, ident = item.get("address"), item.get("gecko_id")
        if not isinstance(raw, str):
            continue
        prefix, sep, token = raw.partition(":")
        if not sep:
            if label(item, "chain") != "ethereum":
                continue
            prefix, token = "ethereum", raw
        chain = NETWORKS.get(prefix.lower())
        key = address(chain, token) if chain else None
        if not key:
            continue
        ident = ident if isinstance(ident, str) and ident else None
        owners[chain, key].add(ident)
        addresses[chain, ident].add(key)
        if targets.get(ident) and targets[ident] == label(item, "symbol"):
            matched.add((chain, key, ident))
    contracts = [list(t) for t in sorted(matched)
                 if len(owners[t[:2]]) == 1 and len(addresses[t[0], t[2]]) == 1]
    return {"at": iso(now), "contracts": contracts}


def reference(client, rows, stale):
    """One bulk request. Even exact name + symbol is a reference, never proof."""
    try:
        data = client.get(PAPRIKA, "/v1/tickers", timeout=6)
        if not isinstance(data, list) or not data:
            raise ValueError("empty tickers")
        now = datetime.now(timezone.utc)
        data = [d for d in data if isinstance(d, dict)]
        ranks = Counter(d["rank"] for d in data if type(d.get("rank")) is int)
        ids = Counter(label(d, "id") for d in data)
        source = Counter(label(r, "symbol") for r in rows)
        symbols = Counter(label(d, "symbol") for d in data)
        available = {}
        top = set()
        for d in data:
            key, symbol, name = (label(d, k) for k in ("id", "symbol", "name"))
            rank = d.get("rank")
            if (not key or not symbol or not name or ids[key] != 1
                    or type(rank) is not int or rank < 1 or ranks[rank] != 1
                    or not recent(d.get("last_updated"), now, FRESH_SECONDS)):
                continue
            quotes = d.get("quotes")
            usd = quotes.get("USD") if isinstance(quotes, dict) else None
            if not isinstance(usd, dict):
                continue
            price, volume = positive(usd.get("price")), positive(usd.get("volume_24h"))
            if not price or not volume or not positive(usd.get("market_cap")):
                continue
            if rank <= 1000:
                top.add(rank)
            if symbols[symbol] == source[symbol] == 1:
                available[symbol, name] = dict(id=key, rank=rank, priceUsd=price,
                                               volume24hUsd=volume, observedAt=d["last_updated"])
        wanted = set(stale)
        candidates, overlap = {}, 0
        for row in rows:
            ref = available.get((label(row, "symbol"), label(row, "name")))
            if (not ref or row.get("_ambiguousRankOrId")
                    or not recent(row.get("_pageObservedAt"), now, FRESH_SECONDS)):
                continue
            overlap += 1
            if row["id"] in wanted:
                candidates[row["id"]] = ref
        return dict(mode="reference_only", checkedAt=iso(now), freshTop1000=len(top),
                    matchedByNameAndSymbol=overlap, staleMatches=candidates)
    except Exception as exc:
        return dict(mode="reference_only", error=type(exc).__name__)
