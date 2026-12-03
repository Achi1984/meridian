#!/usr/bin/env python3
"""Render the paired Top-100 replay as a concise German Actions summary."""

import argparse
from datetime import datetime, timezone
from html import escape
import json
from pathlib import Path
from zoneinfo import ZoneInfo


VIENNA = ZoneInfo("Europe/Vienna")
ARMS = (("frozenBreakout", "Eingefrorener Breakout"),
        ("sustainedMomentum", "Sustained Momentum"))


def mapping(value):
    return value if isinstance(value, dict) else {}


def display(value):
    if value is None:
        return "nicht verfügbar"
    if isinstance(value, bool):
        return "ja" if value else "nein"
    return escape(str(value), quote=False).replace("|", "\\|").replace("\n", " ").replace("\r", " ")


def timestamp(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return "nicht verfügbar"
    try:
        return datetime.fromtimestamp(value / 1000, timezone.utc).astimezone(VIENNA).strftime(
            "%d.%m.%Y %H:%M:%S %Z")
    except (ValueError, OverflowError, OSError):
        return "nicht verfügbar"


def hit_rate(metrics):
    hits = metrics.get("matureHits", metrics.get("positiveWindows", 0))
    misses = metrics.get("matureMisses", metrics.get("negativeWindows", 0))
    if (type(hits) is not int or type(misses) is not int or hits < 0 or misses < 0
            or hits + misses == 0):
        return "nicht definiert"
    return f"{100 * hits / (hits + misses):.2f} %".replace(".", ",")


def publication_time(coverage, commit):
    publications = coverage.get("publicationCoverage")
    if not isinstance(publications, list) or not isinstance(commit, str):
        return None
    for publication in publications:
        if isinstance(publication, dict) and publication.get("commit") == commit:
            return publication.get("publishedMs")
    return None


def arm_summary(name, metrics):
    return [
        f"### {name}",
        "",
        f"- Gepaarte Beobachtungen: {display(metrics.get('eligibleDenominator'))}; "
        f"Roh-Treffer: {display(metrics.get('rawMatches'))}; "
        f"Warnungen nach 60-Minuten-Abkühlzeit: {display(metrics.get('warnings'))}; "
        f"durch Abkühlzeit unterdrückt: {display(metrics.get('cooldownSuppressed'))}.",
        f"- Ausgereifte Treffer: {display(metrics.get('matureHits', metrics.get('positiveWindows')))}; "
        f"Fehlschläge: {display(metrics.get('matureMisses', metrics.get('negativeWindows')))}; "
        f"unbekannte/nicht ausgereifte Ergebnisse: {display(metrics.get('unknownOutcomes'))}; "
        f"Trefferquote unter ausgereiften Ergebnissen: {hit_rate(metrics)}.",
        f"- Positive Episoden: {display(metrics.get('events'))}; "
        f"davon gewarnt: {display(metrics.get('warnedEvents'))}; "
        f"verpasste Ereignisse: {display(metrics.get('missedEvents'))}.",
        "",
    ]


def render(report):
    window = mapping(report.get("window"))
    coverage = mapping(report.get("coverage"))
    prospective = mapping(report.get("prospectiveValidation"))
    arms = mapping(prospective.get("arms"))
    total = coverage.get("publications")
    btc = coverage.get("btcEvidencePublications")
    missing_btc = coverage.get("btcEvidenceUnavailablePublications")
    independent_count = prospective.get("publicationCount")
    independent_start = publication_time(coverage, prospective.get("firstCommit"))
    independent_end = publication_time(coverage, prospective.get("lastCommit"))
    independent_range = (
        "keine Nach-Freeze-Publikationen"
        if type(independent_count) is int and independent_count == 0
        else f"{timestamp(independent_start)} bis {timestamp(independent_end)}"
    )
    btc_status = (
        f"{display(btc)} von {display(total)} Publikationen mit verifizierter "
        "synchroner BTC/USDT-Referenz"
    )
    if btc == 0:
        btc_status += "; Benchmark fehlt vollständig, daher keine gepaarten Wertungen"
    lines = [
        "# Top-100: Breakout vs. Sustained Momentum",
        "",
        f"- Daten-SHA: `{display(report.get('archiveRevision'))}`; "
        f"Scanner-Publikationen: {display(window.get('publicationCount'))}.",
        f"- Veröffentlichungsfenster (Wien): {timestamp(window.get('firstPublicationMs'))} "
        f"bis {timestamp(window.get('lastPublicationMs'))}.",
        f"- Regel-Freeze (Wien): {timestamp(timestamp_ms(report))}; "
        f"unabhängige Nach-Freeze-Publikationen: {display(independent_count)} "
        f"({independent_range}).",
        f"- Unabhängige Kohorte: nur nach dem Freeze; ALGO, Vor-Freeze-Ergebnisse und die "
        "historische, ungepaarte Diagnostik sind ausgeschlossen. Dies ist ein Offline-Replay, "
        "keine Prospektiv- oder Ausführungsevidenz.",
        f"- BTC-Benchmark: {btc_status}; ohne Benchmark bleiben Zeilen unbekannt, nicht negativ "
        f"(Publikationen ohne Benchmark: {display(missing_btc)}).",
        "",
        "## Unabhängige Kohorte je Arm",
        "",
    ]
    for key, label in ARMS:
        lines.extend(arm_summary(label, mapping(arms.get(key))))
    lines.extend([
        "Kontrollen werden vom Scorer nicht separat ausgewiesen. Verpasste Ereignisse stehen "
        "oben, sofern vorhanden. Warnungen sind Beobachtungen: Es gibt keine Markt-Abfragen, "
        "Orders, Fills oder PnL-Berechnung.",
        "",
    ])
    return "\n".join(lines)


def timestamp_ms(report):
    rule = mapping(report.get("rule"))
    value = rule.get("publishedAt")
    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if parsed.utcoffset() is None:
            return None
        return parsed.timestamp() * 1000
    except (ValueError, OverflowError):
        return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, help="Paired replay scorer JSON")
    parser.add_argument("--output", required=True, help="German Markdown summary")
    args = parser.parse_args()
    report = json.loads(Path(args.input).read_text(encoding="utf-8"))
    if not isinstance(report, dict) or report.get("protocol") != "top100-sustained-momentum-paired-replay-v1":
        parser.error("Eingabe ist kein Top-100-Paired-Replay-Bericht")
    Path(args.output).write_text(render(report), encoding="utf-8")


if __name__ == "__main__":
    main()
