"""Private offline rendering. Never commit snapshots or the rendered page."""
import csv,sys,json
from html import escape
from datetime import datetime,timezone
from pathlib import Path
from collections import defaultdict


def groups(path,now):
    items=defaultdict(list)
    with path.open(encoding='utf-8-sig') as f:
        for x in list(csv.reader(f,delimiter=';'))[1:]:
            g,name,stamp,state,unit=x[:5]
            age=(now-datetime.fromisoformat(stamp)).total_seconds()/3600 if stamp else None
            if age is not None and age<0:
                raise ValueError('future')
            items[g,unit].append((float(x[8].replace(',','.')) if x[8] else None,age,x))
    for (g,unit),rows in sorted(items.items()):
        rank=0
        data=[]
        for pct,age,x in sorted(rows,key=lambda a:(a[0] is None,-(a[0] or 0),a[2][1])):
            active=pct is not None and age is not None and age<=24
            rank+=int(active)
            data.append([rank if active else '',x[1],x[8],x[7],x[9],x[10],x[11],
                         x[12],x[2].replace('T',' ')[:16],round(age,1) if age is not None else '',
                         x[14],x[15],x[16],x[3],x[17]])
        yield g+' · '+unit,data


def table(title,header,rows):
    def cell(x):
        return escape(str(x)) if x!='' else '–'
    return ('<h3>'+escape(title)+'</h3><div><table><thead><tr>'+
            ''.join('<th>'+cell(x)+'</th>' for x in header)+'</tr></thead><tbody>'+
            ''.join('<tr>'+''.join('<td>'+cell(x)+'</td>' for x in row)+'</tr>' for row in rows)+
            '</tbody></table></div>')


