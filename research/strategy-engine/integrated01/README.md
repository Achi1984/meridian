# Meridian 24/7 · Erster integrierter Prüfzyklus

[Vorabplan #3981](https://github.com/Achi1984/meridian/issues/3981) · 02.01.2027 · Versuch 1 · ausschließlich offline.

Der Zyklus verbindet die Zeitprüfung mit der Marktphase und einem lokalen SQLite-Journal. Bei fehlerhaften Daten gibt er einen Sperrgrund zurück. Auch ein gültiger Zustand erlaubt derzeit **keinen Einstieg**. Das Modul verändert keine bestehenden Positionen, sendet keine Orders und startet keinen Dienst.

## Reproduktion mit Python 3.12

Im Modulordner ausführen.

```sh
python3 -m unittest -v
python3 replay.py | diff -u result.json -
```

Der kurze Lauf nutzt die abgeleiteten Tagesdaten und 63 Stichtage. Für den vollständigen Nachbau zusätzlich 37 lokale Monatsdateien gemäß archives.sha256 und das unveränderte [Wochenpanel](https://github.com/Achi1984/meridian/blob/3e0cc0172921a7e9fd0520b7f51882fbb6fa8e3d/research/strategy-engine/mera/panel.csv) angeben.

```sh
python3 replay.py --cache "$BTC_ARCHIVES" --panel "$ME_PANEL"
```

Quelle sind die bereits geprüften [Binance-Spotarchive](https://data.binance.vision/?prefix=data/spot/monthly/klines/BTCUSDT/1m/) aus [#3968](https://github.com/Achi1984/meridian/pull/3968), November 2023 bis November 2026. Nur BTCUSDT. Prüfsumme, Monatsfolge, Archivinhalt, Minutenraster, Anfangs- und Schlusszeit in Millisekunden bzw. ab 2025 Mikrosekunden, OHLC in ganzen Cent, positives Basisvolumen und positive Handelszahl sind Pflicht. Bei Fehler bricht die Rekonstruktion ab. Keine Lückenfüllung.

## Was ein Durchlauf entscheidet

1. Genau 228 fortlaufende, vollständig abgeschlossene UTC-Tage bis einschließlich gestern. Der Eingang muss bestätigt und spätestens zum Entscheidungszeitpunkt verfügbar sein. Im historischen Lauf ist der Tageswechsel als früheste Verfügbarkeit modelliert. Echte Empfangszeiten sind unbekannt.
2. Grundlage aus #3968 ist der Vergleich des letzten Schlusses mit dem 200-Tage-Mittel und dessen Veränderung über 28 Tage. Gleichstand zählt als unten bzw. fallend. Alle vier Grundzustände bleiben getrennt gespeichert.
3. Stress hat Vorrang bei mindestens 10 % Rückgang vom höchsten der letzten sieben Tagesschlusskurse. Sonst seitwärts, wenn die absolute Änderung über 20 Tagesabstände höchstens 20 % des gesamten absoluten Wegs beträgt. Die übrigen Zustände sind Aufwärtsbewegung, Erholung, Korrektur oder Abwärtsbewegung. Diese Regeln sind vorab festgelegte Hypothesen.
4. Ein Eintrag je Modell und UTC-Stichtag. Gleiche Wiederholung liefert denselben Befund. Änderungen des historischen Fensters sperren die Beobachtung ohne den ersten Eintrag zu überschreiben. Die Testwiedergabe nutzt Arbeitsspeicher, der Neustarttest eine temporäre Datei.

## Ergebnis auf bekannten Daten

1.621.440 Minuten, 1.126 Tage, 899 tägliche Beobachtungen vom 16.06.2024 bis 01.12.2026 UTC. Alle 63 Grundzustände stimmen mit dem bisherigen Wochenpanel überein. 176 Wechsel der erweiterten Phase.

| Phase | Tage |
|---|---:|
| Seitwärts | 442 |
| Aufwärts | 218 |
| Abwärts | 120 |
| Korrektur | 44 |
| Stress | 40 |
| Erholung | 35 |

Der Vergleich belegt Reproduzierbarkeit. Er misst weder Vorhersagequalität noch Rendite. Die Tagesauflösung erfasst keine Notfälle innerhalb des Tages. Die Häufigkeit der Wechsel ist vor der Entwicklung eines Strategiewechsels auf Verzögerungen und unnötige Umschichtungen zu prüfen. Für den nächsten Schritt fehlen tatsächlich empfangene Zeitstempel, ein unabhängiger Marktfeed und synchronisierte ausführbare Preise. Bestätigungsflag und Zeitpunkt sind im Offline-Modul Eingaben des Aufrufers.

## Unabhängige Gegenrechnung

[Claude #3985](https://github.com/Achi1984/meridian/pull/3985) prüft die Definition beider Phasenlabels. [Copilot #3984](https://github.com/Achi1984/meridian/pull/3984) prüft die UTC-Fenster. Die nachfolgenden Befehle setzen lokal verfügbare, geprüfte Commits voraus. Die beiden Python-Referenzen werden ausgeführt.

```sh
refs=$(mktemp -d)
git show 93aa3bd58b1070bb24c20e6ab4f5c8e59b35135a:research/it3981-copilot/reference.py > "$refs/copilot.py"
git show 3460528f0fca10c612ef859b552aa1068a678cf4:research/it3981-claude/reference.py > "$refs/claude.py"
python3 crosscheck.py "$refs/copilot.py" "$refs/claude.py"
```

899 gültige Fenster und Phasen bestätigt, 3.596 beschädigte Fenster gesperrt. Vier Störungen je Stichtag betreffen Länge, Duplikat, Zukunft und eine fehlende Minute. Dazu zehn lokale Tests, acht bei Copilot und zwölf bei Claude. Beide Referenzen prüfen dieselben Daten mit getrenntem Code. Die Marktstichprobe ist nicht unabhängig.
