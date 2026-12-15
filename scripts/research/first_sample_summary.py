#!/usr/bin/env python3
"""Render the first-sample outcome report as a German job summary."""

import argparse
from html import escape
from datetime import datetime, timezone
import json
from pathlib import Path
from zoneinfo import ZoneInfo


VIENNA = ZoneInfo("Europe/Vienna")
MISSING = "nicht angegeben"
STATUS = {
    "hit": "Treffer", "miss": "kein Treffer", "immature": "noch nicht ausgereift",
    "incomplete": "unvollständig", "conflicted": "widersprüchlich",
}
COHORTS = (("no_match_control", "Kontrollen"), ("confirmed_warning", "Bestätigte Warnungen"))


def text(value):
    if value is None:
        return MISSING
    if isinstance(value, bool):
        return "ja" if value else "nein"
    return escape(str(value), quote=False).replace("\\", "\\\\").replace("|", "\\|").replace("\n", " ").replace("\r", " ")


def timestamp(value):
    if value is None:
        return MISSING
    try:
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return MISSING
        return datetime.fromtimestamp(value / 1000, timezone.utc).astimezone(VIENNA).strftime(
            "%d.%m.%Y %H:%M:%S %Z")
    except (ValueError, OverflowError, OSError):
        return MISSING


def rate(value):
    if value is None:
        return "nicht definiert"
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return MISSING
    return f"{value * 100:.2f} %".replace(".", ",")


def mapping(value):
    return value if isinstance(value, dict) else {}


def counts(value):
    if not isinstance(value, dict):
        return MISSING
    if not value:
        return "keine Statuswerte"
    return ", ".join(f"{text(STATUS.get(key, key))}: {text(count)}" for key, count in value.items())


def times(value):
    if not isinstance(value, list):
        return MISSING
    if not value:
        return "keine"
    return ", ".join(timestamp(item) for item in value)


