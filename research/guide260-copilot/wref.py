def block(t, side, events):
    return any(sign == -side and start + 1200 <= t < start + 4800
               for start, sign in events)
