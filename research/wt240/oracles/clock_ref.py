SLOT_MS = 15 * 60 * 1000


def clock(event_ms, received_ms):
    event_slot = event_ms // SLOT_MS
    if received_ms // SLOT_MS != event_slot:
        return None
    return event_slot * SLOT_MS, event_ms // 1000

