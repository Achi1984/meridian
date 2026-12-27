"""ECO41 · Zeitprüfung für einen künstlichen ALGO-240-Einstieg.

Prüft zeitliche Belege für ein vorgegebenes Signal aus 96 Vergleichskerzen
und der letzten bestätigten 15-Minuten-Kerze. Keine Signalerzeugung.
Die lokale Freigabe bezeichnet nur den validierten Datenstand. Die Entscheidung
sieht ausschließlich bereits empfangene Meldungen. Für die spätere Kontrolle
müssen zwei Buchmeldungen die Ankunft eindeutig einschließen. Der Prüfpreis
stammt ausschließlich aus der vollständigen synthetischen Fill-Bestätigung.
Keine Eröffnungskurse, Orders oder Netzverbindungen. Zeiten in UTC-Millisekunden.
Die Fristen und Uhrenfehler gelten nur für Testdaten am 1. und 2. Januar 2000.
Der Duplikatschutz gilt innerhalb des übergebenen vollständigen Prüfblocks.
"""
from dataclasses import dataclass

START = 946684800000
BAR = 900000
MARKET = 'TEST_ALGO_240'
CLOCK_ERROR = 2
BOOK_AGE = 500
SIGNAL_AGE = 10000


@dataclass(frozen=True)
class Candle:
    start: int
    received: int
    confirmed: bool
    symbol: str = MARKET


@dataclass(frozen=True)
class Quote:
    exchange: int
    received: int
    seq: int
    symbol: str = MARKET


@dataclass(frozen=True)
class Receipt:
    signal_end: int
    arrival: int
    filled: int
    confirmed: int
    quantity: int
    price_ticks: int
    status: str
    symbol: str = MARKET


@dataclass(frozen=True)
class Evidence:
    candles: tuple
    released: int
    decision: int
    quotes: tuple
    quantity: int
    receipt: Receipt


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def stamp(t):
    require(type(t) is int and START <= t < START + 192 * BAR, 'synthetic time')
    return t


def before(a, b):
    # Independent timestamp intervals must be disjoint even at the boundary.
    return a + 2 * CLOCK_ERROR < b


def positive(x):
    return type(x) is int and x > 0


def audit(events):
    seen = set()
    rows = []
    require(type(events) is tuple and events, 'missing evidence')
    for event in events:
        require(type(event) is Evidence, 'malformed evidence')
        candles = event.candles
        require(type(candles) is tuple and len(candles) == 97, 'window length')
        release, decision = stamp(event.released), stamp(event.decision)
        require(before(release, decision), 'decision before validation')
        for i, bar in enumerate(candles):
            require(type(bar) is Candle and bar.symbol == MARKET and bar.confirmed is True,
                    'unconfirmed or wrong instrument')
            start = stamp(bar.start)
            end = stamp(start + BAR)
            require(start % BAR == 0 and start == candles[0].start + i * BAR, 'window gap')
            require(before(end, stamp(bar.received)) and before(bar.received, release),
                    'candle unavailable')
        require(end not in seen, 'duplicate signal')
        seen.add(end)
        fill = event.receipt
        require(type(fill) is Receipt and fill.symbol == MARKET and fill.signal_end == end
                and type(fill.signal_end) is int and fill.status == 'FILLED'
                and positive(event.quantity) and positive(fill.quantity)
                and fill.quantity == event.quantity and positive(fill.price_ticks),
                'unresolved fill')
        arrival = stamp(fill.arrival)
        require(before(decision, arrival) and before(arrival, stamp(fill.filled))
                and before(fill.filled, stamp(fill.confirmed)), 'execution order')
        require(arrival - end + 2 * CLOCK_ERROR <= SIGNAL_AGE, 'stale signal')
        require(type(event.quotes) is tuple and len(event.quotes) >= 2, 'missing book')
        known = prior = last = None
        for q in event.quotes:
            require(type(q) is Quote and q.symbol == MARKET and positive(q.seq)
                    and before(stamp(q.exchange), stamp(q.received)), 'quote identity or time')
            if last:
                require(q.seq == last.seq + 1 and q.exchange > last.exchange
                        and q.received >= last.received, 'local sequence gap')
            require(before(q.received, decision) or before(decision, q.received),
                    'ambiguous decision')
            require(before(q.exchange, arrival) or before(arrival, q.exchange),
                    'ambiguous arrival')
            if q.received < decision:
                known = q
            if q.exchange < arrival:
                prior = q
            last = q
        require(known and prior and last.exchange > arrival, 'unbounded book')
        require(decision - known.exchange + 2 * CLOCK_ERROR <= BOOK_AGE
                and arrival - prior.exchange + 2 * CLOCK_ERROR <= BOOK_AGE, 'stale book')
        rows.append(dict(signal_end=end, decision_seq=known.seq, arrival_seq=prior.seq,
                         synthetic_ticks=fill.price_ticks, actual_price=None, state='LOCKED'))
    return rows
