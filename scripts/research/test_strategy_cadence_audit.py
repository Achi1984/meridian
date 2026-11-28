import unittest
from unittest.mock import patch
import strategy_cadence_audit as audit
from datetime import timedelta
from strategy_cadence_audit import at, classify, expected, report_window, observed_entry_expiries, measured_slots


class CadenceTests(unittest.TestCase):
    def test_intervals_in_full_day(self):
        start = at("2026-11-28T19:30:00Z")
        end = start + timedelta(days=1)
        for name, count in [("okx-fib-demo",96),("btc-compound-paper",24),("okx-rejection-paper",6)]:
            self.assertEqual(len(list(expected(name,start,end))), count)

    def test_does_not_credit_a_manual_success_or_double_count_a_slot(self):
        slots = [at("2026-11-28T19:03:00Z"),at("2026-11-28T19:18:00Z")]
        def run(n,event,minute):
            ts=f"2026-11-28T19:{minute:02d}:00Z"
            return dict(id=n,event=event,created_at=ts,run_started_at=ts,conclusion="success",status="completed")
        result=classify(slots,[run(1,"schedule",4),run(2,"schedule",5),run(3,"workflow_dispatch",19)])
        self.assertEqual(result["withSuccessfulSchedule"],1)
        self.assertEqual(result["withoutSchedule"],1)
        self.assertEqual(result["otherEvents"],{"workflow_dispatch":1})

    def test_latest_report_is_not_evidence_inside_an_earlier_window(self):
        start = at("2026-11-28T19:30:00Z")
        end = start + timedelta(days=1)
        self.assertEqual(report_window("2026-11-28T19:29:59Z",start,end),"before")
        self.assertEqual(report_window(start.timestamp()*1000,start,end),"within")
        self.assertEqual(report_window(end.timestamp()*1000,start,end),"after")

    def test_entry_expiry_counts_the_first_observation_per_signal(self):
        start = at("2026-11-28T19:00:00Z")
        end = start + timedelta(hours=1)
        stamp = int(start.timestamp()*1000)
        def trade(frame, *times):
            return {"frame":frame, "bar":12345, "decisions":[
                {"reason":"Einstiegsfenster abgelaufen","reportedAt":t} for t in times]}
        trades = [trade("4H",stamp+1000),trade("4H",stamp),trade("1H",stamp-1,stamp+1),
                  trade("15m",int(end.timestamp()*1000)),{"frame":"30m","bar":12345}]
        self.assertEqual(observed_entry_expiries(trades,start,end),
                         [{"frame":"4H","bar":12345,"firstReportedAt":stamp}])

    def test_before_first_main_run_is_separate_from_missing_starts(self):
        times = [at("2026-11-28T19:%02d:00Z"%m) for m in (3,18,33)]
        push = dict(event="push",id=1,created_at="2026-11-28T19:10:00Z")
        rows = classify(times,[push])["slots"]
        result = measured_slots(rows,[],[push])
        self.assertEqual((result["expected"],result["beforeEvidence"],result["withoutSchedule"]),(2,1,2))
        self.assertEqual(measured_slots(rows,[],[])["expected"],0)
        older = dict(push,created_at="2026-11-27T19:10:00Z")
        self.assertEqual(measured_slots(rows,[older],[])["expected"],3)
        run = dict(push,event="schedule",run_started_at=push["created_at"],conclusion="success")
        rows = classify(times,[run])["slots"]
        self.assertEqual(measured_slots(rows,[],[run])["withoutSchedule"],2)
        self.assertTrue(rows[0]["operatingEvidence"])

    def test_timing_and_conclusion_use_only_original_scheduled_attempt(self):
        created="2026-11-28T20:09:44Z"
        rerun=dict(id=12,event="schedule",created_at=created,run_attempt=2,conclusion="success")
        first=dict(status="completed",conclusion="failure",run_started_at=created)
        step=dict(name=audit.STRATEGY_STEPS["okx-short-filter"],started_at="2026-11-28T20:09:50Z",
                  completed_at="2026-11-28T20:09:54Z",conclusion="failure")
        jobs={"jobs":[dict(started_at="2026-11-28T20:09:46Z",steps=[step])]}
        with patch.object(audit,"read",side_effect=[first,jobs]) as read:
            original=audit.original_schedule("okx-short-filter",rerun)
        self.assertEqual(read.call_args_list[1].args[0],"/actions/runs/12/attempts/1/jobs")
        result=classify([at("2026-11-28T19:17:00Z")],[original])
        row=result["slots"][0]["runs"][0]
        self.assertEqual(result["withSuccessfulSchedule"],0)
        self.assertEqual((row["estimatedTriggerSeconds"],row["jobWaitSeconds"],row["strategySeconds"]),(3164,2,4))
        with patch.object(audit,"read",side_effect=OSError("unavailable")):
            self.assertEqual(audit.original_schedule("okx-short-filter",rerun)["status"],"unknown")
