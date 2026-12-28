# ECO106–110 · Prüfung vom 28.12.2026

Entwicklungsgrenze 30.11.2026. Nur bestehende Betriebsbelege aus Dezember sowie künstliche Tests. Keine neue Handelsregel. Keine Freigabe. Prüfcode für das private Paket unter end110/. Python 3.12.16, SciPy 1.17.0, NumPy. Im entpackten Hauptordner ausführen.

    sha256sum --quiet -c pins110.txt
    (cd end110 && sha256sum --quiet -c SHA256SUMS && python -B -m unittest -q)
    python -B end110/audit.py | cmp - results110.json
    (cd raw105/obs && python -B roles.py && python -B custody.py && python -B blind.py) | cmp - roles110.txt

Letzte Prüfung nur in geeigneter isolierter Linux-Umgebung gemäß ROLES.md. Prüfsummen im Paket sichern die Übertragung, keine Aussage über die Herkunft der privaten Daten. GitHub enthält keine Kontodaten.

## ECO106 · V2 bis V5

Quelle für das Format ist scripts/ai_scalper/compare.py im Branch codex/meridian-maker-v2-v5-forward-20261220. Laut legacy-maintenance.md läuft dieser Vergleich getrennt vom älteren V3. Für eine Offline-Kopie von start.json, checkpoint.json und status.json aus /data/maker-v2-v5-20261220 mit gleichem Stichtag bis Ende 2026 gilt folgender Aufruf.

    python -B end110/accounts.py /pfad/zur/kopie

Der Abgleich ist mit synthetischen Konten geprüft. Er stellt keine Verbindung her und belegt weder laufenden Betrieb noch Vollständigkeit des zugrunde liegenden Journals. V2 nutzt base.depth_test. Der Zeitstempel 1797758734 gehört zum anderen V3. Beteiligungsmerkmale im Alt-CSV sind keine eigenständigen Salden. Aktuelle Originalexporte fehlen.

## ECO107 · Gold

Cubrik-Demoabruf über 20 Tage am 28.12. auf XAU/USD und XAU/USDT eingeschränkt, mit dem früheren Auszug abgeglichen. Die Schwelle ist der verbleibende Buchgewinn nach hypothetischen 14 Basispunkten auf beide Umsätze, geteilt durch die Summe aus Einstiegsnominal mal tatsächlicher Haltedauer in Tagen je Teilverkauf, mal 10.000. Die lineare Tagesbelastung ist eine Sensitivität. Finanzierung kann auch eine Gutschrift sein. Für den Nachweis fehlen zeitlich zugeordnete Originalbuchungen einschließlich Finanzierung und Ausführungsabweichung.

## ECO108 · Zeitfolge

ALGO vergleicht vorhandene Logzeiten mit der modellierten Buchausführung. Keine Aussage über echte Empfangszeiten. WLD prüft alle 18 abgeschlossenen Basiseinträge und durchsucht zwei UTC-Tagesarchive von OKX nach der ersten Berührung der modellierten Stopps. Keine tatsächlichen Fills abgeleitet. Spätere Journalerfassung bedeutet nicht automatisch verspätete Order. Ein früherer unabhängiger Ausführungsbeleg fehlt.

## ECO109 · Grenzen

Zehn Bereiche gesperrt. Die lokale Prüfung mit künstlichen Daten zeigt keine Produktionsrechte. Offen bleiben Quellrechte und Zeitstempel, ETF-Auktionen und Kapitalmaßnahmen, getrennte Konten, unabhängige Sicherung und Wiederherstellung am Zielsystem, externe Gegenprüfung in Issue 3031.

## ECO110 · Eigenständiger zukünftiger Nachweis, kein Startbeschluss

Nur neue unberührte Zeiträume nach separater Vorabregistrierung. Keine Verlängerung oder Verwertung des gesperrten Jahres 2027. Vor jeder Beobachtung eine belastbare Obergrenze K aller Versuche, ein fixes Enddatum, die Mindesttage und den einmaligen Prüfzeitpunkt fixieren. Bei fehlender Abdeckung keine Bestätigung und kein Nachholen. Nicht nach günstigen Zwischenergebnissen stoppen. Für 91 Tage nur die hypothetische Teststärke des einseitigen Tagesvergleichs mit 0,05/K. Unabhängige Bernoulli-Tage sind eine Planannahme. Zeitliche Abhängigkeit, fehlende gemeinsame Ausführungen und weitere Hürden können die Aussagekraft mindern. Die Jahreswerte sind aufgerundete Szenarien bei 60, 75 oder 100 nutzbaren Tagen jährlich, keine Prognose.

Unverändert gelten die zusätzlichen Netto-, ETF-, Kosten-, Zufalls- und Periodenhürden aus STATISTIK.md. Auch ein positiver Zukunftsbefund hebt das negative frühe Fenster nicht auf. Kein Ersatz durch einen alternativen Test. M19.183 bleibt unverändert.
