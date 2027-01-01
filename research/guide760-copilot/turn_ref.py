def classify(asset_now, asset_prev, btc_now, btc_prev):
    return (btc_now > btc_prev, asset_now - btc_now > asset_prev - btc_prev)
