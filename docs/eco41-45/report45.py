import json
from datetime import datetime,timezone
from pathlib import Path
from decimal import Decimal
m=json.loads((Path(__file__).resolve().parents[1]/'matrix45.json').read_text())
def fmt(v,n=4):
    return f'{Decimal(v):.{n}f}'.replace('.',',')
print("""<!doctype html><html lang="de"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Meridian · ECO41–45</title>
<style>body{margin:auto;max-width:980px;padding:4%;font:16px/1.5 system-ui;color:#132d43}h2{border-top:2px solid #08786d;padding-top:12px}strong{color:#965000}div{overflow:auto}table{width:100%;border-collapse:collapse;font:14px system-ui;white-space:nowrap}td,th{padding:9px;text-align:right}th{background:#153853;color:white}tr:nth-child(even){background:#eaf4f5}@media print{div{overflow:visible}td,th{padding:4px;font-size:10px}h2{break-after:avoid}}</style>
<main>MERIDIAN · 27.12.2026 · ECO41–45
<h1>Was die Orderbücher belegen</h1>
<strong>Freigabe gesperrt · Keine bestätigten Ausführungen</strong>
<p>Priorität hat die Wartezeit vor dem ALGO-Aufruf. Bei WLD entscheidet die tatsächliche Ausführungszeit. Zwei Beobachtungen drehen das Vorzeichen der Summe. Die bisherigen Paper-Ergebnisse bleiben unverändert.</p>
<p>Nur Betriebsdiagnose im Dezember. Die Entwicklung endet mit Daten vom 30.11.2026. M19.183 bleibt eingefroren und 2027 gesperrt.</p>""")
for a in ('ALGO','WLD'):
    x=m[a]
    if a=='ALGO':
        print("""<h2>ECO41 · ALGO 240</h2><p>Vier Einstiege mit 25,70 Minuten medianer Wartezeit vor dem Aufruf. Der Prozess selbst dauerte über alle acht Vorgänge 0,728 bis 1,331 Sekunden. Verglichen werden das letzte Buch vor Aufruf und das erste nach Protokollierung des Ergebnisses. Zeitbezug in der Tabelle ist das Ergebnis. Der Vergleich erfasst die lange Wartezeit davor nicht.</p><p>Die technische Prüfung verlangt 97 bestätigte Kerzen und eine lückenlose Zeitkette bis zur Ausführungsbestätigung. Nur an künstlichen Fällen getestet. Die Testfristen sind keine Handelsregeln.</p>""")
    else:
        print("""<h2>ECO42 · WLD</h2><p>Zeitbezug ist die erste Berührung des bestehenden 2-%-Stopps im Handelsarchiv. Das erste spätere Buch folgt nach 1 bis 9 ms. Bis zum protokollierten Kerzenempfang vergingen im Median 27,23 Minuten. Das späte Vergleichsbuch liegt unmittelbar vor diesem Empfang. Zwei getrennte Berechnungen stimmen für alle elf Berührungen und Folgebücher überein.</p><p>Nr. 6 und 16 tragen zusammen 11,0977 USDT bei. Ohne sie beträgt die Differenz −1,7172 USDT. Das zeigt die Konzentration. Alle Fälle bleiben in der Wertung.</p>""")
    print(f"<p>Später ungünstiger in {x['worse']} Fällen, günstiger in {x['better']}, gleich in {x['equal']}. <b>Summe {fmt(x['sum'],5)} USDT</b>, Median {fmt(x['median'],5)} USDT.</p>")
    print('<div><table><tr><th>Nr.</th><th>Vorgang</th><th>Bezug UTC · Dez.</th><th>Folgebuch ms</th><th>Früh</th><th>Spät</th><th>Δ USDT</th></tr>')
    for r in x['rows']:
        t=datetime.fromtimestamp(r['ref']/1000,timezone.utc).strftime('%d. %H:%M:%S.%f')[:-3]
        print('<tr>'+''.join(f'<td>{v}</td>' for v in [r['n'],'Einstieg' if r['leg']=='entry' else 'Ausstieg',t,r['ms'],fmt(r['earlier_price'],8),fmt(r['later_price'],8),fmt(r['later_disadvantage'],5)])+'</tr>')
    print('</table></div><p>Mengengewichtete Buchpreise bei identischer Seite und Menge. Positive Δ bedeuten einen späteren Nachteil vor Gebühren. Keine realisierten Gewinne oder belegten Einsparungen.</p>')
print("""<h2>ECO43 · ALGO 480 bleibt unvollständig</h2><p>5 von 6 Vorgängen, 2 von 3 vollständigen Paaren. Für den Ausstieg am 27.12. um 00:09:45 UTC lieferten beide geprüften OKX-Archivpfade keinen Datensatz. Auch der Katalog lieferte keinen Treffer. Der fehlende Ausstieg gehört zum einzigen Paper-Verlust. Kein Ersatzpreis und keine Rangfolge.</p>
<h2>ECO44 · Wie viele unabhängige Vergleiche wären nötig?</h2>
<p>Einseitiger exakter Vorzeichentest gegen 50 %, Gleichstände zählen als Misserfolg. Gleiche Risikovorgabe, vorab festgelegter passiver Vergleich nach Kosten. Bonferroni mit 5 % geteilt durch K Versuche, mindestens 80 % Teststärke. Die Annahmen sind Szenarien. K ist ungeklärt.</p>
<table><tr><th>K</th><th>Erfolgsannahme</th><th>Intervalle</th><th>Mindesterfolge</th></tr>""")
for r in m['power']['scenarios']:
    print(f"<tr><td>{r['k']}</td><td>{r['win_percent']} %</td><td>{r['n']}</td><td>{r['critical_wins']}</td></tr>")
print("""</table><p>Die Intervalle müssen unabhängig sein und dieselbe Erfolgswahrscheinlichkeit haben. Ein- und Ausstiege zählen nicht einzeln. Der Test prüft die Häufigkeit, die Gewinnhöhe bleibt offen. Alle bisherigen Freigabehürden gelten weiter.</p>
<h2>ECO45 · Entscheidung</h2><p><strong>Keine Freigabe.</strong> Für ALGO fehlen zeitgerechte Ausführungsbelege, für WLD die tatsächlichen Stoppausführungen. ALGO 480 braucht die fehlende Tagesdatei. Vor jeder statistischen Bewertung sind Versuchszahl und unabhängige Beobachtungseinheit zu belegen. Die externe Abnahme durch Claude und Copilot steht aus.</p>
<p>Quellen im Prüfpaket · events40.json, diagnostics35.json, l245, matrix45.json und README.md in end45.</p></main></html>""")
