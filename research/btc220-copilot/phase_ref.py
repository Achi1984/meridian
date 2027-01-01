def phase(history, signal_ms):
    prior_opens = [opening for timestamp_ms, opening in history if timestamp_ms < signal_ms]
    window = prior_opens[-200:]
    if len(window) < 200:
        return None
    return window[-1] > sum(window) / 200
