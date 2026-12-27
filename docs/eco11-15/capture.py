"""ECO12 · Isolierte Prüfung eines künstlichen, lückenlosen Kursstroms.

Ein Strom pro Testmarkt und Vorgang. Jeder Eintrag ist ein vollständiges
bestes Geld-/Briefpaar in Ticks und Lots. Alle Uhren sind im Test synchron.
Für die Entscheidung zählt der letzte bis dahin lokal empfangene Stand.
Für die spätere Prüfung zählt der letzte Börsenstand vor Ankunft, auch
wenn er lokal später eintraf. Ein Folgeeintrag grenzt das Intervall ab.
Ankunft und Kurswechsel in derselben Millisekunde bleiben ungeklärt.
Die 500 ms sind nur eine Testvorgabe. Kein Nachweis einer Ausführung,
einer Warteschlangenposition oder von Volumen hinter der besten Ebene.
Keine Schnittstelle zu Netz, Konten, Zeitplänen oder Börsen.
"""
from dataclasses import dataclass

DAY = 946684800000  # 01.01.2000 UTC
MAX_AGE = 500


@dataclass(frozen=True)
class Quote:
    symbol: str
    seq: int
    exchange: int
    received: int
    bid: int
    bid_lots: int
    ask: int
    ask_lots: int


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def stamp(t):
    return type(t) is int and DAY <= t < DAY + 86_400_000


def inspect_pair(symbol, quotes, signal_received, decision, arrival, side, lots):
    require(symbol in ('TEST_ALGO', 'TEST_WLD'), 'synthetic only')
    require(all(map(stamp, (signal_received, decision, arrival)))
            and signal_received <= decision < arrival, 'timeline')
    require(side in ('buy', 'sell') and type(lots) is int and lots > 0, 'request')
    require(type(quotes) is tuple and len(quotes) >= 2, 'missing evidence')
    known = before = previous = None
    for q in quotes:
        require(type(q) is Quote and q.symbol == symbol, 'stream mismatch')
        require(stamp(q.exchange) and stamp(q.received) and q.exchange <= q.received, 'clock')
        require(all(type(v) is int and v > 0 for v in
                    (q.seq, q.bid, q.bid_lots, q.ask, q.ask_lots)) and q.bid < q.ask, 'quote')
        if previous:
            require(q.seq == previous.seq + 1 and q.exchange >= previous.exchange
                    and q.received >= previous.received, 'discontinuity')
        if q.received <= decision:
            known = q
        require(q.exchange != arrival, 'ambiguous arrival')
        if q.exchange < arrival:
            before = q
        previous = q
    require(known and before and previous.exchange > arrival, 'unbounded')
    require(decision - known.exchange <= MAX_AGE and arrival - before.exchange <= MAX_AGE,
            'stale')
    sign = 1 if side == 'buy' else -1
    price, size = (before.ask, before.ask_lots) if sign == 1 else (before.bid, before.bid_lots)
    reference = known.ask if sign == 1 else known.bid
    return dict(state='LOCKED', decision_seq=known.seq, arrival_seq=before.seq,
                decision_ticks=reference, arrival_ticks=price, available_lots=size,
                adverse_ticks_per_lot=sign * (price - reference),
                top_only_ticks_for_quantity=price * lots if lots <= size else None)
