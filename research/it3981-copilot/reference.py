DAY = 24 * 60 * 60
DAYS = 228


def valid(rows, cutoff):
    if type(cutoff) is not int or cutoff <= DAYS * DAY:
        return False
    if type(rows) is not list or len(rows) != DAYS:
        return False

    first = (cutoff // DAY - DAYS) * DAY
    for index, row in enumerate(rows):
        if type(row) is not tuple or len(row) != 3:
            return False
        start, close, minutes = row
        if any(type(value) is not int for value in row):
            return False
        if start != first + index * DAY or close <= 0 or minutes != 1440:
            return False
    return True
