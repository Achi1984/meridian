import unittest
from unittest.mock import patch

from wld_model_packets import ADMISSION_CLOSE, HALF_HOUR, publish


class MemoryArchive:
    def __init__(self):
        self.files = {}

    def get(self, name):
        return self.files.get(name), "old" if name in self.files else None

    def put(self, name, value, prior_sha=None):
        assert name not in self.files or (name == "latest.json" and prior_sha == "old")
        self.files[name] = value


def candles(begin, end):
    return [[t, 1, 2, 0.5, 1.5, 7] for t in range(begin, end, HALF_HOUR)]


class Packets(unittest.TestCase):
    @patch("wld_model_packets.completed_bars", side_effect=candles)
    def test_restart_after_partial_delivery_and_catchup(self, fetch):
        archive = MemoryArchive()
        close = ADMISSION_CLOSE
        publish(archive, close)
        first = archive.files[f"{close}.json"]
        self.assertEqual(len(first["bars"]), 49)
        self.assertEqual(first["bars"][-1][0], close - HALF_HOUR)
        del archive.files["latest.json"]  # Packet persisted, cursor write failed.
        publish(archive, close + 2 * HALF_HOUR)
        self.assertEqual(first, archive.files[f"{close}.json"])
        self.assertEqual(len(archive.files), 4)
        self.assertEqual(archive.files["latest.json"]["signalClose"], close + 2 * HALF_HOUR)
        publish(archive, close + 2 * HALF_HOUR + 100)
        self.assertEqual(fetch.call_count, 2)

    @patch("wld_model_packets.completed_bars", side_effect=candles)
    def test_conflict_prevents_cursor_advance(self, _):
        archive = MemoryArchive()
        archive.files[f"{ADMISSION_CLOSE}.json"] = {"changed": True}
        with self.assertRaisesRegex(ValueError, "revision"):
            publish(archive, ADMISSION_CLOSE)
        self.assertNotIn("latest.json", archive.files)
