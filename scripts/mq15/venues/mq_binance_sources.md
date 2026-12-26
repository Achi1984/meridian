# ALGOUSDT · Binance USD-M

Geprüfter Zeitraum vom 29.11.2025 00:00 UTC bis 20.12.2026 23:45 UTC. 37.152 vollständige Viertelstunden und 1.161 Fundingbuchungen auf einem Achtstundenraster. Die ersten zwei Tage dienen dem Vorlauf für die Jahreskontrolle. Nur die zeitliche Schnittmenge mit dem OKX-Archiv für den direkten Vergleich verwenden. Die Daten sind bekannte Vergangenheit.

- 26 monatliche ZIP-Dateien für November 2025 bis November 2026 aus Binance Vision. SHA-256 aller Dateien stimmt mit dem Manifest in [V12.155 year.json](https://github.com/Achi1984/meridian/blob/d2c59557bebe8054f7b848ef7e09532198c7f4f8/year.json) überein.
- 20 Tagesdateien mit Kerzen vom 01. bis 20.12.2026. SHA-256 jeder Datei gegen die entsprechende .CHECKSUM von Binance Vision geprüft.
- Die 60 Fundingbuchungen im Dezember stammen aus der [Binance-Fundingabfrage](https://fapi.binance.com/fapi/v1/fundingRate?symbol=ALGOUSDT&startTime=1796083200000&endTime=1797811199999&limit=1000). Für diese JSON-Antwort ist nur der lokale Hash verfügbar. Die Berechnung verwendet die Rate. Abweichungen des Zeitstempels von der nominalen Abrechnung um höchstens 60 Sekunden werden auf die volle Stunde gesetzt.
- Gegenprobe mit [Artefakt 17437493105 aus #2199](https://github.com/Achi1984/meridian/actions/runs/50802565063/artifacts/17437493105), ZIP-SHA-256 0facf14057e5fdec60a9abd8071141cf32ff2c7fd30c8ce4959f47ea8dbaa977. Alle 17.760 Kerzen und 555 Raten vom 30.05. bis 30.11.2026 entsprechen exakt der archivierten ALGO.json. Deren SHA-256 a648f499213ebbd04c4f87e015c5ddce76c16f6a2d69a97fb43c5bcc7b1f7794 ist im [Sechsmonatsmanifest](https://github.com/Achi1984/meridian/blob/0789b56a9c31be388b72a5eff948ff496ee6fd1a/scripts/basket96/six/manifest.json) dokumentiert.
- Binance-Volumen in ALGO (Spalte mit Index 5). Der USDT-Umsatz (Index 7) liegt bei allen 37.152 Kerzen zwischen Tief mal Volumen und Hoch mal Volumen bei 0,0001 USDT Rundungstoleranz. Börsenübergreifend werden keine absoluten Volumina gleichgesetzt. Der Signalvergleich verwendet die jeweilige börseneigene Historie.

## Offline-Reproduktion

Vor 2027 Europe/Vienna die 47 exakt abgegrenzten Dateien laut mq_binance_manifest.json in ein Verzeichnis legen. Als Dateinamen den Text nach dem letzten Schrägstrich der jeweiligen URL einschließlich Query verwenden. JSON-Antwort unverändert als Originalbytes speichern. Das Skript greift ausschließlich lokal zu und verwirft veränderte Dateien.

    python mq_extract.py /pfad/archiv /pfad/neu.json

SHA-256 des Ergebnisdokuments fdb7f746f21e7f0fea9770a8f28098bc38167004f0aaedd0f4f5c9ed68049318. Keine Lücken, keine Interpolation, keine Kurs- oder Volumenskalierung. Historische Geld- und Briefkurse sowie reale Ausführungen sind nicht enthalten.
