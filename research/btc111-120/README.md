# BTC111–120 · Wo steht BTC nach dem ersten Rückfall?

[Vorabregeln #3587](https://github.com/Achi1984/meridian/issues/3587) · [Pfade](paths.csv) · [Zeitpunkte](states.csv) · [Richtung](direction.csv) · [Phasen](phases.csv)

**Ergebnis** · Von 44 Fehlschlägen waren 14 um 04:00 wieder auf oder hinter der Grenze. Die Warnung verpasste 30 und hätte sechs später intakte Ausbrüche ausgesondert. Alle Jahre sind bereits bekannte Historie. Keine Freigabe.

## BTC111–115 · Einheitlicher Verlauf

Alle 122 BTC81-Signale einschließlich des Tages ohne vollständige Altcoin-Markpreise. Ab 00:05 UTC alle fünf Minuten die Eröffnung bis zum jeweiligen Prüfzeitpunkt. Die Grenze bleibt das Extrem der 20 vorausgehenden Tageseröffnungen. Ziel ist die Lage nach 72 Stunden. Zwischenzeitliche Berührungen innerhalb einer Kerze bleiben unbekannt.

| Fehlschläge / Fälle um 04:00 UTC | 2024 | 2025 | 2026 Jan–Nov |
|---|---:|---:|---:|
| held · durchgehend außerhalb | 7/34 | 12/30 | 7/28 |
| inside · auf oder hinter Grenze | 7/8 | 4/5 | 3/7 |
| reclaimed · nach Rückfall erneut in Ausbruchsrichtung | 1/5 | 2/2 | 1/3 |

Bei Short bedeutet reclaimed ein erneutes Unterschreiten der Unterstützung. Das gesonderte Merkmal support_reclaim zählt jede strikte Rückeroberung nach oben beim Short, auch wenn sie wieder verloren ging. Nach vier Stunden waren es 14 Fälle, davon neun spätere Fehlschläge der Short-Richtung. Die vier Zeitpunkte 30, 60, 240 und 720 Minuten sind abhängige Beobachtungen. Nur 240 Minuten wurden vorab für die Portfolioprüfung gewählt.

## BTC116–118 · Phase und Datenabdeckung

Phase ist das Vorzeichen der BTC-Änderung von Tag −21 bis −1, ohne Ausbruchstag. OI-Abbau wie BTC101 von 00:05 bis 00:15. In positiver Phase scheiterten bei OI-Abbau 6/14, 3/5 und 0/9. Ohne Abbau waren es 4/19, 4/14 und 6/8. Die Vorjahre widersprechen einer allgemeinen Schutzwirkung.

[Abdeckung](coverage.csv) erweitert 35 archivierte Monatsanfänge auf vier Stunden. 6.914 Meldungen in 488 von 560 Viertelstunden. Börsen- und Empfangszeit müssen innerhalb der vier Stunden liegen. Leere Intervalle beweisen keine Abwesenheit von Liquidationen. Weiterhin nur drei Signaltage. Kein Filter.

## BTC119–120 · Wiederholung

Im Paket auf Basis #3580 mit Python 3.11+, pandas, NumPy und curl. Leere Caches laden die in BTC81 und BTC101 festgelegten öffentlichen Archive. Die alten Manifeste bleiben unverändert.

```sh
python path120.py
python -m unittest
(cd ../btc101-110 && python fetch110.py)
python coverage120.py
```

Optional check120.py mit state_ref.py von [Copilot #3591](https://github.com/Achi1984/meridian/pull/3591) Stand 558449d2571772e3a1a2d8b40ae37073da5109ba im PYTHONPATH. 488 historische und 1.000 synthetische Pfade stimmten überein.