def render(report):
    """Render only fields already present in the scored JSON report."""
    coverage = mapping(report.get("coverage"))
    bands = mapping(report.get("rankBands"))
    acquisition = mapping(report.get("acquisition"))
    lines = [
        "# First-Sample-Auswertung",
        "",
        f"- Datenstand (fixierter Git-SHA): `{text(report.get('archiveRevision'))}`",
        f"- Klassifikator-SHA: `{text(report.get('classifierCommit'))}`",
        f"- Tatsächliches Datenfenster (Wien): {timestamp(acquisition.get('firstPublicationMs'))} "
        f"bis {timestamp(report.get('outcomeCutoffMs'))}. Die Auswahl ist auf höchstens "
        f"{text(report.get('publicationLimit'))} Scanner-Berichte begrenzt.",
        f"- Auswertungsstichtag: {timestamp(report.get('outcomeCutoffMs'))} (Wien)",
        f"- Publikationen: {text(report.get('publications'))}; "
        f"erste: `{text(report.get('firstPublicationCommit'))}`; "
        f"letzte: `{text(report.get('lastPublicationCommit'))}`",
        f"- Publikationslimit: {text(report.get('publicationLimit'))}; "
        f"Scorer-Limit bei verwendbaren Publikationen erreicht: {text(report.get('limitReached'))}; "
        f"Shallow-Repository: {text(report.get('shallowRepository'))}",
        "- Das Scorer-Limit bezieht sich auf verwendbare Publikationen im Ergebnis, nicht auf "
         "die Zahl der ausgewählten Report-Commits. „Limit nicht erreicht“ belegt keine "
         "vollständige Historie.",
        "",
        "<details><summary>Auswahl der Historie</summary>",
        "",
        f"- Ausgewählte Report-Commits: {text(acquisition.get('selectedReportCommits'))}; "
        f"Auswahllimit: {text(acquisition.get('publicationLimit'))}; "
        f"Auswahlgrenze erreicht: {text(acquisition.get('selectionLimitReached'))}",
        f"- Ältester ausgewählter Commit: `{text(acquisition.get('oldestSelectedCommit'))}`; "
        f"maximale Historientiefe: {text(acquisition.get('historyDepthCap'))}",
        "- Eine erreichte Auswahlgrenze zeigt nur, dass das Auswahllimit erreicht wurde; "
        "sie beweist nicht, dass weitere Report-Commits existieren.",
        "",
        "</details>",
        "",
        "## Abdeckung",
        "",
        f"- Screenings: {text(coverage.get('screenedAssessments'))}; "
        f"bewertete Assessments: {text(coverage.get('scoredAssessments'))}; "
        f"unaufgelöst: {text(coverage.get('unresolved'))}",
        f"- Gepaarte Publikationen: {text(coverage.get('pairedPostActivationPublications'))}; "
        f"ohne gepaartes Artefakt: {text(coverage.get('withoutPairedArtifact'))}; "
        f"Screenings ohne bekanntes Rangband: {text(coverage.get('unknownBandScreenings'))}",
        f"- Fenstergruppen: {text(coverage.get('windowGroups'))}; "
        f"überlappende Fenster unabhängige Ereignisse: "
        f"{text(coverage.get('overlappingWindowsAreIndependentEvents'))}",
        "- Für eine vollständige Stunde braucht der Bericht zwölf überprüfte 5-Minuten-Schlusskurse. "
        "Ein Treffer erreicht mindestens 110 % des Ausgangskurses.",
        "",
        "## Rangbänder",
        "",
        "Strikt bedeutet direkte Evidenz; verzögerte Cache-Evidenz ist ausschließlich "
        "Forschung und ersetzt das strikte Ergebnis nicht. Nicht ausgereifte, "
        "unvollständige und widersprüchliche Fenster sind keine Treffer oder Fehlschläge.",
        "",
    ]
    for band in ("101-500", "501-1000"):
        data = mapping(bands.get(band))
        lines.extend([
            f"### Rang {band}",
            "",
            f"- Screenings: {text(data.get('screenedAssessments'))}; "
            f"nicht bewertet: {text(data.get('unscoredScreenings'))}; "
            f"bewertete Assessments: {text(data.get('assessments'))}",
            f"- Screening-Status: {counts(data.get('screeningStatusCounts'))}",
            f"- Kontrollen: {text(data.get('controls'))}; "
            f"bestätigte Warnungen: {text(data.get('confirmedWarnings'))}",
            f"- Strikt: Treffer ≥10 %: {text(data.get('hitsAtLeast10Pct'))}; "
            f"kein Treffer: {text(data.get('misses'))}; "
            f"noch nicht ausgereift: {text(data.get('immature'))}; "
            f"unvollständig: {text(data.get('incomplete'))}; "
            f"widersprüchlich: {text(data.get('conflicted'))}",
            f"- Strikte Trefferquote: {rate(data['hitRate']) if 'hitRate' in data else MISSING}; "
            f"aufgelöster Nenner: {text(data.get('resolvedDenominator'))}",
            f"- Verzögert vollständig belegt: {text(data.get('delayedCachedComplete'))}; "
            f"Status: {counts(data.get('delayedResearchStatusCounts'))}",
            "",
            "| Kohorte | Strikte Status | Verzögerte Forschungsstatus |",
            "| --- | --- | --- |",
        ])
        strict = mapping(data.get("strictOutcomesByCohort"))
        delayed = mapping(data.get("delayedResearchByCohort"))
        for key, label in COHORTS:
            lines.append(f"| {label} | {counts(strict.get(key))} | {counts(delayed.get(key))} |")
        lines.append("")

    lines.extend(["<details><summary>Einzelne bewertete Beobachtungen und Kurslücken</summary>", ""])
    assessments = report.get("assessments")
    if not isinstance(assessments, list):
        lines.extend([MISSING, ""])
    elif not assessments:
        lines.extend(["Keine bewerteten Assessments.", ""])
    else:
        for row in assessments:
            row = mapping(row)
            direct = mapping(row.get("directCoverage"))
            window = mapping(row.get("outcomeWindow"))
            delayed = mapping(row.get("delayedResearchEvidence"))
            evidence = mapping(delayed.get("firstCompleteEvidence"))
            label = dict(COHORTS).get(row.get("kind"), row.get("kind"))
            lines.extend([
                f"### {text(row.get('id'))} · Rang {text(row.get('rank'))} "
                f"({text(row.get('rankBand'))}) · {text(label)}",
                "",
                f"- Screening: {timestamp(row.get('screeningAtMs'))}; "
                f"Publikation: {timestamp(row.get('publicationAtMs'))} "
                f"(`{text(row.get('publicationCommit'))}`); "
                f"Bestätigung: {timestamp(row.get('confirmationAtMs'))}",
                f"- Strikt: {text(STATUS.get(row.get('outcomeStatus'), row.get('outcomeStatus')))}; "
                f"beobachtete Schlusskurse: {text(direct.get('observedCloses'))} / "
                f"{text(window.get('expectedStrictFiveMinuteCloses'))}; "
                f"Fensterende: {timestamp(row.get('outcomeWindowEndsAtMs'))}",
                f"- Fehlende Schlusskurse: {times(direct.get('missingCloses'))}; "
                f"widersprüchliche Schlusskurse: {times(direct.get('conflictingCloses'))}",
                f"- Strikte Evidenz verfügbar: {timestamp(row.get('outcomeAvailableAtMs'))}; "
                f"Commit: `{text(row.get('outcomeEvidenceCommit'))}`",
                f"- Verzögerte Forschung: {text(STATUS.get(delayed.get('status'), delayed.get('status')))}; "
                f"erste vollständige Evidenz: {timestamp(evidence.get('availableAtMs'))} "
                f"(`{text(evidence.get('commit'))}`, {text(evidence.get('coverageSource'))}); "
                f"Ergebnis verfügbar: {timestamp(delayed.get('outcomeAvailableAtMs'))}",
                f"- Verzögerte widersprüchliche Schlusskurse: {times(delayed.get('conflictingCloses'))}",
                "",
            ])

    lines.extend(["</details>", "", "## Nicht bewertete Screenings", ""])
    unscored = report.get("unscoredScreenings")
    if not isinstance(unscored, list):
        lines.append(MISSING)
    elif not unscored:
        lines.append("Keine nicht bewerteten Screenings.")
    else:
        lines.extend(["| ID | Rangband | Screening-Status | Grund | Publikations-SHA |",
                      "| --- | --- | --- | --- | --- |"])
        for row in unscored:
            row = mapping(row)
            lines.append(f"| {text(row.get('id'))} | {text(row.get('rankBand'))} | "
                         f"{text(row.get('screeningStatus'))} | {text(row.get('reason'))} | "
                         f"`{text(row.get('publicationCommit'))}` |")
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, help="first_sample_outcomes.py JSON")
    parser.add_argument("--output", required=True, help="Markdown-Ausgabedatei")
    args = parser.parse_args()
    report = json.loads(Path(args.input).read_text(encoding="utf-8"))
    if not isinstance(report, dict) or report.get("protocol") != "first-sample-outcomes-v1":
        parser.error("Eingabe ist kein first-sample-outcomes-v1-Bericht")
    Path(args.output).write_text(render(report), encoding="utf-8")


if __name__ == "__main__":
    main()
