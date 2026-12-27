def early(lo, hi, close, prev5, volume5, buy5, btc15):
    return (
        hi > lo
        and lo <= close <= lo + 0.25 * (hi - lo)
        and close < prev5
        and volume5 > 0
        and buy5 < volume5 / 2
        and btc15 <= 0
    )
