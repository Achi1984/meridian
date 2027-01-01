"""Offline timestamp countercheck for #3788. Never a fill or execution approval.

Selection and source/trigger checks are independent of QF111's quote selector.
Only the existing QF101 depth-format validator is reused.
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'qf101'))
from depth import MIN, SPEC, _levels


def first_book(model, books, arm):
    """Bind the first post-receipt request to its triggering QF81 row.

    Strict UTC minute only. Select before validating provenance so an invalid
    first request cannot be replaced by a later, better sample.
    """
    result = dict(status='invalid_model', request=None, asof=None,
                  received=None, fill=None)
    try:
        source, slot, start = model['source'], model['ms'], model['start']
        known = model['arms'][arm]['received']
        if (arm not in SPEC or not isinstance(source, str) or not source.strip()
                or any(type(t) is not int for t in (slot, start, known))
                or slot < 0 or slot % MIN or not slot <= start <= known < slot + MIN
                or 'gap' in model['arms'][arm]):
            return result
    except (KeyError, TypeError, AttributeError):
        return result

    result['status'] = 'no_book'
    try:
        candidates = []
        for row in books:
            book = row['obs'].get(SPEC[arm][0] + ':book')
            if book is None:
                continue
            request = book['request']
            if type(request) is not int:
                raise ValueError('unknown request clock')
            if known < request < slot + MIN:
                candidates.append((request, row, book))
        if not candidates:
            return result
        request = min(candidate[0] for candidate in candidates)
        first = [candidate for candidate in candidates if candidate[0] == request]
        _, row, book = first[0]
        result['request'] = request
        if any(candidate[1] != row for candidate in first[1:]):
            raise ValueError('conflicting first samples')
        if (type(row['schema']) is not int or row['schema'] != 1
                or row['source'] != source
                or any(type(row[k]) is not int for k in ('ms', 'trigger', 'start'))
                or row['ms'] != slot or row['trigger'] != slot
                or not slot <= row['start'] <= request
                or 'gap' in book
                or any(type(book[k]) is not int for k in ('asof', 'received'))
                or not request <= book['received'] < slot + MIN
                or not known < book['asof'] <= book['received']):
            raise ValueError('invalid first sample')
        asks, bids = _levels(book, 'asks'), _levels(book, 'bids')
        if bids[0][0] >= asks[0][0]:
            raise ValueError('crossed book')
        return dict(result, status='synchronized', asof=book['asof'],
                    received=book['received'])
    except (KeyError, TypeError, ValueError, AttributeError, ArithmeticError, IndexError):
        return dict(result, status='invalid_book')
