import contextlib
import copy
import datetime
import io
from pathlib import Path
import re
import unittest
from unittest.mock import patch

import btc_carry_book_observer as observer
import btc_funding_carry as carry
import publish_btc_carry_books as publisher


WORKFLOW = Path(__file__).resolve().parents[2] / ".github/workflows/wallet-paper.yml"
DECISION_CRONS = {f"42 0,8,16 {day} {month} *" for day, month in
                  (("29-30", "11"), ("1-30", "12"))}
REFERENCE_CRONS = {f"2 2,10,18 {day} {month} *" for day, month in
                   (("29-30", "11"), ("1-30", "12"))}


def cron_values(field):
    values = set()
    for item in field.split(","):
        if "-" in item:
            first, last = map(int, item.split("-"))
            values.update(range(first, last + 1))
        else:
            values.add(int(item))
    return values


def matches(cron, when):
    fields = cron.split()
    return all(field == "*" or value in cron_values(field)
               for field, value in zip(fields[:4],
                                       (when.minute, when.hour, when.day, when.month)))


def reference(slot):
    return {"slot": slot, "action": "idle", "quantityBtc": 0,
            "spotInstrument": observer.SPOT, "swapInstrument": observer.SWAP,
            "spotOpen": 100, "swapOpen": 100}


