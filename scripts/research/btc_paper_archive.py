"""Retain the last published entry boundary across deterministic paper replays."""


def cutoff_from_snapshot(prior, observation, period):
    last = prior[observation]
    cutoff = prior.get("archiveAt", last)
    if type(last) is not int or type(cutoff) is not int or not 0 < cutoff <= last or cutoff % period:
        raise ValueError(f"Invalid archive boundary for {observation}")
    return cutoff
