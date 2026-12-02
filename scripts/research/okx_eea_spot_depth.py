"""Public OKX EEA SPOT depth rehearsal. No authentication, order or wallet operations."""
import argparse
import json
import re
import time
from fractions import Fraction
from urllib.parse import urlencode
from urllib.error import HTTPError
from urllib.request import Request, urlopen

HOST = "https://eea.okx.com/api/v5/"
COINGECKO = "https://api.coingecko.com/api/v3"
NUMBER = re.compile(r"[0-9]{1,36}(?:\.[0-9]{1,36})?")
INSTRUMENT = re.compile(r"[A-Z0-9]{1,24}-[A-Z0-9]{1,24}")


class Unavailable(ValueError):
    """Stable public-data failure reason."""


def number(value, zero=False):
    if not isinstance(value, str) or not NUMBER.fullmatch(value):
        raise Unavailable("invalid_decimal")
    result = Fraction(value)
    if not zero and not result:
        raise Unavailable("invalid_decimal")
    return result


def display(value):
    """Exact decimal representation of sums/products of decimal amounts."""
    numerator, denominator = value.as_integer_ratio()
    whole, remainder = divmod(numerator, denominator)
    digits = []
    while remainder:
        digit, remainder = divmod(remainder * 10, denominator)
        digits.append(str(digit))
    return str(whole) + ("." + "".join(digits) if digits else "")


def levels(rows, side, tick, lot):
    if not isinstance(rows, list) or not rows:
        raise Unavailable("missing_" + side)
    output = []
    for row in rows:
        if not isinstance(row, list) or len(row) < 2:
            raise Unavailable("malformed_level")
        price, size = map(number, row[:2])
        if price % tick or size % lot:
            raise Unavailable("misaligned_level")
        if output and (price <= output[-1][0] if side == "asks" else price >= output[-1][0]):
            raise Unavailable("unordered_" + side)
        output.append((price, size))
    return output


def consume(levels_, target):
    proceeds = Fraction(0)
    for price, size in levels_:
        taken = min(size, target)
        proceeds += taken * price
        target -= taken
        if not target:
            return proceeds
    raise Unavailable("insufficient_bid_depth")


