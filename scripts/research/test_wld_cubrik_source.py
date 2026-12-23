import json
import unittest

from wld_cubrik_source import MAX_CHARS, build
from wld_gate_replay import CHANNEL, STEP

START = 1797012000000  # 2026-12-11T18:00Z


def forward(next_ms, ledger=(), position=None):
    return dict(start_ms=START, next_ms=next_ms, signals=len(ledger), pending=None,
                accounts={"baseline": dict(net=sum(t["net"] for t in ledger),
                                           ledger=list(ledger), position=position)})


def bars(end):
    return [[t, 0.2, 0.21, 0.19, 0.2, 1000.0] for t in range(START - CHANNEL * STEP, end, STEP)]


class CubrikSource(unittest.TestCase):
    def test_full_history_settlements_and_reference(self):
        end = START + 10 * STEP
        trade = dict(signal_ms=START + STEP, side=-1, entry_ms=START + STEP,
                     exit_bar_ms=START + 4 * STEP, entry_fill=0.1996, exit_fill=0.2037,
                     reason="stop", net=-2.2376567745)
        position = dict(side=1, entryAt=START + 6 * STEP, entryFill=0.2058, stop=0.2017, target=0.2182)
        funding = {START - STEP: (0.1, 0.2), START + 4 * STEP: (-2.37e-05, 0.2026), end: (0.0, 0.2)}
        block = build(forward(end, [trade], position), bars(end), funding)
        self.assertEqual(len(block["bars"]), CHANNEL + 10)
        self.assertEqual(block["bars"][0][0], START - CHANNEL * STEP)
        self.assertEqual(len(block["bars"][0]), 5)  # volume is not part of the rule set
        # Only settlements inside [start, end) are delivered, rates kept as exact strings.
        self.assertEqual([s["ts"] for s in block["settlements"]], [START + 4 * STEP])
        self.assertEqual(block["settlements"][0]["realizedRate"], "-2.37e-05")
        ref = block["meridianReference"]
        self.assertEqual(ref["signals"], 1)
        self.assertEqual(ref["trades"][0]["reason"], "stop")
        self.assertEqual(ref["position"]["side"], 1)
        self.assertEqual(block["throughExclusive"], end)

    def test_gap_in_bars_is_rejected(self):
        end = START + 4 * STEP
        rows = bars(end)
        del rows[CHANNEL + 1]
        with self.assertRaises(ValueError):
            build(forward(end), rows, {})

    def test_missing_warmup_is_rejected(self):
        end = START + 4 * STEP
        with self.assertRaises(ValueError):
            build(forward(end), bars(end)[1:], {})

    def test_oversized_block_is_rejected_not_truncated(self):
        end = START + 1000 * STEP
        with self.assertRaises(ValueError):
            build(forward(end), bars(end), {})
        self.assertLess(len(json.dumps(build(forward(START + 60 * STEP), bars(START + 60 * STEP), {}))),
                        MAX_CHARS)


if __name__ == "__main__":
    unittest.main()


class ArchiveTransport(unittest.TestCase):
    def test_long_archive(self):
        import tempfile
        from pathlib import Path
        from wld_cubrik_source import archive, pages, publish, reassemble
        end = START + 1200 * STEP
        rates = {START: (-.00003, .23)}
        state, rows = forward(end), bars(end)
        data = archive(state, rows, rates)
        parts = list(pages(data))
        self.assertGreater(len(parts), 1)
        self.assertTrue(all(len(p) <= MAX_CHARS for p in parts))
        self.assertEqual(reassemble(parts), data)
        self.assertEqual(len(data["bars"]), 1200 + CHANNEL)
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'source.json'
            publish(path, state, rows, rates)
            self.assertEqual(json.loads(path.read_text()), data)
        for bad in ([], parts[1:], parts[::-1], parts + [parts[-1]], [*parts[:-1], parts[-1]+'!']):
            with self.assertRaises(ValueError):
                reassemble(bad)

    def test_gap_in_archive(self):
        from wld_cubrik_source import archive
        end = START + 1200 * STEP
        rows = bars(end)
        del rows[400]
        with self.assertRaises(ValueError):
            archive(forward(end), rows, {})
