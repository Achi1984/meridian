"""ECO67/68. Independent processes, disposable databases, synthetic receipts only."""
import multiprocessing as mp
import os
from pathlib import Path
import tempfile
import unittest

from durable70 import create, snapshot, submit


UNIT = 1_001_400
BUDGET = 10 * UNIT
RESERVE = ['reserve', 1, 10, 10_000, 14]
FILL = ['fill', 1, 1, 9001, 10_000, 3, 14]
TERMINAL = ['terminal', 1, [1, 3, 3_000_000, 4200]]
JOURNAL = ['journal', 1, [[1, 9001, 10_000, 3, 14]]]
CTX = mp.get_context('spawn')


def crash(path, event, stage):
    def cut(when):
        if when == stage:
            os._exit(73)
    submit(path, event, hook=cut)


def race(path, event, barrier, replies):
    barrier.wait(timeout=20)
    replies.put(submit(path, event))


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / 'synthetic.db'
        create(self.path, BUDGET)

    def state(self, count, held, spent):
        s = snapshot(self.path)
        self.assertFalse(s['blocked'])
        self.assertEqual((s['count'], s['held'], s['spent'], s['available']),
                         (count, held * UNIT, spent * UNIT, (10-held-spent) * UNIT))

    def children(self, processes, expected_exit):
        started = []
        try:
            for child in processes:
                child.start()
                started.append(child)
            for child in started:
                child.join(30)
                self.assertEqual(child.exitcode, expected_exit)
        finally:
            for child in started:
                if child.is_alive():
                    child.kill()
                child.join()
                child.close()

    def concurrent(self, events):
        barrier = CTX.Barrier(len(events))
        replies = CTX.Queue()
        try:
            jobs = [CTX.Process(target=race, args=(self.path, e, barrier, replies))
                    for e in events]
            self.children(jobs, 0)
            return sorted(replies.get(timeout=5) for _ in jobs)
        finally:
            replies.close()
            replies.join_thread()

    def test_same_intent_and_fill_races(self):
        expected = ['DUPLICATE'] * 3 + ['NEW']
        self.assertEqual(self.concurrent([RESERVE] * 4), expected)
        self.state(1, 10, 0)
        self.assertEqual(self.concurrent([FILL] * 4), expected)
        self.state(2, 7, 3)

    def test_competing_reservations_cannot_spend_twelve_lots(self):
        events = [['reserve', k, 3, 10_000, 14] for k in range(1, 5)]
        self.assertEqual(self.concurrent(events), ['NEW'] * 4)
        self.state(4, 10, 0)
        for event in events:
            self.assertEqual(submit(self.path, event), 'DUPLICATE')
        self.state(4, 10, 0)

    def test_terminal_and_independent_journal_race(self):
        for event in (RESERVE, FILL):
            submit(self.path, event)
        self.assertEqual(self.concurrent([TERMINAL, JOURNAL] * 2),
                         ['DUPLICATE', 'DUPLICATE', 'NEW', 'NEW'])
        self.state(4, 0, 3)

    def replay_crashes(self, stage):
        states = [(0, 0, 0), (1, 10, 0), (2, 7, 3), (3, 7, 3), (4, 0, 3)]
        committed = stage == 'after_commit'
        for i, event in enumerate([RESERVE, FILL, TERMINAL, JOURNAL]):
            with self.subTest(stage=stage, event=event[0]):
                self.children([CTX.Process(target=crash, args=(self.path, event, stage))], 73)
                self.state(*states[i + int(committed)])
                self.assertEqual(submit(self.path, event), 'DUPLICATE' if committed else 'NEW')
                self.assertEqual(submit(self.path, event), 'DUPLICATE')
                self.state(*states[i+1])

    def test_crash_before_commit(self):
        self.replay_crashes('before_commit')

    def test_crash_after_commit_before_acknowledgement(self):
        self.replay_crashes('after_commit')


if __name__ == '__main__':
    unittest.main()