def rehearse(instrument, spec, book, now_ms, budget, fee_bps):
    """Model taker fees in received currency and residual base dust at zero."""
    if not INSTRUMENT.fullmatch(instrument):
        raise Unavailable("invalid_instrument")
    base, quote = instrument.split("-")
    if (spec.get("instType"), spec.get("state"), spec.get("instId"),
        spec.get("baseCcy"), spec.get("quoteCcy")) != ("SPOT", "live", instrument, base, quote):
        raise Unavailable("ineligible_public_instrument")
    if spec.get("ruleType", "normal") != "normal":
        raise Unavailable("unsupported_trading_rule")
    if not isinstance(book.get("ts"), str) or not re.fullmatch(r"[0-9]{1,16}", book["ts"]):
        raise Unavailable("invalid_book_time")
    timestamp = int(book["ts"])
    if not 0 <= now_ms - timestamp <= 5000:
        raise Unavailable("stale_or_future_book")
    tick, lot, minimum = (number(spec.get(key)) for key in ("tickSz", "lotSz", "minSz"))
    budget, fee = number(budget), number(fee_bps, zero=True) / 10000
    if fee >= 1:
        raise Unavailable("invalid_fee")

    asks = levels(book.get("asks"), "asks", tick, lot)
    bids = levels(book.get("bids"), "bids", tick, lot)
    if bids[0][0] >= asks[0][0]:
        raise Unavailable("locked_or_crossed_book")
    cash, bought = budget, Fraction(0)
    for price, available in asks:
        affordable = (cash // (price * lot)) * lot
        quantity = min(available, affordable)
        cash -= quantity * price
        bought += quantity
        if affordable <= available:
            break
    else:
        if cash >= asks[-1][0] * lot:
            raise Unavailable("insufficient_ask_depth")
    if bought < minimum:
        raise Unavailable("below_buy_minimum")
    received = bought * (1 - fee)
    sellable = (received // lot) * lot
    if sellable < minimum:
        raise Unavailable("below_sell_minimum")
    gross_return = consume(bids, sellable)
    net_return = gross_return * (1 - fee)
    return dict(status="observed", instrument=instrument, base=base, quote=quote,
                bookTimeMs=timestamp, snapshotAgeMs=now_ms-timestamp,
                budget=display(budget), unspentQuote=display(cash), buyBase=display(bought),
                sellBase=display(sellable), unsellableBaseDust=display(received-sellable),
                buyFeeBase=display(bought-received), sellFeeQuote=display(gross_return-net_return),
                netSaleQuote=display(net_return), finalQuote=display(cash+net_return),
                feeBpsAssumption=fee_bps, accountEligibility="unverified",
                evaluation="same_snapshot_paper", ordersSent=0)


def comparator_observation(report, *, instrument, asset_id, numeraire_id, asset_decimals,
                           numeraire_decimals, eligible, account_taker_fee_bps=None):
    """Caller supplies verified account eligibility and canonical market mapping."""
    def unavailable(reason):
        return {"status": "unavailable", "reason": reason}
    if eligible is not True:
        return unavailable("account_eligibility_unverified")
    if report.get("status") != "observed":
        return unavailable(report.get("reason", "missing_snapshot"))
    if account_taker_fee_bps is None:
        return unavailable("account_fee_unverified")
    try:
        if number(report["feeBpsAssumption"], zero=True) != number(account_taker_fee_bps, zero=True):
            return unavailable("account_fee_mismatch")
    except Unavailable:
        return unavailable("account_fee_unverified")
    if report["instrument"] != instrument or not asset_id or not numeraire_id or asset_id == numeraire_id:
        return unavailable("market_identity_unverified")
    if any(type(n) is not int or not 0 <= n <= 18 for n in (asset_decimals, numeraire_decimals)):
        return unavailable("invalid_precision")
    if number(report["unspentQuote"], zero=True) or number(report["unsellableBaseDust"], zero=True):
        return unavailable("partial_round_trip")
    def atoms(value, decimals):
        amount = number(value) * 10**decimals
        if amount.denominator != 1:
            raise Unavailable("subatomic_amount")
        return str(amount.numerator)
    def leg(amount_in, amount_out):
        return dict(observedAt=report["bookTimeMs"], fullSize=True, inputAtoms=amount_in,
                    netOutputAtoms=amount_out, extraCostAtoms="0")
    try:
        base = atoms(report["sellBase"], asset_decimals)
        return dict(status="quoted", assetId=asset_id, numeraireId=numeraire_id,
                    assetDecimals=asset_decimals, numeraireDecimals=numeraire_decimals,
                    buy=leg(atoms(report["budget"], numeraire_decimals), base),
                    sell=leg(base, atoms(report["netSaleQuote"], numeraire_decimals)))
    except Unavailable as error:
        return unavailable(str(error))


def public_row(path, params):
    request = Request(HOST + path + "?" + urlencode(params), headers={"User-Agent": "Meridian-Paper/1"})
    try:
        with urlopen(request, timeout=8) as response:
            body = response.read(256 * 1024 + 1)
    except HTTPError as exc:
        if exc.code in (418, 429):
            raise Unavailable("provider_rate_limited") from None
        if exc.code == 404:
            raise Unavailable("regional_instrument_unavailable" if path == "public/instruments"
                              else "market_depth_unavailable") from None
        raise Unavailable("provider_http_error") from None
    if len(body) > 256 * 1024:
        raise Unavailable("oversize_response")
    result = json.loads(body)
    if not isinstance(result, dict) or result.get("code") != "0":
        raise Unavailable("provider_error")
    rows = result.get("data")
    if not isinstance(rows, list) or len(rows) != 1 or not isinstance(rows[0], dict):
        raise Unavailable("missing_provider_data")
    return rows[0]


def public_json(url):
    request = Request(url, headers={"User-Agent": "Meridian-Paper/1", "Accept": "application/json"})
    try:
        with urlopen(request, timeout=8) as response:
            body = response.read(256 * 1024 + 1)
    except HTTPError as exc:
        if exc.code in (418, 429):
            raise Unavailable("provider_rate_limited") from None
        if exc.code == 404:
            raise Unavailable("canonical_asset_not_found") from None
        raise Unavailable("provider_http_error") from None
    if len(body) > 256 * 1024:
        raise Unavailable("oversize_response")
    try:
        result = json.loads(body)
    except (ValueError, TypeError):
        raise Unavailable("invalid_json_response") from None
    return result


def canonical_market_quote(asset_id, now_ms=None):
    """Resolve a CoinGecko-attested OKX/USDC spot route and read EEA public depth."""
    if not isinstance(asset_id, str) or not re.fullmatch(r"[a-z0-9-]{1,128}", asset_id):
        raise Unavailable("invalid_canonical_asset_id")
    now_ms = time.time_ns() // 1_000_000 if now_ms is None else now_ms
    if type(now_ms) is not int or now_ms < 0:
        raise Unavailable("invalid_clock")
    ticker_url = (COINGECKO + "/coins/" + asset_id + "/tickers?" +
                  urlencode({"exchange_ids": "okex", "order": "volume_desc"}))
    ticker_data = public_json(ticker_url)
    tickers = ticker_data.get("tickers") if isinstance(ticker_data, dict) else None
    if not isinstance(tickers, list):
        raise Unavailable("invalid_provider_mapping")
    mapping_at = time.time_ns() // 1_000_000
    candidates = set()
    for ticker in tickers:
        if not isinstance(ticker, dict):
            continue
        venue = ticker.get("market")
        base, target = ticker.get("base"), ticker.get("target")
        if (isinstance(venue, dict) and venue.get("identifier") == "okex" and ticker.get("coin_id") == asset_id
                and target == "USDC" and isinstance(base, str)
                and re.fullmatch(r"[A-Z0-9]{1,24}", base)
                and ticker.get("is_stale") is False and ticker.get("is_anomaly") is False):
            candidates.add(base + "-USDC")
    if not candidates:
        raise Unavailable("no_verified_okx_usdc_market")
    if len(candidates) != 1:
        raise Unavailable("ambiguous_provider_market_mapping")
    instrument = candidates.pop()
    specification = public_row("public/instruments", {"instType": "SPOT", "instId": instrument})
    base = instrument.split("-", 1)[0]
    if (specification.get("instType"), specification.get("instId"),
        specification.get("baseCcy"), specification.get("quoteCcy")) != (
            "SPOT", instrument, base, "USDC"):
        raise Unavailable("instrument_identity_mismatch")
    if specification.get("state") != "live":
        raise Unavailable("regional_instrument_unavailable")
    book = public_row("market/books", {"instId": instrument, "sz": 400})
    received_at = time.time_ns() // 1_000_000
    quoted_at = time.time_ns() // 1_000_000
    try:
        timestamp = int(book.get("ts"))
    except (TypeError, ValueError, OverflowError):
        raise Unavailable("invalid_book_time") from None
    if not 0 <= quoted_at - timestamp <= 5000 or timestamp > received_at:
        raise Unavailable("stale_or_future_book")
    tick, lot = number(specification.get("tickSz")), number(specification.get("lotSz"))
    asks = levels(book.get("asks"), "asks", tick, lot)
    bids = levels(book.get("bids"), "bids", tick, lot)
    if bids[0][0] >= asks[0][0]:
        raise Unavailable("locked_or_crossed_book")
    mapping = {
        "provider": "coingecko",
        "canonicalAssetId": asset_id,
        "venue": "okx-eea",
        "instrument": instrument,
        "base": base,
        "quoteCurrency": "USDC",
        "identitySource": "coingecko-okx-ticker",
        "observedAt": mapping_at,
        "regionalAvailability": "public_eea_instrument_live",
        "accountEligibility": "unverified",
    }
    return {
        "status": "active",
        "canonicalAssetId": asset_id,
        "venue": "okx-eea",
        "market": instrument,
        "base": base,
        "quoteCurrency": "USDC",
        "identitySource": "coingecko-okx-ticker",
        "marketMapping": mapping,
        "sourceTime": timestamp,
        "receivedAt": received_at,
        "tickSize": display(tick),
        "stepSize": display(lot),
        "minimumQuantity": specification["minSz"],
        "bids": [[display(price), display(size)] for price, size in bids],
        "asks": [[display(price), display(size)] for price, size in asks],
        "bookAgeMs": quoted_at - timestamp,
        "feeTreatment": {
            "policy": "EMERGING_SPOT_MODELED_TAKER_FEE_V1",
            "version": 1,
            "feeBpsPerSide": 20,
            "currency": "USDC",
            "status": "modeled_unverified",
            "venueFeeComparison": "unavailable",
        },
        "regionalAvailability": "public_eea_instrument_live",
        "accountEligibility": "unverified",
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("instrument", nargs="?")
    parser.add_argument("--canonical-asset-id")
    parser.add_argument("--quote-budget", required=True, help="amount in instrument quote currency")
    parser.add_argument("--assumed-taker-fee-bps", required=True, help="fee per side in received currency")
    args = parser.parse_args()
    try:
        if args.canonical_asset_id:
            if args.instrument:
                raise Unavailable("ambiguous_cli_target")
            if number(args.assumed_taker_fee_bps, zero=True) != 20:
                raise Unavailable("paper_fee_policy_mismatch")
            number(args.quote_budget)
            result = canonical_market_quote(args.canonical_asset_id)
        else:
            if not INSTRUMENT.fullmatch(args.instrument or ""):
                raise Unavailable("invalid_instrument")
            specification = public_row("public/instruments", {"instType": "SPOT", "instId": args.instrument})
            snapshot = public_row("market/books", {"instId": args.instrument, "sz": 400})
            result = rehearse(args.instrument, specification, snapshot, time.time_ns() // 1000000,
                              args.quote_budget, args.assumed_taker_fee_bps)
    except Unavailable as error:
        result = {"status": "unavailable", "reason": str(error)}
    except (ValueError, OSError, TypeError):
        result = {"status": "unavailable", "reason": "public_data_unavailable"}
    print(json.dumps(result))
    raise SystemExit(0 if result["status"] == "observed" else 1)
