"""Summarize one Solana Graduated Paper run from its append-only journal."""
import json
import sys
from collections import Counter
from decimal import Decimal
from pathlib import Path


def usdt(micro):
    return f"{Decimal(micro).scaleb(-6):+.6f}"


def report(rows):
    migrations = set()
    results = {}
    sales = {}
    ended = False
    for row in rows:
        event = row["type"]
        mint = row.get("mint")
        if event == "migration":
            migrations.add(mint)
        elif event == "sell":
            sales[mint, row["label"]] = row["netMicroUSDT"]
        elif event == "result":
            results[mint] = row
        elif event == "end":
            ended = True

    totals = [0, 0]
    wins = [0, 0]
    outcomes = Counter()
    details = []
    for mint in sorted(migrations):
        result = results.get(mint)
        if result is None:
            outcomes["unfinished"] += 1
            continue
        nets = [sales.get((mint, arm)) for arm in ("first", "plus5")]
        if not result["paired"]:
            outcomes["unpaired"] += 1
            continue
        if any(type(n) is not int for n in nets) or nets[1] - nets[0] != result["differencePlus5MinusFirstMicroUSDT"]:
            raise ValueError(f"Inconsistent paired sale records for {mint}")
        outcomes["paired"] += 1
        for i in range(2):
            totals[i] += nets[i]
            wins[i] += nets[i] > nets[1-i]
        details.append((mint, *nets))

    paired = outcomes["paired"]
    print("# Solana Graduated Paper")
    print(f"\nJournalstatus: {'beendet' if ended else 'unvollständig'}.")
    print(f"\n{len(migrations)} bestätigte Migrationen · {paired} vergleichbare Paare · "
          f"{outcomes['unpaired']} abgeschlossen ohne gültiges Paar · {outcomes['unfinished']} ohne Abschluss.")
    if not paired:
        print("\nNoch kein gepaarter Nettovergleich verfügbar.")
        return
    print("\n| Variante | Netto gesamt (USDT) | Besser je Migration |")
    print("|---|---:|---:|")
    for label, total, won in zip(("Sofort", "+5 Minuten"), totals, wins):
        print(f"| {label} | {usdt(total)} | {won} |")
    delta = totals[1] - totals[0]
    winner = "+5 Minuten" if delta > 0 else "Sofort" if delta < 0 else "Gleichstand"
    print(f"\nIm Gesamtvergleich: **{winner}**. Differenz (+5 Minuten minus Sofort): "
          f"**{usdt(delta)} USDT**. Gleichstände je Migration: {paired - sum(wins)}.")
    print("\nJe 100 USDT pro Einstieg. Netto laut Paper-Verkaufsquote einschließlich modellierter Kosten.")
    print("\n| Mint | Sofort netto | +5 Minuten netto | Differenz (USDT) |\n|---|---:|---:|---:|")
    for mint, first, later in details:
        print(f"| `{mint}` | {usdt(first)} | {usdt(later)} | {usdt(later-first)} |")


if __name__ == "__main__":
    with Path(sys.argv[1]).open() as journal:
        report(json.loads(line) for line in journal if line.strip())
