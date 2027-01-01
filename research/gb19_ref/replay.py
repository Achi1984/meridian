def path(rows):
    accepted = []
    last_exit = None

    for row in rows:
        entry_minute, exit_minute, _ = row
        if last_exit is None or entry_minute > last_exit:
            accepted.append(row)
            last_exit = exit_minute

    return accepted
