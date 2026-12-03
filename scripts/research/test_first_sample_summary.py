import copy
import json
import sys
import unittest
from unittest.mock import patch

import first_sample_outcomes as outcomes
import first_sample_summary as summary
from test_first_sample_outcomes import assessment, finalize, publication, add_future


class FirstSampleSummaryTest(unittest.TestCase):
    def report(self):
        origin = publication(0)
        assessment(origin, False)
        future = add_future(origin, count=12, hit_at=2)
        future[1][2]["previousAssessment"] = finalize(origin, "no_match")[2]["previousAssessment"]
        report = outcomes.study(future)
        report.update(archiveRevision="a" * 40, publicationLimit=153,
                      limitReached=False, shallowRepository=True)
        return report

    def test_real_schema_strict_delayed_and_provenance(self):
        report = self.report()
        rendered = summary.render(report)
        self.assertIn("Datenstand (fixierter Git-SHA): `" + "a" * 40 + "`", rendered)
        self.assertIn(report["classifierCommit"], rendered)
        self.assertIn("Screenings: 1; bewertet", rendered)
        self.assertIn("Kontrollen: 1; bestätigte Warnungen: 0", rendered)
        self.assertIn("Strikte Trefferquote: 100,00 %; aufgelöster Nenner: 1", rendered)
        self.assertIn("| Kontrollen | Treffer: 1 | widersprüchlich: 1 |", rendered)
        self.assertIn("beobachtete Schlusskurse: 12 / 12", rendered)
        self.assertIn("Verzögerte Forschung: widersprüchlich", rendered)
        self.assertIn("Trefferquote: nicht definiert; aufgelöster Nenner: 0", rendered)
        self.assertIn("Publikationslimit: 153; Scorer-Limit bei verwendbaren Publikationen erreicht: nein; "
                      "Shallow-Repository: ja", rendered)
        self.assertIn("belegt keine vollständige Historie", rendered)

    def test_immature_incomplete_and_unscored_are_not_scored_as_misses(self):
        origin = publication(0)
        assessment(origin, False)
        receipt = finalize(origin, "no_match")
        unscored = publication(2)
        assessment(unscored, True)
        report = outcomes.study([origin, receipt, unscored])
        rendered = summary.render(report)
        self.assertIn("noch nicht ausgereift: 1", rendered)
        self.assertIn("Strikt: noch nicht ausgereift", rendered)
        self.assertIn("Fehlende Schlusskurse:", rendered)
        self.assertIn("awaiting_receipt", rendered)
        self.assertIn("Trefferquote: nicht definiert; aufgelöster Nenner: 0", rendered)
        mature = publication(13)
        rendered = summary.render(outcomes.study([origin, receipt, mature]))
        self.assertIn("Strikt: unvollständig", rendered)

    def test_missing_fields_never_become_zero(self):
        report = self.report()
        report["rankBands"]["101-500"] = {}
        report["assessments"] = [{"id": "test", "directCoverage": {}}]
        del report["archiveRevision"]
        rendered = summary.render(report)
        self.assertIn("Datenstand (fixierter Git-SHA): `nicht angegeben`", rendered)
        self.assertIn("Kontrollen: nicht angegeben; bestätigte Warnungen: nicht angegeben", rendered)
        self.assertIn("Strikte Trefferquote: nicht angegeben; aufgelöster Nenner: nicht angegeben", rendered)
        self.assertIn("Fehlende Schlusskurse: nicht angegeben", rendered)
        self.assertIn("beobachtete Schlusskurse: nicht angegeben / nicht angegeben", rendered)
        self.assertIn("Ausgewählte Report-Commits: nicht angegeben; Auswahllimit: nicht angegeben; "
                      "Auswahlgrenze erreicht: nicht angegeben", rendered)

    def test_acquisition_cutoff_is_separate_from_scorer_limit(self):
        report = self.report()
        report["publications"] = 9
        report["limitReached"] = False
        report["acquisition"] = {
            "selectedReportCommits": 153,
            "publicationLimit": 153,
            "selectionLimitReached": True,
            "historyDepthCap": 8192,
            "oldestSelectedCommit": "c" * 40,
        }
        rendered = summary.render(report)
        self.assertIn("Publikationen: 9", rendered)
        self.assertIn("Scorer-Limit bei verwendbaren Publikationen erreicht: nein", rendered)
        self.assertIn("Ausgewählte Report-Commits: 153; Auswahllimit: 153; "
                      "Auswahlgrenze erreicht: ja", rendered)
        self.assertIn("Ältester ausgewählter Commit: `" + "c" * 40 + "`", rendered)
        self.assertIn("maximale Historientiefe: 8192", rendered)
        self.assertIn("sie beweist nicht, dass weitere Report-Commits existieren", rendered)

    def test_delayed_hit_does_not_replace_strict_incomplete(self):
        report = self.report()
        row = report["assessments"][0]
        row["outcomeStatus"] = "incomplete"
        row["directCoverage"]["missingCloses"] = [1800000000000]
        row["delayedResearchEvidence"].update(
            status="hit", firstCompleteEvidence={"commit": "b" * 40,
                "availableAtMs": 1800000000000, "coverageSource": "cumulative_caches"})
        rendered = summary.render(report)
        self.assertIn("Strikt: unvollständig", rendered)
        self.assertIn("Verzögerte Forschung: Treffer", rendered)
        self.assertIn("cumulative_caches", rendered)
        self.assertIn("b" * 40, rendered)
        self.assertIn(summary.timestamp(1800000000000), rendered)

    def test_conflict_and_missing_closes_are_separately_reported(self):
        report = self.report()
        row = report["assessments"][0]
        row["outcomeStatus"] = "conflicted"
        row["directCoverage"]["missingCloses"] = [1704067200000]
        row["directCoverage"]["conflictingCloses"] = [1719792000000]
        rendered = summary.render(report)
        self.assertIn("Strikt: widersprüchlich", rendered)
        self.assertIn("Fehlende Schlusskurse: 01.01.2024 01:00:00 CET; "
                      "widersprüchliche Schlusskurse: 01.07.2024 02:00:00 CEST", rendered)

    def test_vienna_daylight_saving_and_no_mutation(self):
        self.assertEqual(summary.timestamp(1704067200000), "01.01.2024 01:00:00 CET")
        self.assertEqual(summary.timestamp(1719792000000), "01.07.2024 02:00:00 CEST")
        self.assertEqual(summary.timestamp(None), "nicht angegeben")
        report = self.report()
        original = copy.deepcopy(report)
        summary.render(report)
        self.assertEqual(report, original)

    def test_cli_writes_markdown_and_rejects_other_json(self):
        report = self.report()
        with patch.object(sys, "argv", ["summary", "--input", "input.json", "--output", "out.md"]), \
             patch("pathlib.Path.read_text", return_value=json.dumps(report)), \
             patch("pathlib.Path.write_text") as write:
            summary.main()
            write.assert_called_once_with(summary.render(report), encoding="utf-8")
        with patch.object(sys, "argv", ["summary", "--input", "input.json", "--output", "out.md"]), \
             patch("pathlib.Path.read_text", return_value='{"protocol":"other"}'), \
             patch("pathlib.Path.write_text") as write:
            with self.assertRaises(SystemExit):
                summary.main()
            write.assert_not_called()


if __name__ == "__main__":
    unittest.main()
