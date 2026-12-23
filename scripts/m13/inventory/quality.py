"""Preserve source gaps even if an account has a known initial balance."""

def incomplete(row):
    required = ['initial_usdt', 'observed_ms', 'start_ms', 'source_blob_sha']
    if row.get('role') == 'legacy':
        required.extend(['covered_closed', 'path'])
    return (row.get('health') in (None, 'missing', 'invalid')
            or any(row.get(k) is None for k in required))


def listing_status(summary):
    counts = [summary.get(k) for k in ('fundingPending', 'invalid')]
    known = all(type(x) is int and x >= 0 for x in counts)
    label = 'vorläufig' if not known or any(counts) else (
        'keine Listings' if summary.get('listings') == 0 else 'ausgewertet')
    fmt = lambda x: str(x) if type(x) is int and x >= 0 else 'unbekannt'
    note = (f"Listings {summary['listings']} · Funding ausstehend {fmt(counts[0])}"
            f" · ungeklärte Listings {fmt(counts[1])}")
    return label, note
