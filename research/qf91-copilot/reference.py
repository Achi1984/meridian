"""Synthetic, offline event-attribution reference; not a paper journal reader."""

MIN = 60_000
STEPS = {'ALGO-120': 15 * MIN, 'ALGO-240': 15 * MIN, 'WLD': 30 * MIN}


def _event_key(arm, event, seen):
    action, at, side = event['action'], event['at'], event['side']
    if (action not in ('entry', 'exit') or type(at) is not int or at < 0
            or at % STEPS[arm] or at > seen or type(side) is not int
            or side not in (-1, 1) or (arm != 'WLD' and side != 1)):
        raise ValueError('invalid event')
    return arm, action, at, side


def _events(arm, events, seen, model):
    keys = []
    for event in events:
        key = _event_key(arm, event, seen)
        if model and type(event['provisional']) is not bool:
            raise ValueError('invalid provisional flag')
        keys.append(key)
    if len(set(keys)) != len(keys):
        raise ValueError('ambiguous events in one observation')
    return keys


def attribute(rows, publications):
    """Match exact event identities while retaining their separate observation times."""
    slots = {}
    for row in rows:
        slot, start, source = row['ms'], row['start'], row['source']
        if (type(slot) is not int or slot < 0 or slot % MIN
                or type(start) is not int or not slot <= start < slot + MIN
                or not isinstance(source, str) or not source
                or row['kind'] != 'provisional_model'
                or row['eligible_for_qf71'] is not False
                or set(row['arms']) != set(STEPS)):
            raise ValueError('invalid observation')
        previous = slots.get(slot)
        if previous is not None:
            old_key = previous['start'], previous['source']
            new_key = start, source
            if old_key == new_key and previous != row:
                raise ValueError('conflicting duplicate observation')
            if old_key <= new_key:
                continue
        slots[slot] = row

    models = {}
    for slot, row in sorted(slots.items()):
        for arm, observation in row['arms'].items():
            if 'gap' in observation:
                continue
            seen = observation['received']
            if type(seen) is not int or not row['start'] <= seen < slot + MIN:
                raise ValueError('invalid model receipt')
            events = observation['events']
            for key, event in zip(_events(arm, events, seen, True), events):
                models.setdefault(key, (seen, event['provisional']))

    published = {}
    for publication in publications:
        arm, seen = publication['arm'], publication['seen']
        if arm not in STEPS or type(seen) is not int or seen < 0:
            raise ValueError('invalid publication')
        for key in _events(arm, publication['events'], seen, False):
            published[key] = min(seen, published.get(key, seen))

    result = []
    for key in sorted(models.keys() | published.keys()):
        arm, action, at, side = key
        model = models.get(key)
        seen = published.get(key)
        if model is None:
            status = 'publication_only'
        elif seen is None:
            status = 'model_only'
        elif seen < model[0]:
            status = 'publication_first'
        else:
            status = 'compatible'
        result.append(dict(arm=arm, action=action, at=at, side=side,
                           model_seen=None if model is None else model[0],
                           provisional=None if model is None else model[1],
                           publication_seen=seen, status=status))
    return result
