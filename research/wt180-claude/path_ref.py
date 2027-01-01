"""Referenzpfad: BTC-freigegebene Belegung mit maximal einer Position."""


def path(rows):
    """rows: chronologische Liste (start_index, exit_index, btc_now, btc_96_bars_ago).

    Gibt die 0-basierten Zeilennummern der angenommenen Zeilen zurück.
    Eine Zeile wird angenommen, wenn btc_now strikt größer als btc_96_bars_ago
    ist und keine angenommene Position belegt ist. Belegt ist von start_index
    bis exit_index einschließlich. Sperrt BTC, bleibt die Zeile unberücksichtigt
    und der Platz sofort frei für die nächste Zeile.
    """
    accepted = []
    busy_until = None
    for i, (start, exit_, now, ago) in enumerate(rows):
        if now <= 0 or ago <= 0:
            raise ValueError("Schlusskurse müssen positiv sein")
        if exit_ < start:
            raise ValueError("exit_index liegt vor start_index")
        if not now > ago:
            continue
        if busy_until is not None and start <= busy_until:
            continue
        accepted.append(i)
        busy_until = exit_
    return accepted
