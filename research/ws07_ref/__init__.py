def latest(rows, day):
    """Return each observation's latest value published strictly before day.

    Dates are ISO-day strings. For duplicate publication dates, the last row wins.
    """
    selected = {}
    for observation, publication, value in rows:
        if publication < day and (
            observation not in selected or publication >= selected[observation][0]
        ):
            selected[observation] = (publication, value)
    return {observation: value for observation, (_, value) in selected.items()}
