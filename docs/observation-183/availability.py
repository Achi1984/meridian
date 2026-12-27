"""Synthetic timestamps only. No prices, entitlement checks or external APIs."""
from blind import START, END

HOUR=3600000


def _clock(*times):
    if any(type(t) is not int or not START<=t<=END for t in times):
        raise ValueError("outside dummy day")


def eligible(kind, *, event, published, received, stored, as_of, final, primary=False):
    """For distributions event means actual cash availability, not ex-date."""
    if published is None:
        return False
    _clock(event,published,received,stored,as_of)
    if final is not True or not published<=received<=stored<=as_of:
        return False
    if kind=='cash':
        return event<=as_of
    if event>published:
        return False
    if kind in ('opening_auction','closing_auction'):
        return primary is True
    if kind=='fx_hour':
        return event%HOUR==0 and as_of-event<=HOUR
    return False
