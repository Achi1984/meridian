"""Read-only observer of the pinned historical *audit*, not the frozen strategy.

Run only against a private, isolated extraction of archive v2. Captures audit
lane zero (actual entries), never builds the 10,000 random paths. The original
source is not modified on disk. No files are written and no data are sent.
"""
import ast
import hashlib
import json
import math
from pathlib import Path

AUDIT = '9b397ec8e14d42e3c4478ef347863933ab949200ff2a3482b622f099f3efdb22'
MANIFEST = '38dfe7e84ad26a89ca4585f2bc28629bb194815fd88d1cba71cc16953bf67690'
STOP = 1796083200000


def _verified(path, digest):
    if path.is_symlink() or not path.is_file():
        raise ValueError(path.name)
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError(path.name)
    return raw


def _inputs(root):
    index = json.loads(_verified(root/'archive_manifest.json', MANIFEST))
    if index['cutoff_exclusive_ms'] != STOP:
        raise ValueError('cutoff')
    expected = {'archive_manifest.json'}
    for item in index['files']:
        name = item['source']
        if item['last_ms'] >= STOP:
            raise ValueError('time')
        expected.add(name)
        _verified(root/name, item['extract_sha256'])
        if name.endswith('.zip'):
            side = name[:-4]+'.sha256' if '/metrics-' in name else name+'.CHECKSUM'
            expected.add(side)
    actual = set()
    for path in root.rglob('*'):
        if path.is_symlink():
            raise ValueError('unexpected link')
        if not path.is_dir():
            actual.add(path.relative_to(root).as_posix())
    if actual != expected:
        raise ValueError('unexpected archive layout')


class _Observe(ast.NodeTransformer):
    # Line numbers refer only to AUDIT. Hooks record pre-existing variables.
    AFTER = {
        118: '_quotes[s] = (p.copy(), f.copy())',
        271: '_signals.extend((int(t), "ALGO") for t, *_ in orders)\n'
             '_signals.extend((int(t+Q), S[k]) for t,k in zip(ds,idx) if k>=0)',
        313: 'if coins[0]>=0:\n'
             '    _rotation(bp,t,t+D,S[coins[0]],i,size[0],sales[t+D][-1][2][0])',
        326: '_algo(bp,t,u,qty[0]*10,x,sales[u][-1][2][0])',
        332: '_reconcile(bp,obs)',
    }

    def __init__(self, signals_only):
        self.signals_only = signals_only

    def visit(self, node):
        if not isinstance(node, ast.stmt):
            return super().visit(node)
        line = node.lineno
        if line >= 358 or line in (273, 276, 277, 331, 333):
            return None  # script entrypoint, random controls and summary only
        if line == 6:
            return ast.parse('R = _root').body
        if line == 272:
            return ast.parse('n = 1').body
        if line == 225:
            return [*ast.parse('_fills[t+5*M,t+j*M] = (y,f)').body, node]
        out = super().visit(node)
        if line in self.AFTER:
            hooks = ast.parse(self.AFTER[line]).body
            if line == 271 and self.signals_only:
                hooks.append(ast.Return(value=None))
            return [out, *hooks]
        return out


def _capture(root, source, early, signals_only):
    if not __debug__ or type(early) is not bool:
        raise ValueError('requires assertions and explicit historical window')
    raw = _verified(Path(source), AUDIT)
    root = Path(root)
    _inputs(root)
    quotes, fills, intents, results = {}, {}, [], {7: [], 14: []}

    def append(bp, t, u, symbol, qty, x, y, cost, net):
        if not 1640995200000 <= t < u < STOP or qty <= 0:
            raise ValueError('invalid leg')
        # Reconstruct the fee and funding components from observed fills.
        # net is taken verbatim from the audit's queued accounting entry.
        fees = qty*(x+y)*bp/10000
        funding = qty*cost
        if not math.isclose(net, qty*(y-x)-fees-funding, rel_tol=0, abs_tol=1e-8):
            raise ValueError('leg identity')
        results[bp].append(dict(entry=int(t), exit=int(u), symbol=symbol,
                                qty=float(qty), price_in=float(x), price_out=float(y),
                                fees=float(fees), funding=float(funding), net=float(net)))

    def rotation(bp, t, u, symbol, i, size, net):
        p, f = quotes[symbol]
        append(bp, t, u, symbol, size/p[i], p[i], p[i+1], f[i+1]-f[i], net)

    def algo(bp, t, u, qty, x, net):
        y, cost = fills[t, u]
        append(bp, t, u, 'ALGO', qty, x, y, cost, net)

    def reconcile(bp, obs):
        if abs(math.fsum(row['net'] for row in results[bp])-obs) > 1e-8:
            raise ValueError('ledger total')

    tree = _Observe(signals_only).visit(ast.parse(raw))
    ns = dict(_root=root, _signals=intents, _quotes=quotes, _fills=fills,
              _rotation=rotation, _algo=algo, _reconcile=reconcile, print=lambda *_a, **_kw: None)
    exec(compile(ast.fix_missing_locations(tree), '<pinned audit observer>', 'exec'), ns)
    ns['test'](early)
    for rows in results.values():
        rows.sort(key=lambda r: (r['exit'], r['symbol'], r['entry']))
    return sorted(intents), results


def signals(root, source, early):
    """All pre-admission intents, timestamps are planned entry times in UTC ms."""
    return _capture(root, source, early, True)[0]


def observe(root, source, early):
    """Exit legs by fee scenario. Fees include both sides, funding is signed cost."""
    return _capture(root, source, early, False)[1]
