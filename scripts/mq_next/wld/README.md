# MQ06 · WLD 30 Minuten

Die 18 abgeschlossenen Modelltrades sind rechnerisch reproduzierbar. Alle 18 Signalempfänge lagen hinter der verwendeten Einstiegseröffnung, im Median 14,04 Minuten (0,78 bis 35,41). Ein ausführbarer Nettogewinn bleibt unbekannt. Die untersuchten Quellen enthalten keine zeitgestempelten Geld- und Briefkurse mit ausreichender Stückzahl. Der in results.json ausgewiesene Wert null ist kein Gewinn von 0 USDT.

| Modell | Signale | Abschlüsse | Netto USDT | Ohne drei beste Gewinne |
|---|---:|---:|---:|---:|
| Original | 42 | 18 | +11,51 | −5,87 |
| Alle Signale um eine Kerze verzögert | 42 | 17 | +5,38 | −11,99 |
| Alle Signale um zwei Kerzen verzögert | 42 | 20 | +12,34 | −5,03 |
| Protokollierte Einstiege, erste 30-Minuten-Eröffnung nach Empfang | 18 | 16 | +7,57 | −9,80 |
| Kürzerer 15-Minuten-Ausschnitt, ursprüngliche Einstiegszeit | 12 | 12 | +8,76 | −8,60 |
| Gleiche Auswahl, erste 15-Minuten-Eröffnung nach Empfang | 12 | 10 | +13,10 | −4,25 |

42 Ausbrüche wurden aus den 48 jeweils vorangehenden abgeschlossenen Kerzen berechnet. Die unabhängige Rechnung prüft Zeiten, Richtungen, Ausstieg, Modellpreise, Funding und Netto je Abschluss. 100 USDT je Einstieg, pro Seite 8 Basispunkte Gebühr und 5 Basispunkte Preisabschlag, 2 % Stopp vor 6 % Ziel bei Doppelberührung, maximal 24 Stunden, Gegenrichtung dreht die Position. Nur eine gleichzeitige Position. Die Gewinnentfernung ändert die verbleibenden Abschlüsse nicht.

Die starren Verzögerungen sind Sensitivitätsproben. Bei einer Verzögerung von 30 Minuten kann die modellierte Order noch vor Empfang liegen. Nur für die 18 ursprünglichen Einstiege ist der Empfang im abgeschlossenen Journal dokumentiert. Die beiden empfangsbasierten Vergleiche verwenden diese vorselektierten Signale und berechnen Ausstiege samt Funding und Platzbelegung neu. Sie erlauben keine Aussage über alle 42 Signale. Für den kürzeren Ausschnitt müssen mindestens 24 Stunden nach dem späteren Einstieg einschließlich Zeitablaufkerze vorliegen. Alle 444 überlappenden Halbstundenkerzen stimmen mit den aggregierten Viertelstunden überein. Sämtliche Resultate sind Kerzenmodelle. Keine Auswahl des besten Zeitversatzes.

## Reproduktion

Im Unterordner mit Python 3.11+ vor 2027 (Europe/Vienna) ausführen.

    python mq06.py
    python -m unittest -v

- forward.json und source.json entsprechen wld-breakout-forward.json und wld-cubrik-source.json auf c557c1a65d0923dad178b2d2f274cd99271bd9f9, Daten bis 26.12.2026 15:30 UTC exklusiv. 763 bestätigte Kerzen einschließlich 48 Vorlaufkerzen.
- overlap.json enthält Zeit und OHLC aus alt-results/WLD.json im GitHub-Artefakt 17409008188 ab 11.12.2026 18:00 UTC bis 21.12.2026 00:00 UTC exklusiv. Archiv SHA-256 5dba9b5517ea388bb595a3708ed431cf150dafe72906ee36badc9065f68dcebe, dokumentiert unter scripts/reversal240/study.py.
- quote_price prüft synthetisch die erste Buchaktualisierung nach Empfang, Handelsseite, Menge und Ablaufzeit. Für einen belastbaren historischen Test fehlen Buchaktualisierungen sowie die Zuordnung zu Ein- und Ausstieg einschließlich Latenz. Es wurden keine Orders ausgelöst.
