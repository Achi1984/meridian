"""QF161-164 · unabhängige Referenz der Zeitfolge von Signalbüchern (nur synthetische Eingaben).

Pro Modellempfang zählt ausschließlich das erste Buch: strikt nach dem Empfang
(request > rx) und in derselben UTC-Minute. Wird dieses Buch gesperrt, gibt es
keinen Ersatz durch ein späteres Buch. Keine Orders, keine Netzwerkzugriffe.
"""
MIN = 60_000
STALE_MS = 5_000  # Börsenzeitstempel höchstens so weit vor der Anfrage


def _valid_side(levels, sign):
    """Mindestens ein Level, positive endliche ints/floats, strikt monoton (sign=-1 Bid fallend, +1 Ask steigend)."""
    if not isinstance(levels, list) or not levels:
        return False
    prev = None
    for lv in levels:
        if not isinstance(lv, (list, tuple)) or len(lv) != 2:
            return False
        p, q = lv
        if any(type(x) not in (int, float) or x != x or x in (float('inf'),) for x in (p, q)):
            return False
        if p <= 0 or q <= 0:
            return False
        if prev is not None and (p - prev) * sign <= 0:
            return False
        prev = p
    return True


def valid_book(book):
    try:
        bids, asks = book['bids']['levels'], book['asks']['levels']
    except (KeyError, TypeError):
        return False
    return (_valid_side(bids, -1) and _valid_side(asks, 1) and bids[0][0] < asks[0][0])


def classify(rx, books):
    """Status des ersten Buchs nach Empfang rx (ms) aus books (Liste von dict).

    Rückgabe: (status, buch|None). Status: ok, no_book, same_time, late,
    stale, invalid_book. Alles außer ok sperrt das Buch; es wird nie ersetzt.
    """
    if type(rx) is not int:
        raise ValueError('rx')
    slot = rx // MIN
    for b in books:
        for k in ('request', 'asof', 'received'):
            if type(b.get(k)) is not int:
                raise ValueError(k)
    cands = [b for b in books if b['request'] > rx and b['request'] // MIN == slot]
    if not cands:
        return 'no_book', None
    first_t = min(b['request'] for b in cands)
    firsts = [b for b in cands if b['request'] == first_t]
    if len(firsts) > 1:
        return 'same_time', None
    b = firsts[0]
    if b['received'] < b['request'] or b['received'] // MIN != slot:
        return 'late', None
    if b['asof'] > b['received'] or b['asof'] < b['request'] - STALE_MS:
        return 'stale', None
    if not valid_book(b):
        return 'invalid_book', None
    return 'ok', b


def sequence(receipts, books):
    """Zähle Status je Empfang. receipts: Liste ms; Ergebnis dict(eligible, ok, failures)."""
    fails = {}
    ok = 0
    for rx in receipts:
        s, _ = classify(rx, books)
        if s == 'ok':
            ok += 1
        else:
            fails[s] = fails.get(s, 0) + 1
    return dict(eligible=len(receipts), ok=ok, failures=fails)
