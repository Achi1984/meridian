def carry(start, end, rows):
    seen = set()
    total = 0
    for timestamp, mark_price, funding_rate in rows:
        if timestamp in seen:
            raise ValueError("duplicate funding timestamp")
        seen.add(timestamp)
        if start < timestamp <= end:
            total += mark_price * funding_rate
    return total
