from monitor import report, Path, sys, datetime, Counter
from datetime import timezone
from html import escape

def fmt(v):
    return f'{v if abs(v)>.00005 else 0:,.4f}'.replace(',', ' ').replace('.',',')

data, slots = report(Path(sys.argv[1]),Path(sys.argv[2]))
assert len(data)==25 and sum(d[2] for d in data)==71 and sum(d[3] for d in data)==5
print('''<!doctype html><html lang="de"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Meridian · Kosten und Zeitlücken</title><style>
*{box-sizing:border-box}body{font:16px/1.5 system-ui;color:#162e3e;background:#f1f5f6;max-width:1050px;margin:auto;padding:16px}
header,section,article{background:white;border-radius:15px;padding:20px;margin:12px 0}
header{background:#123548;color:white}header small{color:#93e5d7;letter-spacing:1px}
h1,h2,p{margin:8px 0}h1{font-size:clamp(25px,4vw,36px)}h2{font-size:20px}
table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}td,th{text-align:right;border-bottom:1px solid #dfe7ea;padding:9px 5px}
th:first-child,td:first-child{text-align:left}th{font-size:14px;color:#245265}
button{border:1px solid #46717b;border-radius:24px;padding:10px 15px;background:white;color:#174454;font-size:15px;margin:4px 0}
button[aria-pressed=true]{background:#145e60;color:white}a{color:#145e60}
article{border-left:5px solid #d78a28}b{color:#126766}small{font-size:14px}output{display:block;margin:10px 0}
@media(max-width:820px){body{padding:9px}header,section,article{padding:14px}
#cost thead{display:none}#cost tr:not([hidden]){display:grid;grid-template-columns:1fr 1fr;border-top:2px solid #b2c9cb;padding:10px 0}
#cost td:first-child{grid-column:span 2;font-weight:650}#cost td:nth-child(2){grid-column:span 2;text-align:left}
#cost td:before{content:attr(data-label);font-size:13px;color:#476570;display:block}
#cost td{font-size:15px;text-align:left}td,th{padding:6px 3px}}
@media print{button{display:none}tr{break-inside:avoid}}
</style><header><small>MERIDIAN &nbsp; / &nbsp; BETRIEBSPRÜFUNG</small><h1>Kosten und Zeitlücken</h1>
27.12.2026 · 17:18 Uhr Wien · Momentaufnahme
<p>25 Konten · 71 Abschlüsse · 5 offene Positionen</p></header>
<section><h2>Konten in USDT</h2><p><b>Netto = Brutto − Handelskosten + Funding</b></p>
Positive Fundingbeträge sind Gutschriften. Die fünf offenen MR-Positionen enthalten eine geschätzte Ausstiegsgebühr.
Die Konten überlappen sich und haben unterschiedliche Startzeiten. Die Zahlen eignen sich nicht zum Addieren.
<p><button aria-pressed="true" data-key="all">Alle</button> <button aria-pressed="false" data-key="paper">Paper</button> <button aria-pressed="false" data-key="forward">Vorwärtstest</button> <button aria-pressed="false" data-key="open">Mit Position</button></p><output aria-live="polite">25 Konten</output>
<table id="cost"><thead><tr><th>Konto</th><th>Zu / Offen</th><th>Brutto</th><th>Kosten</th><th>Funding</th><th>Netto</th></tr></thead><tbody>''')
for b,role,n,o,*values in data:
    print(f'<tr data-role="{role}" data-open="{o}"><td>{escape(b)}</td><td data-label="Abgeschlossen / offen">{n} / {o}</td>')
    for col,v in zip(['Brutto','Kosten','Funding','Netto'],values):
        print(f'<td data-label="{col}">{fmt(v)}</td>')
    print('</tr>')
print('''</tbody></table><p><small>Gerundet auf vier Nachkommastellen. Grundlage sind simulierte Buchungen. Nicht enthalten sind Steuern, KI- und Betriebskosten. Die sieben Altvergleiche sind separat geführt.</small></p></section>
<section><h2>Maker · 37 simulierte Orders</h2>19 vollständig ausgeführt · 3 teilweise ausgeführt · 15 ausgelaufen. Die 37 protokollierten Fundingbuchungen stimmen mit Menge, Preis und Satz überein. Ob die Ausführungen an der Börse möglich gewesen wären, bleibt offen.</section>
<article><h2>Young · ausgelassene Viertelstunden</h2>
<p>Vom 22. bis 27. Dezember fehlten je 32 Intervalle. 31 davon betrafen beide Varianten. Die Anzahl möglicher Handelssignale in diesen Zeiträumen bleibt unbekannt.</p>
<table><tr><th>Uhrzeit Wien</th><th>Fixed</th><th>Adaptive</th></tr>''')
def local(t):
    return datetime.fromtimestamp(t/1000,timezone.utc).strftime('%H:%M')
series=[Counter(local(t+3600000) for t in slots[k]) for k in ('fixed','adaptive')]
for t in sorted(set(series[0])|set(series[1])):
    print(f'<tr><td>{t}</td><td>{series[0][t]}</td><td>{series[1][t]}</td></tr>')
print('''</table><p>Beim <a href="https://github.com/Achi1984/meridian/actions/runs/52106994232">Lauf vom 27.12.</a> startete Adaptive um 13:15:24 Uhr, Fixed um 13:15:35 Uhr. Die Varianten speicherten 13:00 und 13:15 Uhr. Das passt zur Wartezeit von 30 Sekunden nach Kerzenschluss. Der genaue Zeitabruf der Börse fehlt im Protokoll.</p>
<p>Empfehlung für die nächste technische Prüfung. Je Lauf den vorgesehenen Zeitpunkt, die Börsenzeit und den gespeicherten Kerzenschluss gemeinsam erfassen. Keine nachträglichen Einstiege.</p></article>
<small>Offline-Auswertung · keine Überwachung im Hintergrund · keine Handelsfreigabe</small>
<script>
for(const b of document.querySelectorAll('button')) b.onclick=()=>{
 const k=b.dataset.key
 for(const x of document.querySelectorAll('button')) x.setAttribute('aria-pressed',String(x===b))
 let n=0
 for(const r of document.querySelectorAll('#cost tbody tr')){
  r.hidden=!(k==='all'||k===r.dataset.role||(k==='open'&&Number(r.dataset.open)>0))
  if(!r.hidden)n++
 }
 document.querySelector('output').textContent=n+' Konten'
}
</script></html>''')
