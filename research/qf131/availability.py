"""Minute coverage and two-sided one-contract book probes, never trade sizes."""
from collections import Counter, defaultdict
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'qf91'), str(ROOT / 'qf111')]
from events import ARMS, MIN, choose
from quotes import _quote


def coverage(rows, books, begin, end):
    """Count complete UTC minutes within [begin,end), including edge gaps.

    A missing row and an explicit gap both interrupt observation. Book checks
    are conditional on a valid model receipt and a fully elapsed window.
    """
    if any(type(x) is not int or x % MIN for x in (begin, end)) or begin >= end:
        raise ValueError('window')
    selected, duplicates = choose(rows, begin, end)
    by_slot = defaultdict(list)
    for book in books:
        slot = book['ms']
        if type(slot) is not int or slot % MIN:
            raise ValueError('book slot')
        if begin <= slot < end:
            by_slot[slot].append(book)

    expected = (end - begin) // MIN
    result = {}
    for arm in ARMS:
        observed = longest = streak = 0
        modes = {'strict': Counter(), 'diagnostic': Counter()}
        for slot in range(begin, end, MIN):
            row = selected.get(slot)
            if row is None or 'gap' in row['arms'][arm]:
                streak += 1
                longest = max(longest, streak)
                continue
            streak = 0
            model = row['arms'][arm]
            rx = model['received']
            if (type(rx) is not int or not row['start'] <= rx < slot + MIN
                    or type(model['mark_ms']) is not int or not slot <= model['mark_ms'] <= rx):
                raise ValueError('bad receipt')
            observed += 1
            candidates = by_slot[slot] + by_slot[slot + MIN]
            for mode, counts in modes.items():
                if mode == 'diagnostic' and rx + MIN >= end:
                    continue
                bid, ask = (_quote(candidates, arm, side, 1, rx, mode == 'strict')['status']
                            for side in (1, -1))
                counts[bid if bid == ask else f'bid={bid},ask={ask}'] += 1

        data = result[arm] = dict(expected=expected, observed=observed,
                                  missing=expected-len(selected), explicit_gaps=len(selected)-observed,
                                  longest_gap=longest, duplicates=duplicates)
        for mode, counts in modes.items():
            data[mode] = dict(eligible=sum(counts.values()), two_sided=counts.pop('quoted', 0),
                              failures=dict(counts))
    return result
