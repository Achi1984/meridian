"""One artificial session. Reconcile supplied evidence only, never choose fills.

All amounts are integer micro-USD. The fixture uses whole units for exact
arithmetic. No price lookup, calendar inference, strategy evaluation or release.
"""
from blind import START, END
from availability import HOUR
from preflight import evidenced

LISTINGS = {"TEST_A": "DUMMY_A", "TEST_B": "DUMMY_B", "TEST_C": "DUMMY_A"}
OPEN, CLOSE = START + 8*HOUR, START + 20*HOUR
# Synthetic issuer ledger, separate from the submitted confirmations.
# kind, instrument, effective/credit instant, cash per entitled unit or split ratio.
ISSUER = {"DIV": ("cash", "TEST_A", START+12*HOUR, 1_000_000),
          "SPL": ("split", "TEST_B", START+13*HOUR, (2, 1))}


def _stamp(t):
    return dict(event=t, published=t+10, received=t+20, stored=t+30,
                as_of=END, final=True)


def example():
    return {
        "auctions": [
            dict(symbol=s, venue=v, kind=k, clock=dict(_stamp(t), primary=True),
                 adjusted=False, currency="USD", price=p)
            for s, v in LISTINGS.items()
            for k, t, p in (("opening_auction", OPEN, 10_000_000),
                            ("closing_auction", CLOSE, 5_000_000 if s=="TEST_B"
                             else 10_000_000))],
        "actions": [
            dict(id="DIV", symbol="TEST_A", kind="cash", clock=_stamp(ISSUER["DIV"][2]),
                 entitled=10, credited=10_000_000, credit=ISSUER["DIV"][2],
                 receipt="DUMMY_CREDIT", currency="USD"),
            dict(id="SPL", symbol="TEST_B", kind="split", clock=_stamp(ISSUER["SPL"][2]),
                 before=10, after=20, ratio=(2, 1))],
        # Supplied external dummy receipt. No selection of execution time or price.
        "reinvestment": dict(id="DIV", symbol="TEST_A", when=START+15*HOUR,
                              units=1, price=9_000_000, fee=352_700, residual=647_300)
    }


def _positive(n):
    return type(n) is int and n > 0


def _shape(row, model):
    return type(row) is dict and row.keys() == model.keys()


def _check(packet):
    dummy = example()
    if set(packet) != {"auctions", "actions", "reinvestment"}:
        return False
    expected = {(s,k): t for s in LISTINGS for k,t in
                (("opening_auction",OPEN), ("closing_auction",CLOSE))}
    for a in packet["auctions"]:
        if not _shape(a, dummy["auctions"][0]):
            return False
        s, k, c = a["symbol"], a["kind"], a["clock"]
        if (a["adjusted"] is not False or a["currency"] != "USD"
                or not _positive(a["price"]) or c["event"] != expected.pop((s,k))
                or c["as_of"] != END or not evidenced(k,c,venue=a["venue"],listing=LISTINGS[s])):
            return False
    if expected:
        return False
    pending = ISSUER.copy()
    for a in packet["actions"]:
        k, s, t, value = pending.pop(a["id"])
        if not _shape(a, dummy["actions"][0 if k=="cash" else 1]):
            return False
        c = a["clock"]
        if not _shape(c, _stamp(t)):
            return False
        if (a["kind"] != k or a["symbol"] != s or c["event"] != t or c["as_of"] != END):
            return False
        if k == "cash":
            if (not evidenced(k,c,credit=a["credit"]) or a["receipt"] != "DUMMY_CREDIT"
                    or a["currency"] != "USD" or not _positive(a["entitled"])
                    or a["entitled"] != 10 or not _positive(a["credited"])
                    or a["credited"] != value*a["entitled"]):
                return False
            credit, known = a["credited"], c["stored"]
        else:
            times = (t,c["published"],c["received"],c["stored"],END)
            if (not all(type(v) is int for v in times) or times != tuple(sorted(times))
                    or c["final"] is not True or a["ratio"] != value
                    or not all(_positive(v) for v in a["ratio"])
                    or not _positive(a["before"]) or a["before"] != 10
                    or not _positive(a["after"]) or a["after"]*value[1] != 10*value[0]):
                return False
    if pending:
        return False
    r = packet["reinvestment"]
    if not _shape(r, dummy["reinvestment"]):
        return False
    if (r["id"] != "DIV" or r["symbol"] != "TEST_A"
            or not all(_positive(r[key]) for key in ("when","units","price","fee"))
            or not known <= r["when"] <= CLOSE or type(r["residual"]) is not int):
        return False
    amount = r["units"] * r["price"]
    return ((r["fee"]-350_000)*10_000 == amount*3
            and 0 <= r["residual"] == credit-amount-r["fee"])


def reconciled(packet):
    try:
        return _check(packet)
    except (KeyError, TypeError, ValueError):
        return False