class ScheduleTest(unittest.TestCase):
    def test_wallet_cadence_and_event_specific_carry_jobs(self):
        workflow = WORKFLOW.read_text(encoding="utf-8")
        schedules = re.findall(r"^    - cron: '([^']+)'$", workflow, re.M)
        self.assertEqual(len(schedules), 13)
        start = datetime.datetime(2026, 1, 1)
        for day in range(730):
            date = start + datetime.timedelta(days=day)
            in_calendar = ((date.month == 11 and date.day >= 29)
                           or (date.month == 12 and date.day <= 30))
            for hour in range(24):
                for minute in (2, 22, 42):
                    when = date.replace(hour=hour, minute=minute)
                    matched = [cron for cron in schedules if matches(cron, when)]
                    self.assertEqual(len(matched), 1, when)
                    self.assertEqual(matched[0] in DECISION_CRONS | REFERENCE_CRONS,
                                     in_calendar and ((minute == 42 and hour in (0, 8, 16))
                                                      or (minute == 2 and hour in (2, 10, 18))),
                                     when)
        for cron in DECISION_CRONS | REFERENCE_CRONS:
            self.assertIn("github.event.schedule == '" + cron + "'", workflow)
        self.assertIn("github.event_name == 'schedule'", workflow)
        self.assertIn("group: wallet-paper-forward", workflow)
        self.assertIn("group: btc-carry-public-books", workflow)
        self.assertNotRegex(workflow, r"(?m)^concurrency:")
        carry_job = workflow.split("  carry-public-books:", 1)[1]
        self.assertIn("github.ref == 'refs/heads/main'", carry_job)
        self.assertIn("github.event_name == 'workflow_dispatch'", carry_job)
        self.assertIn("os.environ.get(\"GITHUB_EVENT_NAME\")",
                      Path(publisher.__file__).read_text(encoding="utf-8"))
        self.assertIn(f"timeout-minutes: {publisher.JOB_BUDGET // 60_000}", carry_job)

    def test_workflow_dispatch_is_limited_to_cron_aligned_windows(self):
        def instant(value):
            return int(datetime.datetime.fromisoformat(value).replace(
                tzinfo=datetime.timezone.utc).timestamp() * 1000)

        for value in ("2026-11-29T00:42:00", "2026-12-02T00:51:59",
                      "2026-12-02T02:02:00", "2026-12-30T18:11:59"):
            with self.subTest(value=value):
                self.assertTrue(publisher.dispatch_window_open(instant(value)))
        for value in ("2026-11-29T00:41:59", "2026-12-02T00:52:00",
                      "2026-12-02T02:12:00", "2026-12-31T02:02:00",
                      "2026-12-02T01:42:00"):
            with self.subTest(value=value):
                self.assertFalse(publisher.dispatch_window_open(instant(value)))
        with patch.object(publisher, "now_ms", return_value=instant("2026-12-02T00:52:00")), \
                patch.object(publisher, "restore") as restore, \
                contextlib.redirect_stdout(io.StringIO()):
            publisher.run("owner/repo", "workflow_dispatch")
        restore.assert_not_called()

    def test_dispatch_after_first_deadline_persists_missed_slot_once(self):
        instant = int(datetime.datetime(2026, 12, 2, 2, 2, tzinfo=datetime.timezone.utc).timestamp() * 1000)
        state = observer.new_journal(instant)
        state["references"] = {}
        with patch.object(publisher, "restore", return_value=("head", {}, state)), \
                patch.object(publisher, "publish", return_value=("head", {})), \
                patch.object(publisher, "now_ms", return_value=instant), \
                patch.object(observer, "references", return_value={}), \
                contextlib.redirect_stdout(io.StringIO()):
            publisher.run("owner/repo", "workflow_dispatch")
            publisher.run("owner/repo", "workflow_dispatch")
        self.assertEqual(len(state["slots"]), 1)
        self.assertEqual(state["slots"][0]["slot"], observer.FIRST_EXPECTED_SLOT)
        self.assertEqual(state["slots"][0]["status"], "missed")
        self.assertEqual(state["slots"][0]["reason"], "cohort not armed before slot")

    def test_absolute_runtime_guard_blocks_later_annual_triggers(self):
        begin = carry.START - 16 * carry.HOUR
        end = publisher.RECOVERY_END
        self.assertEqual(end, int(datetime.datetime(2026, 12, 31, tzinfo=datetime.timezone.utc)
                                  .timestamp() * 1000))
        final = carry.END + carry.HOUR
        state = observer.new_journal(final - 120_001, start=final)
        state["armedAt"] = state["createdAt"] + 1
        state["slots"] = [{"slot": final, "status": "missed", "reason": "late"}]
        state["references"] = {str(final): reference(final)}
        with patch.object(publisher, "restore", return_value=("h", {}, state)) as restore, \
                patch.object(publisher, "publish") as publish, \
                patch.object(observer, "references") as refresh, \
                patch.object(publisher, "now_ms") as clock, \
                contextlib.redirect_stdout(io.StringIO()):
            for now in (begin - 1, end - publisher.JOB_BUDGET, end,
                        begin + 365 * 24 * carry.HOUR):
                clock.return_value = now
                publisher.run("owner/repo")
            restore.assert_not_called()
            for now in (begin, carry.END + 2 * carry.HOUR, end - publisher.JOB_BUDGET - 1):
                clock.return_value = now
                publisher.run("owner/repo")
            self.assertEqual(restore.call_count, 3)
            publish.assert_not_called()
            refresh.assert_not_called()

    def test_waits_for_decision_without_waiting_for_other_cadence(self):
        slot = carry.START + carry.HOUR
        state = observer.new_journal(slot - 120_001, start=slot)
        state["armedAt"] = state["createdAt"] + 1
        state["references"] = {}
        times = iter((slot - 18 * 60_000, slot - 18 * 60_000,
                      slot - 18 * 60_000, slot, slot))
        with patch.object(publisher, "restore", return_value=("h", {}, state)), \
                patch.object(publisher, "publish", return_value=("h", {})), \
                patch.object(publisher, "now_ms", side_effect=lambda: next(times)), \
                patch.object(publisher.time, "sleep") as sleep, \
                patch.object(observer, "advance") as advance, \
                patch.object(observer, "references") as references, \
                contextlib.redirect_stdout(io.StringIO()):
            publisher.run("owner/repo")
        sleep.assert_called_once_with(18 * 60)
        self.assertEqual([call.args[1] for call in advance.call_args_list],
                         [slot - 18 * 60_000, slot])
        references.assert_not_called()

    def test_publication_crossing_slot_still_captures_once(self):
        slot = carry.START + carry.HOUR
        state = observer.new_journal(slot - 120_001, start=slot)
        state["armedAt"] = state["createdAt"] + 1
        state["references"] = {}
        real_advance = observer.advance
        pair = tuple({"instrument": symbol, "observedAt": slot + 100,
                      "raw": {"ts": str(slot + 100), "bids": [["99", "1"]],
                              "asks": [["101", "1"]]}}
                     for symbol in (observer.SPOT, observer.SWAP)) + ({"valid": True},)
        with patch.object(publisher, "restore", return_value=("h", {}, state)), \
                patch.object(publisher, "publish", return_value=("h", {})), \
                patch.object(publisher, "now_ms",
                             side_effect=[slot - 1000, slot - 1, slot + 100, slot + 101, slot + 102]), \
                patch.object(observer, "advance", side_effect=lambda journal, now:
                             real_advance(journal, now, lambda: pair)), \
                contextlib.redirect_stdout(io.StringIO()):
            publisher.run("owner/repo")
        self.assertEqual(len(state["slots"]), 1)
        self.assertEqual(state["slots"][0]["status"], "eligible")

    def test_final_reference_retries_after_late_gap_without_backdating(self):
        final = carry.END + carry.HOUR
        state = observer.new_journal(final - 2 * carry.PERIOD - 120_001, start=final - 2 * carry.PERIOD)
        state["armedAt"] = state["createdAt"] + 1
        state["references"] = {}
        saved = []

        def publish(repo, head, source, journal):
            saved.append(copy.deepcopy(journal))
            return "h", {}

        refs = {slot: reference(slot) for slot in
                range(state["start"], final + 1, carry.PERIOD)}
        real_advance = observer.advance
        def advance(journal, now):
            return real_advance(journal, now, lambda: self.fail("late or post-end fetch"))

        with patch.object(publisher, "restore", return_value=("h", {}, state)), \
                patch.object(publisher, "publish", side_effect=publish), \
                patch.object(publisher, "now_ms", return_value=carry.END + 2 * carry.HOUR), \
                patch.object(observer, "advance", side_effect=advance), \
                patch.object(observer, "references", side_effect=[ValueError("not ready"), refs]) as refresh, \
                contextlib.redirect_stdout(io.StringIO()):
            publisher.run("owner/repo")
            self.assertEqual(len(state["slots"]), 3)
            self.assertTrue(all(record["status"] == "missed" for record in state["slots"]))
            self.assertEqual(state["references"], {})
            publisher.run("owner/repo")
            published_count = len(saved)
            publisher.run("owner/repo")

        self.assertEqual(refresh.call_count, 2)
        self.assertEqual(len(saved), published_count)
        self.assertEqual(len(state["slots"]), 3)
        self.assertEqual(state["slots"][-1]["slot"], final)
        self.assertEqual(state["references"][str(final)], refs[final])
        self.assertEqual(saved[-1]["references"][str(final)], refs[final])

    def test_final_reference_waits_for_confirmation(self):
        final = carry.END + carry.HOUR
        state = observer.new_journal(final - 120_001, start=final)
        state["armedAt"] = state["createdAt"] + 1
        state["slots"] = [{"slot": final, "status": "missed", "reason": "late"}]
        state["references"] = {}
        with patch.object(publisher, "restore", return_value=("h", {}, state)), \
                patch.object(publisher, "publish", return_value=("h", {})), \
                patch.object(publisher, "now_ms", return_value=carry.END + 2 * carry.HOUR - 1), \
                patch.object(observer, "references") as refresh, \
                contextlib.redirect_stdout(io.StringIO()):
            publisher.run("owner/repo")
        refresh.assert_not_called()
        self.assertEqual(state["references"], {})


if __name__ == "__main__":
    unittest.main()
