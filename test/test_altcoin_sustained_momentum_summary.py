import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
SUMMARY = ROOT / "scripts/research/altcoin_sustained_momentum_summary.py"
spec = importlib.util.spec_from_file_location("momentum_summary", SUMMARY)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def report():
    return {
        "protocol": "top100-sustained-momentum-paired-replay-v1",
        "archiveRevision": "a" * 40,
        "rule": {"publishedAt": "2026-12-03T10:13:35Z"},
        "window": {
            "firstPublicationMs": 1_796_284_800_000,
            "lastPublicationMs": 1_796_293_440_000,
            "publicationCount": 153,
        },
        "coverage": {
            "publications": 153,
            "btcEvidencePublications": 0,
            "btcEvidenceUnavailablePublications": 153,
            "publicationCoverage": [],
        },
        "prospectiveValidation": {
            "publicationCount": 0,
            "firstCommit": None,
            "firstPublicationMs": None,
            "lastPublicationMs": None,
            "arms": {
                "frozenBreakout": {
                    "eligibleDenominator": 0, "rawMatches": 0, "warnings": 0,
                    "cooldownSuppressed": 0, "positiveWindows": 0, "negativeWindows": 0,
                    "unknownOutcomes": 0, "events": 0, "warnedEvents": 0,
                    "missedEvents": 0,
                },
                "sustainedMomentum": {
                    "eligibleDenominator": 2, "rawMatches": 1, "warnings": 1,
                    "cooldownSuppressed": 0, "positiveWindows": 1, "negativeWindows": 0,
                    "unknownOutcomes": 1, "events": 1, "warnedEvents": 0,
                    "missedEvents": 1,
                },
            },
        },
        "arms": {
            "frozenBreakout": {"metrics": {"warnings": 999}},
            "sustainedMomentum": {"metrics": {"warnings": 999}},
        },
        "unpairedFrozenDiagnostic": {"warnings": 999, "developmentExample": "algorand"},
    }


class SummaryTest(unittest.TestCase):
    def test_summary_uses_only_independent_cohort_and_flags_missing_benchmark(self):
        rendered = module.render(report())
        self.assertIn("unabhängige Nach-Freeze-Publikationen: 0", rendered)
        self.assertIn("ALGO, Vor-Freeze-Ergebnisse", rendered)
        self.assertIn("historische, ungepaarte Diagnostik sind ausgeschlossen", rendered)
        self.assertIn("Vor-Freeze-Ergebnisse", rendered)
        self.assertIn("Benchmark fehlt vollständig", rendered)
        self.assertIn("Trefferquote unter ausgereiften Ergebnissen: nicht definiert", rendered)
        self.assertIn("Ausgereifte Treffer: 0; Fehlschläge: 0", rendered)
        self.assertIn("keine Nach-Freeze-Publikationen", rendered)
        self.assertIn("verpasste Ereignisse: 1", rendered)
        self.assertIn("durch Abkühlzeit unterdrückt: 0", rendered)
        self.assertNotIn("999", rendered)

    def test_summary_displays_rates_only_for_mature_outcomes(self):
        value = report()
        value["prospectiveValidation"]["publicationCount"] = 1
        value["prospectiveValidation"]["arms"]["sustainedMomentum"].update(
            positiveWindows=1, negativeWindows=1, unknownOutcomes=3)
        rendered = module.render(value)
        self.assertIn("Trefferquote unter ausgereiften Ergebnissen: 50,00 %", rendered)
        self.assertIn("unbekannte/nicht ausgereifte Ergebnisse: 3", rendered)

    def test_cli_writes_markdown_without_mutating_scorer_json(self):
        value = report()
        original = json.dumps(value, indent=2)
        with tempfile.TemporaryDirectory() as directory:
            input_path = Path(directory) / "report.json"
            output_path = Path(directory) / "summary.md"
            input_path.write_text(original, encoding="utf-8")
            with patch.object(sys, "argv", ["summary", "--input", str(input_path),
                                             "--output", str(output_path)]):
                module.main()
            self.assertEqual(input_path.read_text(encoding="utf-8"), original)
            self.assertIn("# Top-100:", output_path.read_text(encoding="utf-8"))

    def test_summary_resolves_holdout_timestamps_from_publication_rows(self):
        value = report()
        first = 1_798_000_000_000
        last = first + 300_000
        value["prospectiveValidation"].update(
            publicationCount=2, firstCommit="b" * 40, lastCommit="c" * 40)
        value["coverage"]["publicationCoverage"] = [
            {"commit": "b" * 40, "publishedMs": first},
            {"commit": "c" * 40, "publishedMs": last},
        ]
        rendered = module.render(value)
        self.assertIn(module.timestamp(first), rendered)
        self.assertIn(module.timestamp(last), rendered)

    def test_timestamp_and_report_values_are_safely_rendered(self):
        value = report()
        value["archiveRevision"] = "`\n|unsafe|"
        value["window"]["firstPublicationMs"] = None
        rendered = module.render(value)
        self.assertIn(r"\|unsafe\|", rendered)
        self.assertIn("nicht verfügbar bis", rendered)


if __name__ == "__main__":
    unittest.main()
