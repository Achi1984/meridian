"""Offline cross-check of two existing findings. No market data or promotion path."""
import json
from pathlib import Path


# Independently checked against the source PRs and their referenced inputs.
# A PR replay, a different fee level or an omitted pair is not a new hypothesis.
PINS = {
    3157: (3153, '074264d7330e46521fd005f8fd3ead92b9a5c368',
           'dd4bc703fadce32cab239dc91b1f069a32ea2d3f', 'monitoring', 'hold', 'closed_pairs', 8),
    3159: (3158, 'ef6b91b895bf61fd64756ce14a8729d79103bc62',
           '11e656e84bd009eec7d8b07098c51e62484a387d', 'synthetic', 'reject', 'synthetic_cases', 72),
}


def _unique_fields(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError('duplicate JSON field')
    return obj


def _text(value):
    return isinstance(value, str) and bool(value.strip())


def _index(rows):
    if not isinstance(rows, list) or len(rows) != len(PINS):
        raise ValueError('expected one record per source')
    indexed = {}
    for row in rows:
        source = row.get('source') if isinstance(row, dict) else None
        if type(source) is not int or source not in PINS or source in indexed:
            raise ValueError('missing, unknown or duplicate source')
        indexed[source] = row
    return indexed


def validate(registry, reviews):
    if (not isinstance(registry, dict) or set(registry) != {'inventory_issue', 'scope', 'open_coverage', 'entries'}
            or registry['inventory_issue'] != 3030 or registry['scope'] != 'partial'
            or not _text(registry['open_coverage'])):
        raise ValueError('only the partial inventory for #3030 is supported')
    report = _index(reviews)
    entries = _index(registry['entries'])
    fields = {'source', 'lead_issue', 'commit', 'input_commit', 'kind', 'rule',
              'variants', 'controls', 'costs', 'coverage', 'decision', 'reason'}
    for source, row in entries.items():
        coverage = row.get('coverage')
        if (set(row) != fields or not isinstance(coverage, dict)
                or set(coverage) != {'unit', 'count', 'detail'}
                or type(coverage['count']) is not int or type(row['lead_issue']) is not int):
            raise ValueError(f'#{source} incomplete registry entry')
        pin = (row['lead_issue'], row['commit'], row['input_commit'], row['kind'],
               row['decision'], coverage['unit'], coverage['count'])
        if pin != PINS[source]:
            raise ValueError(f'#{source} evidence or decision differs from the reviewed record')
        review = report[source]
        if (set(review) != {'source', 'kind', 'rule', 'decision', 'finding', 'gap'}
                or any(review.get(k) != row[k] for k in ('kind', 'rule', 'decision'))):
            raise ValueError(f'#{source} disagrees with review.json')
        if not all(map(_text, (row['rule'], row['reason'], row['costs'], coverage['detail'],
                               review.get('finding'), review.get('gap')))):
            raise ValueError(f'#{source} missing rationale or evidence')
        variants, controls = row['variants'], row['controls']
        if (not isinstance(variants, list) or len(variants) != 1
                or not isinstance(controls, list) or len(controls) != (1 if source == 3157 else 2)
                or not all(map(_text, variants + controls))
                or len({v.strip().casefold() for v in variants + controls}) != 1 + len(controls)):
            raise ValueError(f'#{source} incomplete or duplicate variants')
    return registry


def load_registry():
    def read(name):
        return json.loads(Path(__file__).with_name(name).read_text(encoding='utf-8'),
                          object_pairs_hook=_unique_fields)
    return validate(read('registry.json'), read('review.json'))


if __name__ == '__main__':
    register = load_registry()
    print('## Versuchsregister · Teilbestand für #3030')
    print(register['open_coverage'])
    for entry in register['entries']:
        decision = 'zurückgestellt' if entry['decision'] == 'hold' else 'verworfen'
        print(f"\n- **{entry['rule']}** · #{entry['lead_issue']} → PR #{entry['source']} "
              f"({entry['commit'][:8]}) · {decision}. {entry['coverage']['detail']} {entry['reason']}")
    print('\nKeine Handelsfreigabe.')
