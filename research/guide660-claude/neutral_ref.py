"""Unabhängige Referenz für WLD-neutrale Einstiege (Guide660, #3797).

Events sind chronologisch geordnete Tupel (t, side, neutral, end).
Nur neutrale Ausbrüche steigen ein. Eine Position derselben Richtung mit
end >= t blockiert den Einstieg (auch bei Gleichheit). Ein Gegensignal
beendet die Position zum Zeitpunkt t, auch wenn es nicht neutral ist.
Kein Maker.
"""


def entries(events):
    accepted = []
    pos_side = 0
    pos_end = None
    for t, side, neutral, end in events:
        active = pos_side != 0 and pos_end >= t
        if active and side == pos_side:
            continue
        if active and side == -pos_side:
            pos_side, pos_end = 0, None
        if neutral:
            accepted.append(t)
            pos_side, pos_end = side, end
    return accepted
