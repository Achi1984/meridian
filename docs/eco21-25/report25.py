from matrix25 import matrix
from replay import fixture,simulate,DAY
from html import escape

def table(header,rows):
    print('<div><table><thead><tr>'+''.join('<th>'+v+'</th>' for v in header.split('|'))+'</tr></thead><tbody>')
    for row in rows:
        print('<tr>'+''.join('<td>'+escape(str(x))+'</td>' for x in row)+'</tr>')
    print('</tbody></table></div>')

m=matrix()['books']
print("""<!doctype html><html lang="de"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Meridian · ECO21–25</title><style>
body{max-width:880px;margin:2.2rem auto;padding:0 16px;font:16px/1.53 system-ui;color:#172e42}
strong,summary{color:#006556}h1{line-height:1.13}h2{margin-top:2rem;font-size:1.24rem}div{overflow:auto}
table{width:100%;border-collapse:collapse;font-size:14px;white-space:nowrap}td,th{padding:.52rem;text-align:right}
td:first-child,th:first-child{text-align:left}th{background:#16334b;color:white}tr:nth-child(even){background:#edf5f5}
aside{padding:1rem;background:#fff2de;border-left:4px solid #c46c13}summary{cursor:pointer;padding:10px 0}
</style><strong>MERIDIAN　/　ECO21–25　·　27.12.2026</strong>
<h1>Ausführung bleibt unbelegt</h1>
<aside><b>0 von 22 Abschlüssen mit nachgewiesenem Ein- und Ausstieg.</b> Die Simulation prüft die Verarbeitung künstlicher Orderbücher. Der tatsächliche Nettogewinn bleibt unbekannt.</aside>
<h2>Welche Belege liegen vor?</h2>""")
table('Modell|Abschlüsse|Kursstände|Kleinster Abstand¹|Testfälle|Freigabe',[(('ALGO 240' if k=='ALGO' else k),len(x['rows']),x['snapshots'],str(x['min_gap_ms']/1000).replace('.',',')+' s',x['synthetic_cases'],'Gesperrt') for k,x in m.items()])
print("""<p>¹ Absoluter Abstand zum nächstgelegenen protokollierten Zeitbeleg. Bei ALGO 240 ist das der Programmaufruf. WLD verwendet Signalempfang und Empfang der Ausstiegskerze. Keiner dieser Zeitstempel belegt eine Orderankunft. 171 Maker108-Dateien lieferten 13 Kursstände. Dazu kommen 23 ALGO-Tiefenbilder und zwei ältere ALGO-Kurse.</p>
<h2>Chronologie der einzelnen Abschlüsse</h2>
<p>Alle Zeiten in UTC, Dezember 2026. Abstände in Sekunden zum nächsten Kursstand, negativ für frühere Kurse. Nicht als Ausführung verwendet. Für ALGO setzt der Simulator am Aufruf an, für WLD am Signalempfang. Die vollständige WLD-Kerze lag später vor. Die Uhrzeiten sind Untergrenzen für einen hypothetischen Ablauf.</p>""")
for k,b in m.items():
    print('<details><summary>'+k+' · '+str(len(b['rows']))+' Abschlüsse</summary>')
    table('Modellstart|Beleg Einstieg|Beleg Ausstieg|Abstand ein|Abstand aus|Prüfung',[(r['start'][8:16],r['entry'][8:19],r['exit'][8:19],*[f'{t/1000:+.3f}'.replace('.',',') for t in r['offsets_ms']], 'Reihenfolge offen' if r['state']=='ORDER_UNRESOLVED' else ('Signal nach Kerzenschluss' if r['after_bar'] else 'synthetisch')) for r in b['rows']])
    print('</details>')
print("""<p>Am 16.12. um 16:30 lagen WLD-Einstieg und Stop im selben Balken. Die Reihenfolge blieb ungeklärt. Für diesen Abschluss wird kein synthetischer Gewinn berechnet.</p>
<h2>Was prüft die Simulation?</h2>
<p>Für 21 Zeitabläufe jeweils drei künstliche Kursbewegungen. Die Entscheidung sieht nur empfangene Kurse. Das Testbuch kann sich vor der simulierten Ankunft ändern. Jede Seite nutzt die verfügbare Tiefe. Bei Lücken, veralteten Kursen oder zu wenig Volumen gibt es kein vollständiges Netto.</p>
<p>Beispiel für einen erfundenen Kauf mit drei Einheiten. Die erste Ebene deckt nur zwei Einheiten, daher wird die zweite benötigt. Werte in künstlichen Tick-Lots, ohne Bezug zu USDT oder zur historischen Performance. Kursänderung je Seite gegenüber dem unveränderten Testbuch.</p>""")
table('Testgebühr|2 Ticks günstiger|Unverändert|2 Ticks teurer',[(fee,*[str(float(simulate(fixture(sym,1,DAY+1000,DAY+10000,shift=i))['synthetic_net'])).replace('.',',') for i in (-2,0,2)]) for sym,fee in [('TEST_ALGO','7 bp'),('TEST_WLD','8 bp')]])
print("""<h2>Kosten und Abnahme</h2>
<p>Für Hosting, GitHub Actions, Speicher, KI, Daten und Arbeitszeit fehlen vollständige Abrechnungen samt Zuordnung. Der Kostenprüfer verlangt je Posten eine eindeutige ID, einen Betrag in Cent und Anteile von insgesamt 100 %. Nullbeträge benötigen ebenfalls einen Beleg.</p>
<p><b>Offen bleiben</b> die tatsächlichen Ausführungspreise, Vollkosten, gemeinsame Kapitalbindung, unabhängige externe Prüfung und die statistische Freigabe. Die 63 technischen Fälle sind keine zusätzlichen Handelssignale. Die 18 extern entwickelten Referenzvergleiche betreffen die synthetische ALGO-Abrechnung. Kein neuer externer Prüflauf.</p>
<aside>Empfehlung für Christoph · Keine Kapitalfreigabe. Vor einer erneuten Bewertung sind zeitgleiche Orderbücher mit Volumen, reproduzierbare Zeitstempel und Kostenbelege erforderlich. Alle Bots und M19.183 unverändert. 2027 gesperrt.</aside></html>""")
