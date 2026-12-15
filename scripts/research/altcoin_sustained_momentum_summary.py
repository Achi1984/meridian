#!/usr/bin/env python3
"""Render the paired Top-100 replay as a concise German Actions summary."""

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import re
from zoneinfo import ZoneInfo


VIENNA = ZoneInfo("Europe/Vienna")
ARMS = (("frozenBreakout", "Eingefrorener Breakout"),
        ("sustainedMomentum", "Sustained Momentum"))


def timestamp(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return "nicht verfügbar"
    try:
        return datetime.fromtimestamp(value / 1000, timezone.utc).astimezone(VIENNA).strftime(
            "%d.%m.%Y %H:%M:%S %Z")
    except (ValueError, OverflowError, OSError):
        return "nicht verfügbar"


def hit_rate(hits, misses):
    if hits + misses == 0:
        return "nicht definiert"
    return f"{100 * hits / (hits + misses):.2f} %".replace(".", ",")


def render(report):
    revision = report["archiveRevision"]
    if not isinstance(revision, str) or not re.fullmatch(r"[0-9a-f]{40}", revision):
        raise ValueError("Gültiger Daten-Commit fehlt")
    window = report["window"]
    cohort = report["prospectiveValidation"]
    freeze = timestamp_ms(report)
    if freeze is None:
        raise ValueError("Zeitpunkt der Regelveröffentlichung fehlt")
    publications = report["coverage"]["publicationCoverage"]
    later = [item for item in publications if item["publishedMs"] > freeze]
    if len(later) != cohort["publicationCount"]:
        raise ValueError("Publikationszahl nach Regelveröffentlichung ist widersprüchlich")
    holdout_btc = sum(item["synchronizedBtcHistory"] is True for item in later)
    total_btc = sum(item["synchronizedBtcHistory"] is True for item in publications)
    times = (f'{timestamp(later[0]["publishedMs"])} bis {timestamp(later[-1]["publishedMs"])}'
             if later else "keine Publikationen nach Regelveröffentlichung")
    lines = [
        "# Top-100 · Breakout und Sustained Momentum",
        "",
        f'Datenstand `{revision}`. '
        f'{window["publicationCount"]} Publikationen vom {timestamp(window["firstPublicationMs"])} '
        f'bis {timestamp(window["lastPublicationMs"])} (Wien), '
        f'begrenzt auf {report["publicationLimit"]} Publikationen.',
        "",
        f'**Vergleich nach Regelveröffentlichung** am {timestamp(freeze)} (Wien). '
        f'{len(later)} Publikationen, {times}. ALGO ist als Entwicklungsbeispiel ausgeschlossen. '
        'Die Warnungen wurden aus archivierten Daten rekonstruiert. '
        'In derselben Publikation können mehrere Coins eine Warnung auslösen.',
        "",
        f'Verifizierte synchrone BTC-Referenz in {holdout_btc} von {len(later)} '
        f'Publikationen nach Regelveröffentlichung und {total_btc} von '
        f'{len(publications)} im gesamten Archivfenster. '
        'Publikationen ohne BTC-Referenz erlauben keinen gepaarten Vergleich.',
        "",
        "| Regel | Coin-Zeitpunkte | Rohsignale | Warnungen | In Abkühlzeit | Reife Warntreffer | "
        "Reife Fehlalarme | Warnungen offen | Trefferquote reifer Warnungen |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    control_lines = [
        "",
        "Kontrollen sind gepaarte Coin-Zeitpunkte ohne Rohsignal der jeweiligen Regel. "
        "Ein positives Fenster erreicht das im Scorer festgelegte Kursziel von +10 % innerhalb einer Stunde.",
        "",
        "| Regel | Kontrollen positiv | Kontrollen negativ | Kontrollen offen | "
        "Positive Episoden | Davon gewarnt | Verpasst |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for key, label in ARMS:
        metrics = cohort["arms"][key]
        decisions = [row for row in report["arms"][key]["decisions"] if row["publishedMs"] > freeze]
        if len(decisions) != metrics["eligibleDenominator"]:
            raise ValueError("Unvollständige Entscheidungsdaten für " + label)
        hits, misses = metrics.get("warning_hit", 0), metrics.get("warning_miss", 0)
        lines.append(
            f'| {label} | {len(decisions)} | {metrics["rawMatches"]} | {metrics["warnings"]} | '
            f'{metrics["cooldownSuppressed"]} | {hits} | {misses} | '
            f'{metrics["warningsWithUnknownOutcome"]} | {hit_rate(hits, misses)} |')
        controls = [row["outcomeStatus"] for row in decisions if row["rawMatch"] is False]
        positive, negative = controls.count("hit"), controls.count("miss")
        control_lines.append(
            f'| {label} | {positive} | {negative} | {len(controls) - positive - negative} | '
            f'{metrics["events"]} | {metrics["warnedEvents"]} | {metrics["missedEvents"]} |')
    common = cohort["arms"]["frozenBreakout"]
    lines += ["", f'Von den gemeinsamen Kursfenstern waren {common["positiveWindows"]} positiv, '
              f'{common["negativeWindows"]} negativ und {common["unknownOutcomes"]} offen. '
              f'Anteil positiver reifer Fenster {hit_rate(common["positiveWindows"], common["negativeWindows"])}.']
    return "\n".join(lines + control_lines) + "\n"


def timestamp_ms(report):
    value = report["rule"]["publishedAt"]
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
