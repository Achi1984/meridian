"""PT03: offline synthetic model-response audit, not a model or trading system.

The exact pinned closed-candle packet is canonicalized for the research ledger.
The model sees only the approved view, never the deterministic label/score or
any outcome. All model replies here are synthetic fixtures. A hash binds bytes,
not authorship, availability or real-world provenance.
"""
import hashlib
import json
from collections import Counter
from dataclasses import dataclass

from closed_candle_confluence import BAR_MS, DAY_MS, CUTOFF_MS, SCHEMA, SYMBOLS, WARMUP, THRESHOLD


# Frozen comparison identity; no assumption that this is a real model/version.
MODEL_ID = "fixture-model"
MODEL_VERSION = "synthetic-v1"
PROMPT = (
    "Using only this closed-candle information, choose exactly one label: "
    "LONG, SHORT, or SKIP. Do not use any later data or external information."
)
PROMPT_SHA256 = hashlib.sha256(PROMPT.encode("utf-8")).hexdigest()
LATENCY_BUDGET_MS = 10_000
LABELS = frozenset(("LONG", "SHORT", "SKIP"))
FACTORS = frozenset(("directional_body", "relative_volume", "ema_alignment",
                     "vwap_alignment", "prior_range_break"))
FEATURES = frozenset(("open", "high", "low", "close", "base_volume",
                      "body_fraction", "upper_wick_fraction", "lower_wick_fraction",
                      "relative_volume_20", "ema9", "ema21", "ema50",
                      "session_vwap_approx", "prior_high_20", "prior_low_20"))
MODEL_FIELDS = (
    "schema", "data_kind", "venue", "instrument", "bar_start_ms", "bar_end_ms",
    "bar_available_ms", "decision_ms", "session_start_ms", "history_bars",
    "features", "long_factors", "short_factors",
)
SOURCE_FIELDS = frozenset(MODEL_FIELDS + (
    "long_score", "short_score", "research_label", "reason", "execution_authorized",
))


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                      allow_nan=False)


