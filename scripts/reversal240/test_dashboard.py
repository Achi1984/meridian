import json
from pathlib import Path
import tempfile
import unittest
from dashboard import BOTS, BAR, build, measure

NOW = 1797845400000 + BAR


def snapshot(name, t=NOW, net=0):
    version, minutes, start = BOTS[name]
    return dict(market=name.split('-')[0].upper()+'-USDT-SWAP', version=version,
                minutes=minutes, mode='paper', live=False, initial=1000, start=start,
                next=t, observed_until=t, equity=1000+net, closed=1, net=net, position=None)


class DashboardTests(unittest.TestCase):
    def test_isolation(self):
        for name in BOTS:
            s = snapshot(name)
            h, cells = measure(name, s, {}, NOW)
            self.assertEqual(h['first'], NOW)
            self.assertEqual(cells[0], 'aktuell')
            for invalid in [dict(s, live=True), dict(s, start=0), dict(s, equity=0),
                            dict(s, version='other'), dict(s, minutes=15)]:
                with self.assertRaises(ValueError):
                    measure(name, invalid, h, NOW)

    def test_drawdown(self):
        name = 'algo-120'
        h, _ = measure(name, snapshot(name), {}, NOW)
        down = snapshot(name, NOW+BAR, -100)
        h, cells = measure(name, down, h, NOW+BAR)
        self.assertEqual(h['worst'], 10)
        self.assertEqual(measure(name, down, h, NOW+BAR)[0], h)
        with self.assertRaises(ValueError):
            measure(name, snapshot(name), h, NOW+BAR)
        h, cells = measure(name, snapshot(name, NOW+2*BAR, 100), h, NOW+2*BAR)
        self.assertEqual(cells[6:8], ['0.00 %', '10.00 %'])

    def test_open(self):
        s = snapshot('icp-240')
        s.update(position=dict(at=NOW-BAR, qty=10, entry=100, entry_fee=.7, funding=.2),
                 mark=99, equity=988.407)
        h, cells = measure('icp-240', s, {}, NOW)
        self.assertEqual(cells[5], 'Long')

    def test_files(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            state = root/'ledgers'/'icp-paper'/'state.json'
            state.parent.mkdir(parents=True)
            data = snapshot('icp-paper')
            del data['minutes']
            state.write_text(json.dumps(data))
            page = build(root, NOW+5*BAR)
            self.assertIn('| veraltet |', page)
            self.assertEqual(page.count('| fehlt |'), 5)
            previous = (root/'board/history.json').read_text()
            state.write_text('broken')
            self.assertIn('ungeprüft', build(root, NOW+6*BAR))
            self.assertEqual((root/'board/history.json').read_text(), previous)
