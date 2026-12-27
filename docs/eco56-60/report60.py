from gate60 import run,D
from datetime import datetime,timezone
def ts(t):return datetime.fromtimestamp(t/1000,timezone.utc).strftime('%d. %H:%M:%S.%f')[:-3]
def fmt(x,n=4):return f'{D(x):.{n}f}'.replace('.',',')
def table(head,rows):
    print('<div><table><tr>'+''.join('<th>'+v+'</th>' for v in head.split('|'))+'</tr>')
    for row in rows:print('<tr>'+''.join('<td>'+str(v)+'</td>' for v in row)+'</tr>')
    print('</table></div>')
m=run()
rows=m['rows']
print("""<!doctype html><html lang="de"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Meridian · ECO56–60</title>
<style>body{margin:auto;max-width:970px;padding:4%;font:16px/1.5 system-ui;color:#162f46}h2{border-top:2px solid #08786d;padding-top:12px}strong{color:#934400}div{overflow:auto}table{width:100%;border-collapse:collapse;font:14px system-ui;white-space:nowrap}td,th{padding:9px;text-align:right}th{background:#153853;color:white}tr:nth-child(even){background:#eaf4f5}@media print{div{overflow:visible}td,th{padding:4px;font-size:10px}h2{break-after:avoid}}</style>
<main>MERIDIAN · 27.12.2026 · ECO56–60
<h1>ALGO 240 überschreitet unter Stress in allen vier Fällen das Budget</h1>
<strong>Freigabe gesperrt.</strong> Das letzte sichtbare Orderbuch genügt zur Mengenberechnung. Es garantiert keinen Kauf innerhalb des Limits. Ein späterer Preisanstieg genügte bereits im Normalfall für eine Überschreitung.
<h2>ECO56 · Was der frühere Lauf belegt</h2>
<p>Alle vier Signale wurden aus je 97 Kerzen und Fundingdaten rekonstruiert. Die Prüfsummen stimmen nach Bereinigung minimaler Darstellungsabweichungen in zwei Kerzen. Die GitHub-Ausgabe belegt, wann die Daten spätestens vorlagen. Lokaler Kursempfang, Entscheidung und tatsächliche Ausführung sind unbekannt. Alle Zeiten im Dezember 2026 in UTC.</p>""")
table('Nr.|Modellstart|Daten belegt|Buchalter ms|Kaufbuch|Haltedauer min',[[r['n'],ts(r['start']),ts(r['reference']),r['reference']-r['pre_ts'],ts(r['entry_ts']),fmt(D(r['exit_ts']-r['entry_ts'])/60000,2)] for r in rows])
print("""<h2>ECO57–58 · Was die feste Menge kostet</h2>
<p>Die Menge basiert auf der letzten Verkaufsseite vor der Ausgabe. Jeder Kontrakt umfasst 10 ALGO. Budget je Fall 1.000 USDT einschließlich Einstiegsgebühr. Das erste Buch nach einer angenommenen Sekunde Reaktionszeit bestimmt die Kaufkosten. Der Ausstieg bleibt am ursprünglichen Modellstart plus 240 Minuten mit derselben Reaktionszeit. Die verkürzte Haltedauer begrenzt die Vergleichbarkeit.</p>""")
table('Nr.|Kontrakte|Geplant|Beim Kauf|Unter Stress|Normalfall',[[r['n'],r['lots'],fmt(r['planned']),fmt(r['debit']),fmt(r['stress_debit']),'Über Budget' if r['over'] else 'Im Budget'] for r in rows])
print("""<h2>ECO59 · Handelsrechnung in USDT</h2><p>Gebühren von 7 Basispunkten je Seite. Negatives Funding ist eine Gutschrift. Die Stressrechnung verdoppelt Gebühren, Nachteile gegenüber der Buchmitte und belastendes Funding. Fall 1 ist nur eine hypothetische Vergleichsrechnung. Im Stressfall ist keine der vier Mengen finanzierbar.</p>""")
table('Nr.|Kaufwert|Verkaufswert|Gebühren|Funding|Netto|Stress hypothetisch',[[r['n']]+[fmt(r[k]) for k in ('buy','sell','fees','funding','net','stress')] for r in rows])
print(f"""<p>Die drei Fälle im Normalbudget ergeben zusammen {fmt(m['subset_net'],2)} USDT. Fall 3 trägt davon 30,32 USDT. Die Rechnung verwendet einzelne Paper-Ausgangsbestände. Die tatsächliche Entwicklung eines durchgehenden Kontos bleibt offen.</p>
<h2>ECO60 · Entscheidung</h2>
<p><strong>Keine Aktivierung.</strong> Als nächsten Schritt nur mit künstlichen Daten prüfen, ob eine feste Preisgrenze einschließlich Gebühren den Kapitalbedarf auch bei Preissprüngen und Teilausführungen wirksam begrenzt. Keine nachträgliche Anpassung an die vier Ereignisse.</p>
<p>Zwei getrennte Rechenwege stimmen überein. 27 synthetische Fälle mit archivierten Claude- und Copilot-Modulen geprüft. Externe Abnahme, Vollkosten, Steuern und statistischer Vorteil offen. M19.183 eingefroren und 2027 gesperrt.</p>
<p>Quellen im privaten Paket · proof, tape40, raw60, clock56.json, replay60.json, counter59.json und gate60.json.</p></main></html>""")
