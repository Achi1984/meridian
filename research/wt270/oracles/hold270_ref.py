"""Independent reference for inclusive position occupancy."""


def choose(rows):
    """Return indices accepted in chronological order, including exit bars."""
    accepted = []
    exit_bar = None
    for index, (entry, end) in enumerate(rows):
        if exit_bar is None or entry > exit_bar:
            accepted.append(index)
            exit_bar = end
    return accepted

