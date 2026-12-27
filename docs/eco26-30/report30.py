import tempfile
from pathlib import Path
from audit30 import run
from controls28 import targets
from html import escape
def table(header,rows):
    print('<div><table><thead><tr>'+''.join('<th>'+v+'</th>' for v in header.split('|'))+'</tr></thead><tbody>')
    for row in rows:
        print('<tr>'+''.join('<td>'+escape(str(x))+'</td>' for x in row)+'</tr>')
    print('</tbody></table></div>')
def num(v):
    return f'{v:.2f}'.replace('.',',')
with tempfile.TemporaryDirectory() as d:
    a=run(Path(d)/'sample')
c=a['capital']
print("""<!doctype html><html lang="de"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Meridian · ECO26–30</title><style>
body{max-width:880px;margin:2.2rem auto;padding:0 16px;font:16px/1.53 system-ui;color:#172e42}
strong,summary,a{color:#006556}h1{line-height:1.13}h2{margin-top:2rem;font-size:1.24rem}div{overflow:auto}
table{width:100%;border-collapse:collapse;font-size:14px;white-space:nowrap}td,th{padding:.52rem;text-align:right}
td:first-child,th:first-child{text-align:left}th{background:#16334b;color:white}tr:nth-child(even){background:#edf5f5}
aside{padding:1rem;background:#fff2de;border-left:4px solid #c46c13}summary{cursor:pointer;padding:10px 0}
</style><strong>MERIDIAN　/　ECO26–30　·　27.12.2026</strong>
<h1>Orderbuchprüfung für ALGO 240 und WLD</h1>
<aside><b>Beide Modelle bleiben gesperrt.</b> Der Rekorder hat künstliche Daten lokal geschrieben und wieder eingelesen. Für keinen der 22 Modellabschlüsse ist ein vollständiges Ausführungspaar belegt.</aside>
<h2>Welche Quelle beantwortet welche Frage?</h2>""")
table('Quelle|Verwendung|Grenze',[
('OKX L2-Archiv','Kurs und Tiefe zur Börsenzeit','Dateiabdeckung und Zugang offen'),
('OKX books','Künftige Sequenz und lokaler Empfang','Nicht verbunden'),
('OKX books5 / BBO','Plausibilität der Spitze','Keine vollständige Änderungsfolge'),
('Maker108 und Altbestand','38 isolierte Stände','Kein zeitgleiches Kurspaar'),
('Order- und Kontobelege','Fills, Gebühren und Funding','Keine tatsächlichen Fills belegt')])
print("""<p>OKX beschreibt für <a href="https://www.okx.com/docs-v5/en/#order-book-trading-market-data-ws-order-book-channel">books</a> einen Startbestand mit bis zu 400 Preisstufen und Änderungen im 100-ms-Takt. Das <a href="https://www.okx.com/de/historical-data">L2-Archiv</a> kann historische Börsenstände liefern. Der damalige Empfang bei Meridian und eine hypothetische Orderankunft lassen sich daraus allein nicht bestimmen.</p>
<h2>44 Zeitbelege im Dezember 2026</h2><p>Die Uhrzeiten sind Bezugspunkte für eine spätere Archivprüfung. Bei ALGO ist es die protokollierte Befehlszeile, bei WLD der Empfang des Signals oder der Ausstiegskerze. Jede Prüfung braucht zusätzlich einen vorhergehenden vollständigen Buchstand, alle Änderungen und einen Folgebeleg.</p>""")
for sym,x in a['books'].items():
    print(f"<details><summary>{sym} · {x['reference_count']} Zeitpunkte an {len(x['dates'])} UTC-Tagen</summary>")
    table('Nr.|Seite|Beleg UTC|Art',[(r['number'],'Ein' if r['leg']=='entry' else 'Aus',r['reference_utc'][:23].replace('T',' '),dict(command='Aufruf',signal='Signal',bar_receipt='Kerze')[r['reference']]) for r in targets() if r['instrument']==sym])
    print('</details>')
print("""<h2>Technische Abnahme</h2><p>Zwei getrennte Rechenwege vergleichen Geld, Brief und Gesamtmenge je Seite. Beide künstlichen Datenströme enthalten je vier Nachrichten mit Startbestand, Änderung, Leerbestätigung und Folgeänderung. Bei einem Sequenzbruch ist ein neuer vollständiger Startbestand erforderlich. Die lokale Prüfsummenkette braucht für einen unabhängigen Manipulationsschutz einen getrennt verwahrten Abschlussbeleg.</p>
<h2>Kapital und wirtschaftliche Grenzen</h2>""")
table('Modell|Start USDT|Spitze USDT|Min. Barreserve¹|Stress netto²|Restpuffer bp',[(k,v['initial'],num(v['peak_entry']),num(v['min_cash_after_entry_and_fee']),num(v['stress_net']),num(v['stress_extra_bp'])) for k,v in c['books'].items()])
print(f"""<p>¹ Volles Einstiegsnominal plus Einstiegsgebühr bei getrennten Konten. Keine Schätzung der Margin. Die Positionen überlappten sich {c['overlap_minutes']} Minuten, mit maximal {c['peak_entry_usdt']} USDT Einstiegsnominal. Bei WLD zählt die gesamte Ausstiegskerze.</p>
<p>² Gebuchte Gebühren, separat erfasste Slippage und negative Funding-Salden je Abschluss verdoppelt, Gutschriften unverändert. Restpuffer je gehandeltem Nominal bis zum Nullergebnis. Keine annualisierten Beträge. ALGO hat keine gesonderte Slippagebuchung. Tatsächliche Handelskosten, Fixkosten, Steuern und Nettogewinn sind offen.</p>
<h2>Entscheidung</h2><p>Vor der Neubewertung sind die Abdeckung der 44 Zeitpunkte, belegte Empfangs- und Ankunftszeiten, gültige Kontraktdaten, vollständige Kosten und unabhängige Abnahme zu klären. Die statistischen Kriterien bleiben bestehen. Keine Aktivierung, keine Botänderung. M19.183 eingefroren und 2027 gesperrt.</p></html>""")