def render(folder,now,target):
    if now.year!=2026:
        raise ValueError('locked')
    sections=list(groups(folder/'inventory.csv',now))
    count=sum(len(g) for _,g in sections)
    ranked=sum(bool(row[0]) for _,g in sections for row in g)
    page="""<!doctype html><html lang="de"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Meridian · M21 Ranglisten</title>
<style>body{max-width:1180px;margin:auto;padding:20px;background:#f3f6fa;color:#172f46;font:16px/1.5 system-ui}h1{line-height:1.1}h2{border-top:2px solid #287671;padding-top:12px;margin-top:35px}h3{margin:24px 0 6px}p{max-width:78ch}div{overflow:auto;max-height:70vh;border:1px solid #dce5ed;border-radius:10px}table{width:100%;border-spacing:0;font:14px/1.4 system-ui;white-space:nowrap;font-variant-numeric:tabular-nums}th,td{text-align:right;padding:8px 11px;background:white}th{position:sticky;top:0;background:#163553;color:white;z-index:2}td:nth-child(2),th:nth-child(2){position:sticky;left:0;text-align:left;font-weight:bold}th:nth-child(2){z-index:3}tr:nth-child(even) td{background:#e8eff5}strong,a{color:#006d65}nav{display:flex;gap:15px;flex-wrap:wrap}</style>
<strong>MERIDIAN &nbsp; / &nbsp; M21.01–50 &nbsp; / &nbsp; PRIVAT</strong><h1>Konten &amp; Strategie-Vergleiche</h1>
<nav><a href="#paper">Konten</a><a href="#agents">Cubrik</a><a href="#history">Backtests</a><a href="#scan">Marktvergleich</a></nav>"""
    page+=f'<h2 id="paper">{count} Einträge · {ranked} mit Rang</h2><p>Auswertung am {now:%d.%m.%Y um %H:%M} UTC. Reihenfolge nach gemeldeter Nettorendite je Gruppe und Einheit. Ohne Rang bei fehlender Rendite oder Daten älter als 24 Stunden. Laufzeiten, Kosten und offene Bewertungen unterscheiden sich. Ein Strich steht für einen fehlenden Wert. Tabellen seitlich wischen für Details.</p>'
    for title,rows in sections:
        page+=table(title,['Rang','Konto','Netto %','Netto','Max. DD %','Offen','Abschlüsse','Stunden','Stand UTC','Alter h','Kosten','Funding','Stress netto','Status','Hinweise'],rows)
    page+='<h2 id="agents">Cubrik</h2><p>Getrennte Statusübersicht. Letzter Lauf nur bei aktiven Agenten. Keine zusätzliche Kontorendite abgeleitet.</p>'
    page+=table('Agenten',['Status','Agent','Letzter Lauf UTC','Ergebnis'],[[s,n,t[:16].replace('T',' '),r] for n,s,t,r in json.loads((folder/'cub.json').read_text())])
    page+='<h2 id="history">Historische Modelle</h2><p>RE nach niedrigstem Calmar in acht Fällen, M20 nach kleinstem Netto in vier Fällen. Extremwerte können aus verschiedenen Fällen stammen. RE141 setzt die volle modellierte Verzinsung voraus. Die Wochenprüfung entfernt die fünf besten positiven Wochen. Keine Freigabe.</p>'
    def read(name):
        with Path(__file__).with_name(name+'.csv').open() as f:
            return list(csv.DictReader(f))
    def fmt(x):
        return f'{float(x):.3f}'.replace('.',',') if x else ''
    for family,cols,labels in [('RE',['min_calmar','min_cagr_pct','max_dd_pct','min_without5weeks'],['Min. Calmar','Min. % p.a.','Max. DD %','Min. ohne 5 Wochen USD']),('M20',['min_net','max_dd_pct','min_without5weeks','early_14','late_14'],['Min. USDT','Max. DD %','Min. ohne 5 Wochen','Früh 14 bp','Spät 14 bp'])]:
        page+=table(family,['Rang','Strategie']+labels,[[x['rank'],x['model']]+[fmt(x[k]) for k in cols] for x in read('historical') if x['group']==family])
    page+='<h2 id="scan">Marktvergleich</h2><p>2016–2019 und 2020 bis November 2026. Volatilität annualisiert. Die Kennzahl setzt die mittlere absolute Bewegung der letzten 20 Intervalle ins Verhältnis zu Hin- und Rückkosten auf 250 USD. Keine Gewinnprognose. Kein Modell besteht alle Tests.</p>'
    page+=table('USD · gemeinsame Handelstage',['Fenster','Markt','Monate auf Platz 1','Volatilität %','Max. DD %','Ø Verhältnis'],[['Früh' if x['era']=='early' else 'Spät',x['asset'],x['leaders']+' / '+x['months'],fmt(x['vol_pct']),fmt(x['dd_pct']),fmt(x['mean_ratio'])] for x in read('markets')])
    page+='<h3>Kapitalverteilung auf 1.000 USD</h3><p>2016–2019 und 2020 bis November 2026 sind getrennte Simulationen. Jeweils 25 % pro Markt gegen 40 % für den führenden Markt und je 20 % für die übrigen. BTC führt im Basisfall in 130 von 131 Monaten. Ab 2020 liefert ein fester BTC-Anteil von 40 % dasselbe Ergebnis. Die maximale Verlustgrenze von 15 % wurde in jedem Fall überschritten. Tageswerte sind zeitversetzt und keine garantierten Ausführungspreise.</p>'
    page+=table('Netto in USD nach modellierten Kosten',['Zeitraum','Verzögerung','Kosten','Gleichgewicht','Scanner','Starr 40 % BTC','Rückgang Scanner %','Ohne 5 beste Monate'],[['Früh' if x['era']=='early' else 'Spät',x['lag']+' Tage',x['mult']+'×']+[fmt(x[k]) for k in ('equal_net','net','static_net','dd','ex5')] for x in read('scores')])
    page+='<p>Historische Entwicklungsdaten bis 30.11.2026. 2027 bleibt gesperrt. Kein automatischer Abruf und keine Handelsfunktion.</p></html>'
    target.write_text(page,encoding='utf-8')
    print(count,ranked)


if __name__=='__main__':
    render(Path(sys.argv[1]),datetime.fromisoformat(sys.argv[2]),Path(sys.argv[3]))