def _digest(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _valid_time(value):
    return type(value) is int and 0 <= value < CUTOFF_MS


def _validate_packet(packet):
    if (type(packet) is not dict or set(packet) != SOURCE_FIELDS
            or packet["schema"] != SCHEMA or packet["data_kind"] != "synthetic"
            or packet["execution_authorized"] is not False):
        raise ValueError("pinned synthetic packet required")
    start, end, available, decision = (packet[key] for key in
        ("bar_start_ms", "bar_end_ms", "bar_available_ms", "decision_ms"))
    if (not all(_valid_time(value) for value in (start, end, available, decision))
            or start % BAR_MS or end != start + BAR_MS or not end <= available <= decision
            or not _valid_time(packet["session_start_ms"])
            or packet["session_start_ms"] != start - start % DAY_MS
            or decision + LATENCY_BUDGET_MS >= min(end + BAR_MS, CUTOFF_MS)):
        raise ValueError("invalid or out-of-window fixed decision horizon")
    if (type(packet["venue"]) is not str or not packet["venue"].strip()
            or type(packet["instrument"]) is not str
            or packet["instrument"] not in {f"{s}-USDT-SWAP" for s in SYMBOLS}
            or type(packet["history_bars"]) is not int or packet["history_bars"] < WARMUP):
        raise ValueError("invalid packet series or history")
    features = packet["features"]
    if (type(features) is not dict or set(features) != FEATURES
            or any(value is not None and type(value) not in (int, float)
                   for value in features.values())):
        raise ValueError("invalid feature schema")
    for direction in ("long", "short"):
        factors = packet[direction + "_factors"]
        if (type(factors) is not dict or set(factors) != FACTORS
                or any(type(value) is not bool for value in factors.values())
                or type(packet[direction + "_score"]) is not int
                or packet[direction + "_score"] != 20 * sum(factors.values())):
            raise ValueError("invalid factor or score schema")

    # Check that the supplied deterministic control label matches the pinned rule.
    degenerate = (features["body_fraction"] is None or
                  features["session_vwap_approx"] is None or
                  features["relative_volume_20"] is None or
                  features["base_volume"] is None or features["base_volume"] <= 0)
    label, reason = "SKIP", "below_threshold_or_no_break"
    if degenerate:
        reason = "missing_or_degenerate_feature"
    else:
        for direction in ("long", "short"):
            if (packet[direction + "_score"] >= THRESHOLD and
                    packet[direction + "_factors"]["prior_range_break"]):
                label, reason = direction.upper(), "fixed_rule"
                break
    if packet["research_label"] != label or packet["reason"] != reason:
        raise ValueError("pinned deterministic label mismatch")
    # Reject NaN/Infinity and non-JSON values, including in the exact retained source.
    _canonical(packet)


@dataclass(frozen=True)
class Opportunity:
    """Immutable canonical source packet; construct using freeze_packet()."""
    source_json: str

    @property
    def source_sha256(self):
        return _digest(self.source_json)

    @property
    def model_input_json(self):
        packet = json.loads(self.source_json)
        return _canonical({key: packet[key] for key in MODEL_FIELDS})

    @property
    def model_input_sha256(self):
        return _digest(self.model_input_json)


def freeze_packet(packet):
    """Prepare a pinned snapshot() packet, retaining no mutable input aliases."""
    _validate_packet(packet)
    return Opportunity(_canonical(packet))


@dataclass(frozen=True)
class ModelReceipt:
    """Offline fixture record of one response (or a malformed response label).

    Cost is an explicit observed synthetic amount in millionths of USDT;
    None means unknown, not zero. No model calls are performed by this module.
    """
    source_sha256: str
    model_input_sha256: str
    model_id: str
    model_version: str
    prompt_sha256: str
    sent_ms: int
    received_ms: int
    available_ms: int
    label: str
    cost_micro_usdt: int | None


def _evaluate(opportunity, receipt):
    if type(opportunity) is not Opportunity:
        raise ValueError("frozen opportunity required")
    packet = json.loads(opportunity.source_json)
    _validate_packet(packet)
    if _canonical(packet) != opportunity.source_json:
        raise ValueError("noncanonical source packet")
    decision = packet["decision_ms"]
    deadline = decision + LATENCY_BUDGET_MS
    reason, model_label, cost, latency = "missing", "SKIP", None, None
    if receipt is not None:
        if type(receipt) is not ModelReceipt or (
            receipt.source_sha256, receipt.model_input_sha256, receipt.model_id,
            receipt.model_version, receipt.prompt_sha256, receipt.sent_ms
        ) != (opportunity.source_sha256, opportunity.model_input_sha256, MODEL_ID,
              MODEL_VERSION, PROMPT_SHA256, decision):
            reason = "identity_mismatch"
        elif not all(_valid_time(t) for t in (receipt.sent_ms, receipt.received_ms,
                                              receipt.available_ms)) or not (
                decision <= receipt.received_ms <= receipt.available_ms):
            reason = "invalid_or_protected_time"
        else:
            latency = receipt.available_ms - decision
            if (type(receipt.cost_micro_usdt) is int and receipt.cost_micro_usdt >= 0):
                cost = receipt.cost_micro_usdt
            if receipt.available_ms > deadline:
                reason = "late"
            elif type(receipt.label) is not str or receipt.label not in LABELS:
                reason = "invalid_label"
            else:
                reason, model_label = "accepted", receipt.label
    return {
        "source_sha256": opportunity.source_sha256,
        "model_input_sha256": opportunity.model_input_sha256,
        "venue": packet["venue"], "instrument": packet["instrument"],
        "bar_end_ms": packet["bar_end_ms"], "decision_ms": decision,
        "comparison_deadline_ms": deadline, "deterministic_label": packet["research_label"],
        "model_label": model_label, "receipt_status": reason,
        "response_available_latency_ms": latency, "cost_micro_usdt": cost,
        "disagreement": model_label != packet["research_label"],
        "execution_authorized": False,
    }


def compare(pairs):
    """Paired, all-opportunity audit of (Opportunity, ModelReceipt | None).

    Invalid/missing/late response -> SKIP; known attributable cost is retained
    even for late/invalid-label responses before the research cutoff. Unknown
    costs remain unknown. No trades, equity, P&L or superiority claims.
    """
    rows, seen = [], set()
    for opportunity, receipt in pairs:
        row = _evaluate(opportunity, receipt)
        key = (row["venue"], row["instrument"], row["bar_end_ms"])
        if key in seen:
            raise ValueError("duplicate opportunity; cannot cherry-pick replies")
        seen.add(key)
        rows.append(row)
    statuses = Counter(row["receipt_status"] for row in rows)
    confusion = {a: {b: 0 for b in sorted(LABELS)} for a in sorted(LABELS)}
    for row in rows:
        confusion[row["deterministic_label"]][row["model_label"]] += 1
    known = [row["cost_micro_usdt"] for row in rows if row["cost_micro_usdt"] is not None]
    return {
        "schema": "meridian.pt03.synthetic.v1", "data_kind": "synthetic",
        "model_id": MODEL_ID, "model_version": MODEL_VERSION,
        "prompt_sha256": PROMPT_SHA256, "latency_budget_ms": LATENCY_BUDGET_MS,
        "opportunities": len(rows), "receipt_status_counts": dict(sorted(statuses.items())),
        "disagreements": sum(row["disagreement"] for row in rows),
        "label_matrix": confusion, "known_cost_micro_usdt": sum(known),
        "unknown_cost_count": len(rows) - len(known),
        "cost_complete": len(known) == len(rows), "rows": rows,
        "profitability_assessed": False, "execution_authorized": False,
    }
