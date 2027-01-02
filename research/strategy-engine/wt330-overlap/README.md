# WT330 · Überlappung vor Belegung

[Vorab #3959](https://github.com/Achi1984/meridian/issues/3959) · 02.01.2027 · eine Datenprüfung, kein Fehlversuch, keine neue Handelsvariante. [Eingabe #3924](https://github.com/Achi1984/meridian/blob/3dc1b2ebc95ae6a531d3eec370d5203290d442fa/research/wt330/ledger.csv) · 2.–22. Mai 2026 UTC nach Kaskadenkerze.

**Gleiche Startzeiten zusammenzufassen reicht nicht.** Unter den bekannten Signalen überschneiden sich 273 marktübergreifende Paare mit verschiedenen Starts, davon 147 AVAX/SOL, 107 LINK/SOL und 19 AVAX/LINK. Weitere 15 Paare starten gleichzeitig. Ein Signal kann in mehreren Paaren vorkommen. Für spätere Tests dürfen Fenster derselben zusammenhängenden Gruppe nicht auf Training und Prüfung verteilt werden. Zusätzlichen Indikatorvorlauf gesondert absichern.

| signal=1 | Zeilen | Starts | Starts mehrerer Märkte | Zeitblöcke | Größter Block in Zeilen | Max. disjunkte Fenster |
|---|---:|---:|---:|---:|---:|---:|
| optional=0 | 146 | 132 | 13 | 6 | 54 | 33 |
| Inkl. unbestätigter Kandidaten | 597 | 467 | 116 | 6 | 199 | 53 |

Die zweite Zeile enthält die erste. Sie beschreibt eine Hülle möglicher Zeitfenster bei fehlenden Liquidationsmeldungen. Die 8.995 versetzten Paare darin sind keine beobachteten Marktbestätigungen. 594 von 1.512 Marktstunden blieben laut #3924 unbekannt. Keine Aussage über unabhängige Stichprobengröße, echte Belegung, PnL oder Drawdown. Die ursprünglichen 7 bp je Seite und Funding bleiben unberührt.

## Methode und Reproduktion

WT330 zählt Viertelstunden ab 1. Mai UTC. Geschlossene Intervalle vom modellierten Einstieg k+2 bis einschließlich last. Alle Fenster eines Starts liegen im selben Block. Marktspezifische Fenster für Paarzählungen beibehalten. Zeitlich sortierte aktive Menge und Auswahl nach frühestem Ende gegen explizite Balkenmengen, Graphkomponenten und dynamische Programmierung geprüft. Auch indirekte Verbindungen bilden einen Block. Der SQL-Test zählt versetzte Marktpaare direkt aus der CSV. Gleiche Datenbasis, keine neue Marktstichprobe.

Im Modulordner mit Python ab 3.10 und lokal verfügbarem Quellcommit ausführen.

```sh
export LEDGER="$(mktemp)"
git show 3dc1b2ebc95ae6a531d3eec370d5203290d442fa:research/wt330/ledger.csv > "$LEDGER"
python3 -m unittest -v
python3 audit.py "$LEDGER" | cmp - result.json
rm "$LEDGER"
```

Alternativ LEDGER auf die unveränderte verlinkte CSV setzen. Der SHA256-Abgleich ist zwingend. Acht Tests bestanden, Wiederholung bytegleich.
