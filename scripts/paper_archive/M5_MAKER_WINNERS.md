# M5.19 · Maker108 und V12.136 einzeln archivierbar

Bezug: #3236, #3231, #3239, #3276. `m5_maker_winners.py` ist eine reine Offline-Sperre. Sie liest ein Dossier je ID (JSON-Liste), schreibt nichts, startet nichts und entscheidet keinen Stopp. Sie nennt nur Blocker. Ohne Blocker heißt „vorbereitet“, nicht „gestoppt“.

```sh
python3 scripts/paper_archive/m5_maker_winners.py dossiers.json
python3 -m unittest discover -s scripts/paper_archive
```

## Geprüft pro ID (Maker108 und V12.136 getrennt)

1. **ZIP-Abdeckung**: Jede gelistete ID ist gesichert. Abgelaufene oder abgewiesene ohne Kopie, Kopien ohne Inventareintrag und leere Listen blockieren.
2. **Historien**: Checkpoints zeitlich geordnet, ohne doppelte Prüfsumme. Die Summe der Ausstiege ergibt das realisierte Ergebnis, ihre Zahl die Abschlüsse.
3. **Kosten**: Gebühren, Funding und Stress-Ergebnis müssen vorhanden und endlich sein.
4. **Negative Ergebnisse**: Realisiert und gesamt müssen beide strikt negativ und ausdrücklich ausgewiesen sein. Mindestens 30 bestätigte Abschlüsse sind erforderlich. Offene Positionen bleiben offen, nie als verkauft.
5. **Stichprobe**: Deterministisch (Seed + SHA-256), bis 20 gesicherte ZIPs, alle müssen übereinstimmen.
6. **Rücklesen**: Manifest aus Git gleich dem lokal erzeugten.
7. **Sperre pro ID**: Schreiber `maker108.yml` bzw. `winners140.yml`, Schreibsperre und Wiederanlaufsperre belegt.

## Grenzen unter der jeweiligen Schreibsperre

Beide Schreiber speisen weitere Konsumenten. Jeder davon muss separat gesichert sein, sonst bleibt die ID im Betrieb: Tiefe (`depth.json`, V12.144), Ablehnungen, Maker136, ein eigener Winners-Sammler und die übrigen Konten (25 Konten, Diagnostik, V12.145-Index). Ein eigener Winners-ZIP-Sammler existiert im Repository noch nicht (nur `winners_evidence.validate_zip`). Er ist als Voraussetzung für V12.136 nötig und gehört in einen eigenen Auftrag mit Schreibsperre. Hier nicht umgesetzt: Workflows, Aktivierung, Schreiben auf Datenzweige, Änderungen an Orders, Positionen oder Limits.
