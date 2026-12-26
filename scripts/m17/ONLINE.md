# M17.08–09 · Online-Beobachtung

[Erster Bericht](FIRST_ONLINE.md) · [Auftrag #2533](https://github.com/Achi1984/meridian/issues/2533)

ChatGPT führt den Bericht vom 27. bis einschließlich 31.12.2026 um 07:30 Uhr Wiener Zeit mit dem festen Commit 0cb7b86ab9821b5e124f03a9e2ad991c240a30be aus. Die Ausführung erfolgt getrennt vom Server und von den Paperbots. Spätere Änderungen werden nicht ungeprüft übernommen. Kein Dauerprozess. Keine Anmeldung an einer Börse. Ab Wiener Jahreswechsel verweigert der Abruf den Start.

Aus scripts/m17, Python 3.11+ und curl, ohne API-Schlüssel:

    python3 -B brief.py
    python3 -B online.py
    python3 -B -m unittest -q

Vier öffentliche [OKX-Marktdatenabfragen](https://www.okx.com/docs-v5/en/#order-book-trading-market-data-get-candlesticks) pro Lauf, BTC-USDT und ETH-USDT je 1H und 4H, je 100 Kerzen. Nur abgeschlossene Kerzen. UTC-Zeiten bezeichnen den Schluss. Unvollständige, veraltete oder widersprüchliche Daten stoppen den Bericht. Bei Störungen keine Schätzung.

M17.04 liefert die Phase aus Stundenkursen. M17.06 prüft fünf Regeln pro Markt an den letzten sechs abgeschlossenen Vierstundenfenstern. M17.07 baut die Regelbeschreibung aus derselben Funktion wie im Forschungsarchiv und prüft die Kennungen gegen die fixierten zehn Versuche. Kein Nachtrainieren. M17.08 berechnet die Bedingungen unabhängig und vergleicht alle vollständig überlappenden 1H- und 4H-Kurse (OHLC). Beide Reihen kommen von OKX, keine unabhängige zweite Börse. M17.09 fasst zusammen.

Ein Treffer ist eine Bedingung, keine simulierte Order. Keine Gewinnerfreigabe. Keine Doppelzählung als Trades. Die historische Einstufung beruht ausschließlich auf der Untersuchung 2020–23. Live-Volumen ist der Quotewährungsumsatz. Keine Weitergabe an Bots, keine Accountdaten und keine Eingriffe in Deployment oder Dashboard.
