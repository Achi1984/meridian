from datetime import datetime
from html import escape
from zoneinfo import ZoneInfo


def when(ms):
    return datetime.fromtimestamp(ms/1000, ZoneInfo('Europe/Vienna')).strftime('%d.%m. %H:%M')


def money(n):
    return '–' if n is None else f'{n:,.2f}'.replace(',', ' ').replace('.', ',')


def render(at, rows, count, digest):
    labels = {'paper': 'Paper', 'forward': 'Vorwärtstest', 'legacy': 'Altvergleich'}
    cards = []
    for r in rows:
        role = r['role']
        notes = r['notes']
        coverage = ''
        if role == 'legacy':
            coverage = f" · {r['covered_closed']}/{r['closed']} abgedeckt"
        name = escape(r.get('name', r['branch']))
        cards.append(f"""<article data-group="{role}" data-gap="{int(any(
            'Funding' in s or 'Kosten' in s for s in notes))}">
        <div>{labels[role]} · {when(r['observed_ms'])} · {escape(r['health'])}</div>
        <h3>{name}</h3>
        <strong>{money(r['total_net_usdt'])}</strong> USDT netto
        <p>Start {money(r['initial_usdt'])} USDT · {when(r['start_ms'])}<br>
        {r['open']} offen · {r['closed']} beendet{coverage}</p>
        Kosten {money(r.get('reported_cost_usdt'))} · Funding {money(r.get('reported_funding_usdt'))}
        <footer>{escape(' · '.join(notes))}</footer></article>""")
    return """<!doctype html><html lang="de"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Meridian · Betriebsstatus</title>
<style>
*{box-sizing:border-box}body{margin:auto;max-width:1120px;padding:24px 16px 48px;
background:#091923;color:#e8f4fc;font:15px/1.5 system-ui}header,article,aside{border-radius:16px;padding:18px}
header{background:#12313c}h1{font-size:clamp(26px,5vw,43px);margin:6px 0}
h3{margin:8px 0;font-size:18px}strong{font-size:24px;font-variant-numeric:tabular-nums}
b,div{color:#74e0ce}div{font-size:13px}aside{background:#232e37;margin:12px 0}
section{display:grid;gap:12px;grid-template-columns:repeat(auto-fit,minmax(min(310px,100%),1fr))}
article{background:#102631;border:1px solid #26424d}p,small{color:#c1d3de}
button{color:#edf6fb;background:#153241;border:1px solid #416373;border-radius:22px;
padding:12px 14px;margin:4px 4px 4px 0;font:inherit;cursor:pointer}
button[aria-pressed=true]{color:#082126;background:#74e0ce}
footer{color:#ffd08c;margin-top:8px}small{overflow-wrap:anywhere}output{display:block;margin:10px 0}
</style><header><b>MERIDIAN &nbsp; / &nbsp; BETRIEB</b>
<h1>Konten im Überblick</h1>""" + f"""Momentaufnahme vom {when(at)} Uhr Wien · 2026
<p>20 Paperkonten · 5 Vorwärtstests · 7 Altvergleiche</p>
<b>25 von 25</b> aktuellen Konten mit stimmigem Saldo. Alle sind im Bericht als aktuell („fresh“) markiert.
Die Zeit pro Karte zeigt die letzte Beobachtung. Die Prozessverfügbarkeit bleibt offen.</header>
<aside><b>Prüfbedarf</b> · Bei 14 Konten fehlt die Kostenaufteilung. Vier BTC-Vergleiche haben
Fundinglücken. Ihr Gesamtergebnis bleibt offen. Beide Young-Konten melden je 9 blockierte und
32 verpasste Einstiege. Die Zähler allein erklären die Ursache nicht.</aside>
<p>Alle Beträge in USDT. Das gemeldete Netto kann offene Positionen enthalten.
Kosten und Funding sind bereits nach der jeweiligen Quelllogik berücksichtigt und werden hier
nicht erneut abgezogen. Bei MR bedeutet positives Funding eine Gutschrift. Ein Strich steht für fehlende Angaben.
Unterschiedliche Startzeiten und gemeinsame Signale schließen eine einfache Rangliste aus.</p>
<nav aria-label="Ansicht">""" + ''.join(
        f'<button type="button" data-filter="{k}" aria-pressed="{str(k=="all").lower()}">{v}</button>'
        for k, v in {'all':'Alle', **labels, 'gap':'Kostenlücken'}.items()) + f"""</nav>
<output aria-live="polite">32 Konten</output><section>{''.join(cards)}</section>
<p><small>Quelle · v12-winners140/report.json · Git-Blob {digest}<br>
{count} Quelldateien mit geprüfter Git-ID. Bei Altvergleichen sind nur Dateiintegrität und
Berichtsabdeckung geprüft. Keine Einzeltrade-Abnahme. Kein automatischer Abruf.</small></p>""" + """
<script>
const buttons=document.querySelectorAll('button')
for(const button of buttons)button.onclick=()=>{
 const key=button.dataset.filter
 for(const b of buttons)b.setAttribute('aria-pressed',String(b===button))
 let n=0
 for(const a of document.querySelectorAll('article')){
  a.hidden=!(key==='all'||a.dataset.group===key||(key==='gap'&&a.dataset.gap==='1'))
  if(!a.hidden)n++
 }
 document.querySelector('output').textContent=n+' Konten'
}
</script></html>"""
