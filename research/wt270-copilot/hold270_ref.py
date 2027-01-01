"""Independent reference for inclusive position occupancy."""


def choose(rows):
    """Choose chronological (entry, exit) UTC candle starts in milliseconds.

    Entries must be ordered and no later than their exit; exit bars are occupied.
    """
    accepted = []
    exit_bar = None
    for index, (entry, end) in enumerate(rows):
        if exit_bar is None or entry > exit_bar:
            accepted.append(index)
            exit_bar = end
    return accepted
