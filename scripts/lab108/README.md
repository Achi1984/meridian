# V12.105–108 · Historischer Vergleich

[Ursprünglicher GitHub-Lauf](https://github.com/Achi1984/meridian/actions/runs/50839860755) · [Vorwärtstest](../maker108/README.md)

Zwei Portfolios mit je zwölf Kombinationen aus Einstieg, Umsatzfilter und Ausstieg. Über 24 vollständige UTC-Monate und beide Jahre separat ergeben sich 72 Rechnungen. Jeder Lauf startet mit 5.000 virtuellen USDT. Die Jahre sind kein unberührter Validierungszeitraum, da der jüngste Abschnitt bereits untersucht wurde.

- V12.105 prüft den Mindestumsatz. Historische Geld-Brief-Spannen und Warteschlangen sind aus Kerzen nicht ableitbar.
- V12.106 vergleicht den statischen Korb mit den 100 umsatzstärksten verfügbaren Kontrakten des Vormonats. Der Umfang hängt von der Archivabdeckung ab. Nur ASCII-Handelssymbole, Ausschlussliste für bekannte Stablecoins, Indizes und Rohstoffe. Bei nicht erreichbarem Archivverzeichnis ist die Auswahl auf eine feste Kandidatenliste beschränkt. Quelle und Ausnahmen stehen im Manifest.
- V12.107 vergleicht den Zeitablauf mit einem vorzeitigen Ausstieg bei 1 % Rücklauf ab mindestens 3 % Schlusskursgewinn.
- V12.108 rechnet vom 01.12.2024 bis einschließlich 30.11.2026 auf Binance USD-M. Monatliche ZIP-Dateien werden gegen veröffentlichte SHA-256-Prüfsummen geprüft. Fehlende Daten im geplanten Haltefenster führen zum Ausschluss. Das kann Ergebnisse verzerren. Der Orderbuchtest verwendet OKX mit eigenen Ausführungsregeln.

Manuell über den Workflow V12.108 Two years oder lokal mit Python aus dem Repository-Hauptverzeichnis ausführen.

```sh
export PYTHONPATH=scripts/lab108:scripts/lab102:scripts/basket96:scripts/reversal240:scripts
python3 -m unittest discover -s scripts/lab108
python3 scripts/lab108/data108.py historical
python3 scripts/lab108/replay108.py historical results
```

Der Zielordner für den Abruf muss leer sein. Für identische Wiederholungen das unveränderte Datenpaket panel108 verwenden. Die Auswertung schreibt RESULTS.md, results.csv und coverage.csv.
