def scale(last_pnl, occupied):
    pnl_factor = 0.5 if last_pnl is not None and last_pnl < 0 else 1
    occupied_factor = 0.5 if occupied > 0 else 1
    return pnl_factor, occupied_factor, pnl_factor * occupied_factor
