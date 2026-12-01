#!/usr/bin/env python3
import hashlib
import json
import os
import runpy
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"research"))

import low_volatility_rank_weighted_v2_prospective as p
import low_volatility_rank_weighted_v2_coverage as coverage


def git_blob_sha(path):
    body=Path(path).read_bytes()
    return hashlib.sha1(f"blob {len(body)}\0".encode()+body).hexdigest()


def coverage_manifest(cohort,**values):
    return {
        "cohortId":cohort["cohortId"],
        "ruleset":cohort["ruleset"],
        "prospectiveStart":cohort["startMs"],
        "warmupStart":cohort["warmupStartMs"],
        **values,
    }


def git(repo,*args):
    return subprocess.run(
        ["git","-C",str(repo),*args],
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()


class ProspectiveV2Tests(unittest.TestCase):
    def test_frozen_lineage_is_exact(self):
        self.assertEqual(
            git_blob_sha(ROOT/"research"/"low_volatility_rank_weighted_v2.py"),
            p.PARENT_V2_ENGINE_BLOB
        )
        self.assertEqual(
            git_blob_sha(ROOT/"research"/"LOW-VOLATILITY-RANK-WEIGHTED-V2-HOLDOUT-EVIDENCE.md"),
            p.HOLDOUT_EVIDENCE_BLOB
        )
        self.assertEqual(
            git_blob_sha(ROOT/"research"/"results"/"low-volatility-rank-weighted-v2-holdout-frozen-summary.json"),
            p.HOLDOUT_SUMMARY_BLOB
        )
        self.assertEqual(
            git_blob_sha(ROOT/"research"/"LOW-VOLATILITY-RANK-WEIGHTED-V2-PROSPECTIVE-REVIEW-PREREGISTRATION.md"),
            p.PROSPECTIVE_PREREGISTRATION_BLOB
        )
        self.assertEqual(
            git_blob_sha(ROOT/"research"/"LOW-VOLATILITY-RANK-WEIGHTED-V2-PROSPECTIVE-START-AUTHORIZATION.md"),
            p.PROSPECTIVE_START_AUTHORIZATION_BLOB
        )
        summary=p.verify_frozen_lineage()
        self.assertEqual(summary["decision"],"HOLDOUT_PASS_PROSPECTIVE_PAPER_REVIEW_ONLY")

    def test_start_and_gate_end_are_frozen_before_any_outcome(self):
        self.assertEqual(p.PROSPECTIVE_START,1791590400000)
        self.assertEqual(p.GATE_END,1798848000000)
        self.assertEqual(p.MIN_COMPLETED_OBSERVATIONS,12)
        self.assertEqual(p.GATE_END-p.PROSPECTIVE_START,12*p.WEEK)

    def test_saturday_cutoff_is_utc_saturday_midnight(self):
        # 2026-10-03T17:00Z -> 2026-10-03T00:00Z
        self.assertEqual(p.saturday_cutoff(1791046800000),1790985600000)
        # 2026-10-09T12:00Z -> prior Saturday 2026-10-03T00:00Z
        self.assertEqual(p.saturday_cutoff(1791547200000),1790985600000)
        # 2026-10-10T00:15Z -> new Saturday boundary
        self.assertEqual(p.saturday_cutoff(1791591300000),1791590400000)

    def test_completed_anchors_are_strictly_post_start_outcomes(self):
        self.assertEqual(p.completed_anchors(p.PROSPECTIVE_START),[])
        self.assertEqual(p.completed_anchors(p.PROSPECTIVE_START+p.WEEK),[p.PROSPECTIVE_START])
        xs=p.completed_anchors(p.GATE_END)
        self.assertEqual(len(xs),12)
        self.assertEqual(xs[0],p.PROSPECTIVE_START)
        self.assertEqual(xs[-1]+p.WEEK,p.GATE_END)

    def test_prestart_and_start_snapshots_cannot_emit_performance(self):
        before=p.evaluate({},1791046800000,1791046800000)
        self.assertEqual(before["decision"],p.WAITING)
        self.assertEqual(before["completedObservations"],0)
        self.assertIsNone(before["monitoring"])

        at_start=p.evaluate({},p.PROSPECTIVE_START,p.PROSPECTIVE_START+30*60*1000)
        self.assertEqual(at_start["decision"],p.COLLECTING)
        self.assertEqual(at_start["completedObservations"],0)
        self.assertIsNone(at_start["monitoring"])

    def test_funding_coverage_accepts_official_millisecond_jitter(self):
        start=p.PROSPECTIVE_START
        rows=[
          [start+8*p.HOUR+16,8,0.0001],
          [start+16*p.HOUR+1,8,0.0002],
          [start+24*p.HOUR,8,-0.0001],
        ]
        f=p.ProspectiveFundingSeries("BTC",rows)
        self.assertAlmostEqual(f.sum_for_hold(start,start+24*p.HOUR),0.0002,12)

    def test_funding_coverage_fails_real_missing_eight_hour_event(self):
        start=p.PROSPECTIVE_START
        rows=[
          [start+8*p.HOUR,8,0.0001],
          [start+24*p.HOUR,8,0.0001],
        ]
        f=p.ProspectiveFundingSeries("BTC",rows)
        with self.assertRaisesRegex(ValueError,"INTERNAL_GAP"):
            f.sum_for_hold(start,start+24*p.HOUR)

    def test_fixed_twelve_week_gate_uses_frozen_thresholds(self):
        base={
          "periods":12,
          "minEligibleAssets":12,
          "maxEligibleAssets":12,
          "maxGrossDeviation":0.0,
          "maxAbsNetExposure":0.0,
          "returnPct":5.0,
          "profitFactor":1.3,
          "sharpe":1.0,
          "maxDrawdownPct":8.0,
          "positiveBlocks":2,
          "meanRankIc":0.1,
          "rankIcNeweyWestT":2.0,
        }
        gate=p.performance_gate(base,{"returnPct":2.0})
        self.assertTrue(gate["pass"])
        self.assertEqual(gate["minProfitFactor"],1.15)
        self.assertEqual(gate["minSharpe"],0.75)
        self.assertEqual(gate["rankIcTMin"],1.645)
        self.assertEqual(gate["blocks"],3)
        self.assertEqual(gate["minPositiveBlocks"],2)

    def test_gate_fails_stress_or_statistical_weakness(self):
        base={
          "periods":12,
          "minEligibleAssets":12,
          "maxEligibleAssets":12,
          "maxGrossDeviation":0.0,
          "maxAbsNetExposure":0.0,
          "returnPct":1.0,
          "profitFactor":1.2,
          "sharpe":0.8,
          "maxDrawdownPct":10.0,
          "positiveBlocks":2,
          "meanRankIc":0.1,
          "rankIcNeweyWestT":1.0,
        }
        gate=p.performance_gate(base,{"returnPct":-0.1})
        self.assertFalse(gate["pass"])
        self.assertIn("STRESS_20BPS_RETURN_NOT_POSITIVE",gate["reasons"])
        self.assertIn("RANK_IC_NW_T_LT_1_645",gate["reasons"])

    def test_no_order_account_or_live_execution_path(self):
        paths=[
          ROOT/"research"/"low_volatility_rank_weighted_v2_prospective.py",
          ROOT/"scripts"/"collect-low-volatility-rank-weighted-v2-prospective.py",
          ROOT/"research"/"run-low-volatility-rank-weighted-v2-prospective.py",
        ]
        banned=[
          "submitOrder","placeOrder","createOrder","cancelOrder","transferFunds",
          "/fapi/v1/order","/fapi/v2/account","X-MBX-APIKEY","apiKey",
          "paperAuthorized\":True","liveAuthorized\":True",
        ]
        body="\n".join(x.read_text() for x in paths)
        for token in banned:
            self.assertNotIn(token,body)

    def test_collector_is_public_market_data_only_and_start_bounded(self):
        body=(ROOT/"scripts"/"collect-low-volatility-rank-weighted-v2-prospective.py").read_text()
        self.assertIn('BASE="https://data.binance.vision/data/futures/um"',body)
        self.assertIn('/daily/klines/',body)
        self.assertIn('/daily/fundingRate/',body)
        self.assertIn('/monthly/klines/',body)
        self.assertIn('/monthly/fundingRate/',body)
        self.assertIn('COHORT_PATH=ROOT/"research"/"LOW-VOLATILITY-RANK-WEIGHTED-V2-FORWARD-COHORT-20261205.json"',body)
        cohort=coverage.load_cohort(
            ROOT/"research"/"LOW-VOLATILITY-RANK-WEIGHTED-V2-FORWARD-COHORT-20261205.json"
        )
        self.assertEqual(cohort["startMs"],1796428800000)
        self.assertEqual(cohort["warmupStartMs"],1794006000000)
        self.assertEqual(cohort["expectedWeeks"],12)
        self.assertEqual(cohort["nextDue"],"2026-12-06T02:15:00Z")
        self.assertIn('"credentialsUsed":False',body)
        self.assertIn('"ordersPlaced":False',body)
        self.assertEqual(p.CANONICAL_SNAPSHOT_MAX_LAG_MS,36*p.HOUR)

    def test_new_cohort_is_distinct_from_failed_october_cohort(self):
        cohort=coverage.load_cohort(
            ROOT/"research"/"LOW-VOLATILITY-RANK-WEIGHTED-V2-FORWARD-COHORT-20261205.json"
        )
        self.assertEqual(cohort["cohortId"],"lowvol-v2-2026-12-05")
        self.assertNotEqual(cohort["startMs"],p.PROSPECTIVE_START)
        old_auth=(ROOT/"research"/"LOW-VOLATILITY-RANK-WEIGHTED-V2-PROSPECTIVE-START-AUTHORIZATION.md").read_text()
        self.assertIn("2026-10-10T00:00:00Z",old_auth)
        self.assertEqual(cohort["writer"],"MERIDIAN Low-Volatility V2 Prospective Shadow GitHub Actions workflow (GitHub Actions bot)")

    def test_weekly_coverage_is_restart_and_duplicate_publication_safe(self):
        cohort=coverage.load_cohort(
            ROOT/"research"/"LOW-VOLATILITY-RANK-WEIGHTED-V2-FORWARD-COHORT-20261205.json"
        )
        first_end=cohort["startMs"]+cohort["weekMs"]
        boundary_manifest=coverage_manifest(
            cohort,
            cutoff=cohort["startMs"],
            collectedAt=cohort["startMs"]+p.HOUR,
            collectionStatus="COMPLETE",
        )
        boundary_ledger,_=coverage.prepare_ledger(cohort,None,boundary_manifest,"boundary")
        manifest=coverage_manifest(
            cohort,
            cutoff=first_end,
            collectedAt=first_end+26*p.HOUR,
            collectionStatus="COMPLETE",
            manifestPayloadSha256="a"*64,
        )
        ledger,state=coverage.prepare_ledger(cohort,boundary_ledger,manifest,"run-1")
        self.assertEqual(state["eligibleWeekStarts"],[cohort["startMs"]])
        self.assertEqual(state["weekStatuses"][0]["status"],"COMPLETE")

        restarted,restarted_state=coverage.prepare_ledger(cohort,ledger,manifest,"run-1")
        self.assertEqual(restarted,ledger)
        self.assertEqual(restarted_state["eligibleWeekStarts"],state["eligibleWeekStarts"])
        self.assertEqual(len(restarted["weeks"][0]["attempts"]),1)
        changed,restarted_state=coverage.prepare_ledger(
            cohort,
            ledger,
            {**manifest,"collectionStatus":"INCOMPLETE"},
            "run-1",
        )
        self.assertEqual(changed,ledger)
        self.assertEqual(restarted_state["weekStatuses"][0]["status"],"COMPLETE")

    def test_start_boundary_is_timestamped_without_counting_a_week(self):
        cohort=coverage.load_cohort(
            ROOT/"research"/"LOW-VOLATILITY-RANK-WEIGHTED-V2-FORWARD-COHORT-20261205.json"
        )
        manifest=coverage_manifest(
            cohort,
            cutoff=cohort["startMs"],
            collectedAt=cohort["startMs"]+26*p.HOUR,
            collectionStatus="COMPLETE",
        )
        ledger,state=coverage.prepare_ledger(cohort,None,manifest,"boundary")
        self.assertEqual(ledger["boundaryStatus"],"COMPLETE")
        self.assertEqual(ledger["boundaryAttempts"][0]["recordedAt"],manifest["collectedAt"])
        self.assertEqual(ledger["eligibleWeekStarts"],[])
        self.assertTrue(all(w["status"]=="PENDING" for w in ledger["weeks"]))

    def test_missed_week_is_permanent_and_never_backfilled(self):
        cohort=coverage.load_cohort(
            ROOT/"research"/"LOW-VOLATILITY-RANK-WEIGHTED-V2-FORWARD-COHORT-20261205.json"
        )
        second_end=cohort["startMs"]+2*cohort["weekMs"]
        manifest=coverage_manifest(
            cohort,
            cutoff=second_end,
            collectedAt=second_end+26*p.HOUR,
            collectionStatus="COMPLETE",
            manifestPayloadSha256="b"*64,
        )
        ledger,state=coverage.prepare_ledger(cohort,None,manifest,"run-2")
        self.assertEqual(state["boundaryStatus"],"MISSING")
        self.assertEqual(state["weekStatuses"][0]["status"],"MISSING")
        self.assertFalse(ledger["weeks"][0]["attempts"][0]["eligible"])
        self.assertEqual(state["weekStatuses"][1]["status"],"COMPLETE")
        self.assertFalse(state["weekStatuses"][1]["eligibleObservation"])
        self.assertEqual(state["eligibleWeekStarts"],[])

        late=coverage_manifest(
            cohort,
            cutoff=cohort["startMs"]+cohort["weekMs"],
            collectedAt=second_end+26*p.HOUR,
            collectionStatus="COMPLETE",
            manifestPayloadSha256="c"*64,
        )
        later,later_state=coverage.prepare_ledger(cohort,ledger,late,"late-run")
        self.assertEqual(later_state["weekStatuses"][0]["status"],"MISSING")
        self.assertFalse(any(x["eligible"] for x in later["weeks"][0]["attempts"]))
        self.assertEqual(later_state["eligibleWeekStarts"],[])

    def test_stale_and_incomplete_inputs_do_not_become_eligible(self):
        cohort=coverage.load_cohort(
            ROOT/"research"/"LOW-VOLATILITY-RANK-WEIGHTED-V2-FORWARD-COHORT-20261205.json"
        )
        end=cohort["startMs"]+cohort["weekMs"]
        stale=coverage_manifest(
            cohort,cutoff=end,collectedAt=end+37*p.HOUR,collectionStatus="COMPLETE"
        )
        ledger,state=coverage.prepare_ledger(cohort,None,stale,"stale")
        self.assertEqual(state["weekStatuses"][0]["status"],"LATE")
        self.assertEqual(state["eligibleWeekStarts"],[])

        incomplete=coverage_manifest(
            cohort,
            cutoff=end,
            collectedAt=end+26*p.HOUR,
            collectionStatus="INCOMPLETE",
            errors=["funding archive 404"],
        )
        _,state=coverage.prepare_ledger(cohort,None,incomplete,"incomplete")
        self.assertEqual(state["weekStatuses"][0]["status"],"INCOMPLETE")
        self.assertEqual(state["eligibleWeekStarts"],[])

    def test_evaluator_uses_only_week_starts_with_timely_coverage(self):
        cohort=coverage.load_cohort(
            ROOT/"research"/"LOW-VOLATILITY-RANK-WEIGHTED-V2-FORWARD-COHORT-20261205.json"
        )
        end=cohort["startMs"]+cohort["weekMs"]
        result=p.evaluate(
            {},
            end,
            end+26*p.HOUR,
            prospective_start=cohort["startMs"],
            eligible_week_starts=[],
        )
        self.assertEqual(result["prospectiveStart"],cohort["startMs"])
        self.assertEqual(result["completedObservations"],0)
        self.assertEqual(result["decision"],p.COLLECTING)

    def test_coverage_ledger_rejects_another_cohort(self):
        cohort=coverage.load_cohort(
            ROOT/"research"/"LOW-VOLATILITY-RANK-WEIGHTED-V2-FORWARD-COHORT-20261205.json"
        )
        old=coverage.empty_ledger(cohort)
        old["cohortId"]="lowvol-v2-2026-10-10"
        with self.assertRaisesRegex(ValueError,"COVERAGE_LEDGER_COHORT_MISMATCH"):
            coverage.prepare_ledger(
                cohort,
                old,
                coverage_manifest(
                    cohort,
                    cutoff=cohort["startMs"],
                    collectedAt=cohort["startMs"],
                    collectionStatus="COMPLETE",
                ),
                "wrong-cohort",
            )

    def test_pinned_ledger_supports_first_bootstrap_and_rejects_changed_tip(self):
        cohort=coverage.load_cohort(
            ROOT/"research"/"LOW-VOLATILITY-RANK-WEIGHTED-V2-FORWARD-COHORT-20261205.json"
        )
        with tempfile.TemporaryDirectory() as tmp:
            git(tmp,"init","-b","evidence")
            git(tmp,"config","user.name","LowVol test")
            git(tmp,"config","user.email","lowvol-test@example.invalid")
            Path(tmp,"marker").write_text("initial\n")
            git(tmp,"add","marker")
            git(tmp,"commit","-m","initial branch tip")

            ledger_path="research/prospective/cohort/weekly-coverage.json"
            pin=coverage.pin_ledger(tmp,"refs/heads/evidence",ledger_path,cohort)
            self.assertEqual(pin["state"],"ABSENT")
            self.assertEqual(
                coverage.verify_ledger_pin(
                    tmp,"refs/heads/evidence",ledger_path,cohort,pin
                )["state"],
                "ABSENT",
            )

            ledger=coverage.empty_ledger(cohort)
            ledger_path_fs=Path(tmp,ledger_path)
            coverage.write_json(ledger_path_fs,ledger)
            git(tmp,"add",ledger_path)
            git(tmp,"commit","-m","publish initial ledger")
            with self.assertRaisesRegex(ValueError,"CANONICAL_BRANCH_TIP_CHANGED"):
                coverage.verify_ledger_pin(
                    tmp,"refs/heads/evidence",ledger_path,cohort,pin
                )

    def test_empty_or_corrupt_canonical_ledger_cannot_bootstrap(self):
        cohort=coverage.load_cohort(
            ROOT/"research"/"LOW-VOLATILITY-RANK-WEIGHTED-V2-FORWARD-COHORT-20261205.json"
        )
        with tempfile.TemporaryDirectory() as tmp:
            git(tmp,"init","-b","evidence")
            git(tmp,"config","user.name","LowVol test")
            git(tmp,"config","user.email","lowvol-test@example.invalid")
            ledger_path="research/prospective/cohort/weekly-coverage.json"
            path=Path(tmp,ledger_path)
            path.parent.mkdir(parents=True)
            path.write_text("")
            git(tmp,"add",ledger_path)
            git(tmp,"commit","-m","empty corrupt ledger")
            with self.assertRaisesRegex(ValueError,"CANONICAL_LEDGER_CORRUPT"):
                coverage.pin_ledger(tmp,"refs/heads/evidence",ledger_path,cohort)

            path.write_text("{not-json}\n")
            git(tmp,"add",ledger_path)
            git(tmp,"commit","-m","malformed corrupt ledger")
            with self.assertRaisesRegex(ValueError,"CANONICAL_LEDGER_CORRUPT"):
                coverage.pin_ledger(tmp,"refs/heads/evidence",ledger_path,cohort)

    def test_failed_prior_read_then_successful_fetch_cannot_replace_history(self):
        cohort=coverage.load_cohort(
            ROOT/"research"/"LOW-VOLATILITY-RANK-WEIGHTED-V2-FORWARD-COHORT-20261205.json"
        )
        start=cohort["startMs"]
        end=start+cohort["weekMs"]
        with tempfile.TemporaryDirectory() as tmp:
            git(tmp,"init","-b","evidence")
            git(tmp,"config","user.name","LowVol test")
            git(tmp,"config","user.email","lowvol-test@example.invalid")
            ledger_path="research/prospective/cohort/weekly-coverage.json"
            boundary=coverage_manifest(
                cohort,cutoff=start,collectedAt=start+p.HOUR,collectionStatus="COMPLETE"
            )
            previous,_=coverage.prepare_ledger(cohort,None,boundary,"boundary-run")
            week1=coverage_manifest(
                cohort,cutoff=end,collectedAt=end+2*p.HOUR,collectionStatus="COMPLETE"
            )
            previous,_=coverage.prepare_ledger(cohort,previous,week1,"week1-run")
            path=Path(tmp,ledger_path)
            coverage.write_json(path,previous)
            git(tmp,"add",ledger_path)
            git(tmp,"commit","-m","history: boundary and week 1")
            original=path.read_bytes()

            with self.assertRaisesRegex(ValueError,"GIT_EVIDENCE_READ_FAILED"):
                coverage.pin_ledger(
                    tmp,"refs/remotes/origin/evidence",ledger_path,cohort
                )

            git(tmp,"update-ref","refs/remotes/origin/evidence","refs/heads/evidence")
            with self.assertRaisesRegex(ValueError,"CANONICAL_LEDGER_PIN_INVALID"):
                coverage.verify_ledger_pin(
                    tmp,
                    "refs/remotes/origin/evidence",
                    ledger_path,
                    cohort,
                    None,
                )
            self.assertEqual(path.read_bytes(),original)
            preserved=coverage.pin_ledger(
                tmp,"refs/remotes/origin/evidence",ledger_path,cohort
            )
            self.assertEqual(preserved["ledger"]["eligibleWeekStarts"],[start])

            week2=coverage_manifest(
                cohort,
                cutoff=end+cohort["weekMs"],
                collectedAt=end+cohort["weekMs"]+2*p.HOUR,
                collectionStatus="COMPLETE",
            )
            retry,_=coverage.prepare_ledger(
                cohort,preserved["ledger"],week2,"week2-retry"
            )
            self.assertEqual(retry["eligibleWeekStarts"],[start,start+cohort["weekMs"]])
            self.assertEqual(len(retry["weeks"][0]["attempts"]),1)

    def test_writer_finalization_after_deadline_marks_attempt_late(self):
        cohort=coverage.load_cohort(
            ROOT/"research"/"LOW-VOLATILITY-RANK-WEIGHTED-V2-FORWARD-COHORT-20261205.json"
        )
        end=cohort["startMs"]+cohort["weekMs"]
        deadline=end+cohort["canonicalMaxLagMs"]
        manifest=coverage_manifest(
            cohort,
            cutoff=end,
            collectedAt=deadline-60_000,
            writerFinalizedAt=deadline+1,
            collectionStatus="COMPLETE",
        )
        ledger,state=coverage.prepare_ledger(cohort,None,manifest,"finalize-late")
        attempt=ledger["weeks"][0]["attempts"][0]
        self.assertEqual(attempt["status"],"LATE")
        self.assertEqual(attempt["collectedAt"],deadline-60_000)
        self.assertEqual(attempt["writerFinalizedAt"],deadline+1)
        self.assertEqual(attempt["publicationDeadline"],deadline)
        self.assertEqual(attempt["canonicalPushBudgetMs"],coverage.CANONICAL_PUSH_BUDGET_MS)
        self.assertEqual(state["eligibleWeekStarts"],[])

    def test_writer_reserves_time_for_canonical_push_before_deadline(self):
        cohort=coverage.load_cohort(
            ROOT/"research"/"LOW-VOLATILITY-RANK-WEIGHTED-V2-FORWARD-COHORT-20261205.json"
        )
        end=cohort["startMs"]+cohort["weekMs"]
        deadline=end+cohort["canonicalMaxLagMs"]
        manifest=coverage_manifest(
            cohort,
            cutoff=end,
            collectedAt=deadline-90_000,
            writerFinalizedAt=deadline-30_000,
            collectionStatus="COMPLETE",
        )
        ledger,state=coverage.prepare_ledger(cohort,None,manifest,"push-budget")
        self.assertEqual(ledger["weeks"][0]["attempts"][0]["status"],"LATE")
        self.assertEqual(state["eligibleWeekStarts"],[])

    def test_final_publication_gate_caps_timeout_to_remaining_safe_interval(self):
        cohort=coverage.load_cohort(
            ROOT/"research"/"LOW-VOLATILITY-RANK-WEIGHTED-V2-FORWARD-COHORT-20261205.json"
        )
        end=cohort["startMs"]+cohort["weekMs"]
        deadline=end+cohort["canonicalMaxLagMs"]
        manifest=coverage_manifest(
            cohort,
            cutoff=end,
            collectedAt=end+2*p.HOUR,
            collectionStatus="COMPLETE",
        )
        ledger,_=coverage.prepare_ledger(cohort,None,manifest,"near-deadline")

        gate=coverage.publication_push_gate(
            ledger,"near-deadline",cohort,now=deadline-5_000
        )
        self.assertEqual(gate["publicationGateAt"],deadline-5_000)
        self.assertEqual(gate["publicationDeadlines"],[deadline])
        self.assertEqual(gate["pushTimeoutMs"],4_000)
        with self.assertRaisesRegex(
            ValueError,"CANONICAL_PUBLICATION_DEADLINE_UNSAFE"
        ):
            coverage.publication_push_gate(
                ledger,"near-deadline",cohort,now=deadline-2_000
            )

    def test_advanced_publication_clock_blocks_push_and_preserves_remote_ledger(self):
        cohort=coverage.load_cohort(
            ROOT/"research"/"LOW-VOLATILITY-RANK-WEIGHTED-V2-FORWARD-COHORT-20261205.json"
        )
        start=cohort["startMs"]
        end=start+cohort["weekMs"]
        second_end=end+cohort["weekMs"]
        deadline=second_end+cohort["canonicalMaxLagMs"]
        with tempfile.TemporaryDirectory() as tmp:
            bare=Path(tmp,"evidence.git")
            work=Path(tmp,"work")
            git(tmp,"init","--bare",str(bare))
            git(tmp,"init","-b","evidence",str(work))
            git(work,"config","user.name","LowVol test")
            git(work,"config","user.email","lowvol-test@example.invalid")

            boundary=coverage_manifest(
                cohort,cutoff=start,collectedAt=start+p.HOUR,collectionStatus="COMPLETE"
            )
            previous,_=coverage.prepare_ledger(cohort,None,boundary,"boundary-run")
            week1=coverage_manifest(
                cohort,cutoff=end,collectedAt=end+2*p.HOUR,collectionStatus="COMPLETE"
            )
            previous,_=coverage.prepare_ledger(cohort,previous,week1,"week1-run")
            ledger_path="research/prospective/cohort/weekly-coverage.json"
            canonical=Path(work,ledger_path)
            coverage.write_json(canonical,previous)
            git(work,"add",ledger_path)
            git(work,"commit","-m","publish valid boundary and week 1")
            git(work,"remote","add","origin",str(bare))
            git(work,"push","-u","origin","evidence")
            remote_before=subprocess.run(
                ["git","--git-dir",str(bare),"show",f"refs/heads/evidence:{ledger_path}"],
                check=True,
                capture_output=True,
                text=True,
            ).stdout.strip()

            week2=coverage_manifest(
                cohort,
                cutoff=end+cohort["weekMs"],
                collectedAt=end+cohort["weekMs"]+2*p.HOUR,
                collectionStatus="COMPLETE",
            )
            candidate,_=coverage.prepare_ledger(
                cohort,previous,week2,"delayed-publication"
            )
            self.assertEqual(candidate["eligibleWeekStarts"],[start,start+cohort["weekMs"]])
            candidate_path=Path(tmp,"candidate-ledger.json")
            gate_path=Path(tmp,"publication-gate.json")
            coverage.write_json(candidate_path,candidate)
            with self.assertRaisesRegex(
                ValueError,"CANONICAL_PUBLICATION_DEADLINE_UNSAFE"
            ):
                with patch.object(
                    coverage.time,"time",return_value=(deadline+1)/1000
                ), patch(
                    "sys.argv",
                    [
                        str(ROOT/"scripts"/"lowvol-v2-weekly-coverage.py"),
                        "--ledger-in",str(candidate_path),
                        "--run-id","delayed-publication",
                        "--publication-gate-out",str(gate_path),
                    ],
                ):
                    runpy.run_path(
                        str(ROOT/"scripts"/"lowvol-v2-weekly-coverage.py"),
                        run_name="__main__",
                    )

            gate=json.loads(gate_path.read_text())
            self.assertEqual(gate["status"],"BLOCKED")
            self.assertEqual(gate["publicationGateAt"],deadline+1)

            self.assertEqual(
                subprocess.run(
                    ["git","--git-dir",str(bare),"show",f"refs/heads/evidence:{ledger_path}"],
                    check=True,
                    capture_output=True,
                    text=True,
                ).stdout.strip(),
                remote_before,
            )
            self.assertEqual(
                json.loads(remote_before)["eligibleWeekStarts"],
                [start],
            )

    def test_persistence_script_pushes_on_time_and_blocks_late_without_writer_code_on_evidence_branch(self):
        cohort=coverage.load_cohort(
            ROOT/"research"/"LOW-VOLATILITY-RANK-WEIGHTED-V2-FORWARD-COHORT-20261205.json"
        )
        start=cohort["startMs"]
        end=start+cohort["weekMs"]
        ledger_path="research/prospective/low-volatility-rank-weighted-v2/cohorts/lowvol-v2-2026-12-05/weekly-coverage.json"

        workflow = (ROOT / ".github/workflows/low-volatility-rank-weighted-v2-prospective.yml").read_text()
        self.assertIn("--pin-out /tmp/meridian-lowvol-v2-coverage/ledger-pin.json", workflow)

        def fixture(root, run_id):
            bare=root/"evidence.git"
            seed=root/"seed"
            workspace=root/"implementation"
            coverage_dir=root/"coverage"
            output_dir=root/"prospective-output"
            writer_root=root/"preserved-writer"
            for path in (bare,seed,workspace):
                path.mkdir()
            git(root,"init","--bare",str(bare))
            git(root,"init","-b","evidence",str(seed))
            git(seed,"config","user.name","LowVol test")
            git(seed,"config","user.email","lowvol-test@example.invalid")
            boundary=coverage_manifest(
                cohort,cutoff=start,collectedAt=start+p.HOUR,collectionStatus="COMPLETE"
            )
            previous,_=coverage.prepare_ledger(cohort,None,boundary,"boundary-run")
            seed_ledger=Path(seed,ledger_path)
            coverage.write_json(seed_ledger,previous)
            Path(seed,"evidence-marker.txt").write_text("evidence only\n")
            git(seed,"add",ledger_path,"evidence-marker.txt")
            git(seed,"commit","-m","valid initial evidence")
            git(seed,"remote","add","origin",str(bare))
            git(seed,"push","origin","evidence")

            git(workspace,"init","-b","implementation")
            git(workspace,"config","user.name","LowVol test")
            git(workspace,"config","user.email","lowvol-test@example.invalid")
            for rel in (
                "scripts/persist-lowvol-v2-weekly-coverage.sh",
                "scripts/lowvol-v2-weekly-coverage.py",
                "research/low_volatility_rank_weighted_v2_coverage.py",
                "research/LOW-VOLATILITY-RANK-WEIGHTED-V2-FORWARD-COHORT-20261205.json",
            ):
                target=Path(workspace,rel)
                target.parent.mkdir(parents=True,exist_ok=True)
                shutil.copy2(ROOT/rel,target)
            Path(workspace,"implementation-marker.txt").write_text("writer tree\n")
            git(workspace,"add",".")
            git(workspace,"commit","-m","writer implementation")
            git(workspace,"remote","add","origin",str(bare))
            git(workspace,"fetch","origin","evidence")

            pin=coverage.pin_ledger(
                workspace,"refs/remotes/origin/evidence",ledger_path,cohort
            )
            coverage.write_json(
                coverage_dir/"ledger-pin.json",
                {key:value for key,value in pin.items() if key!="ledger"},
            )
            week1=coverage_manifest(
                cohort,
                cutoff=end,
                collectedAt=end+2*p.HOUR,
                collectionStatus="COMPLETE",
            )
            candidate,_=coverage.prepare_ledger(
                cohort,previous,week1,f"{run_id}-1"
            )
            coverage.write_json(coverage_dir/"weekly-coverage.json",candidate)

            env=os.environ.copy()
            env.update({
                "GITHUB_WORKSPACE":str(workspace),
                "EVIDENCE_BRANCH":"evidence",
                "COHORT_DIR":str(Path(ledger_path).parent),
                "GITHUB_RUN_ID":run_id,
                "GITHUB_RUN_ATTEMPT":"1",
                "LOWVOL_COVERAGE_DIR":str(coverage_dir),
                "LOWVOL_PROSPECTIVE_OUTPUT_DIR":str(output_dir),
                "LOWVOL_WRITER_ROOT":str(writer_root),
            })
            return bare,workspace,coverage_dir,env

        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            bare,workspace,coverage_dir,env=fixture(root,"persist-on-time")
            result=subprocess.run(
                ["bash",str(workspace/"scripts"/"persist-lowvol-v2-weekly-coverage.sh")],
                env=env,
                capture_output=True,
                text=True,
            )
            self.assertEqual(result.returncode,0,msg=result.stderr+result.stdout)
            remote_tree=subprocess.run(
                ["git","--git-dir",str(bare),"ls-tree","-r","--name-only","refs/heads/evidence"],
                check=True,capture_output=True,text=True,
            ).stdout.splitlines()
            self.assertNotIn("scripts/lowvol-v2-weekly-coverage.py",remote_tree)
            self.assertNotIn(
                "research/LOW-VOLATILITY-RANK-WEIGHTED-V2-FORWARD-COHORT-20261205.json",
                remote_tree,
            )
            pushed=subprocess.run(
                ["git","--git-dir",str(bare),"show",f"refs/heads/evidence:{ledger_path}"],
                check=True,capture_output=True,text=True,
            ).stdout
            self.assertEqual(
                json.loads(pushed)["eligibleWeekStarts"],
                [start],
            )
            gate=json.loads((coverage_dir/"publication-gate.json").read_text())
            self.assertEqual(gate["status"],"AUTHORIZED")
            self.assertGreaterEqual(gate["pushTimeoutMs"],1000)
            self.assertLessEqual(gate["pushTimeoutMs"],coverage.CANONICAL_PUSH_MAX_MS)

        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            bare,workspace,coverage_dir,env=fixture(root,"persist-late")
            prior_tip=subprocess.run(
                ["git","--git-dir",str(bare),"rev-parse","refs/heads/evidence"],
                check=True,capture_output=True,text=True,
            ).stdout.strip()
            end_deadline=end+cohort["canonicalMaxLagMs"]
            env["LOWVOL_TEST_PUBLICATION_NOW_MS"]=str(end_deadline+1)
            result=subprocess.run(
                ["bash",str(workspace/"scripts"/"persist-lowvol-v2-weekly-coverage.sh")],
                env=env,
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(result.returncode,0)
            gate=json.loads((coverage_dir/"publication-gate.json").read_text())
            self.assertEqual(gate["status"],"BLOCKED")
            self.assertEqual(
                subprocess.run(
                    ["git","--git-dir",str(bare),"rev-parse","refs/heads/evidence"],
                    check=True,capture_output=True,text=True,
                ).stdout.strip(),
                prior_tip,
            )
            remote_tree=subprocess.run(
                ["git","--git-dir",str(bare),"ls-tree","-r","--name-only","refs/heads/evidence"],
                check=True,capture_output=True,text=True,
            ).stdout.splitlines()
            self.assertNotIn("scripts/lowvol-v2-weekly-coverage.py",remote_tree)
            preserved=subprocess.run(
                ["git","--git-dir",str(bare),"show",f"refs/heads/evidence:{ledger_path}"],
                check=True,capture_output=True,text=True,
            ).stdout
            self.assertEqual(
                json.loads(preserved)["eligibleWeekStarts"],
                [],
            )


if __name__=="__main__":
    unittest.main()
