from pathlib import Path
import json
from statistics import median,mean
import time
import trio


def fmt(x):
    return f'{x:+.2f}'.replace('.',',')


def render(year,screen,portfolio):
    lines=['# Meridian · Robustheitsprüfung', '',
          'Historische Simulationen in USDT. Je Regel und Markt 1.000 USDT, keine Übernahme historischer Gewinne.',
          '', '## V12.151 und V12.155 · ALGO', '',
          'Binance USD-M bis einschließlich 30.11.2026 UTC. Die Zeiträume überlappen. '
          'Ohne 3 entfernt bis zu drei größte abgeschlossene Nettogewinner bei identischen Stückzahlen. '
          'Neu gewichtet passt die späteren Größen an das verbleibende Kapital an. Keine Ersatztrades.',
          '', '| Tage | Schwelle | Zu | Netto | Stress | Max. DD % | Ohne 3 | Stress ohne 3 | Neu gewichtet |',
          '|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for n in ('90','180','365'):
        for k,v in sorted(year['windows'][n].items()):
            r=v['fixed']
            lines.append(f"| {n} | {k} % | {r['closed']} | {fmt(r['net'])} | {fmt(r['stress'])} | "
                         f"{r['dd']:.2f} | {fmt(r['without3'])} | {fmt(r['stress_without3'])} | {fmt(r['resized_without3'])} |")
    lines+=['','## V12.154 · ALGO mit nachgezogenem Stopp', '',
            'Ab 1 % Schlussgewinn gilt frühestens ab der nächsten Kerze der höhere Wert aus Kostendeckung '
            'und höchstem Schlusskurs minus zweimal ATR(14). Bei Kurslücken zählt der schlechtere Eröffnungskurs. '
            'Spätestens nach vier Stunden wird geschlossen.', '',
            '| Tage | Schwelle | Stopp-Ausgänge | Netto | Δ fix | Stress | Ohne 3 | Max. DD % |',
            '|---:|---:|---:|---:|---:|---:|---:|---:|']
    for n in ('90','180','365'):
        for k,v in sorted(year['windows'][n].items()):
            r=v['trail']
            lines.append(f"| {n} | {k} % | {r['trailing_exits']} | {fmt(r['net'])} | {fmt(r['net']-v['fixed']['net'])} | "
                         f"{fmt(r['stress'])} | {fmt(r['without3'])} | {r['dd']:.2f} |")
    lines+=['',trio.render(portfolio),'','## V12.152 · Meridian Top 50', '',
            f"OKX · 30 Tage bis {trio.stamp(screen['cutoff'])} exklusiv. {len(screen['valid'])}/50 Märkte aus der festen Meridian-Liste. "
            'Die Auswahl ist rückblickend und kann Überlebensverzerrungen enthalten.', '',
            '| Schwelle | Modell | Ø Netto | Median | Ø Stress | Ø ohne 3 | Positiv |',
            '|---|---|---:|---:|---:|---:|---:|']
    for k in ('0.5','1.0','1.5','2.0'):
        for mode in ('fixed','trail'):
            values=[screen['rows'][c]['results'][k][mode] for c in screen['valid']]
            net=[v['net'] for v in values]
            lines.append(f"| {k} % | {mode} | {fmt(mean(net))} | {fmt(median(net))} | "
                         f"{fmt(mean(v['stress'] for v in values))} | {fmt(mean(v['without3'] for v in values))} | "
                         f"{sum(x>0 for x in net)}/{len(net)} |")
    lines+=['','Ausgeschlossen · '+(', '.join(sorted(set(screen['rows'])-set(screen['valid']))) or 'keine'),
            '', '| Markt · fix | 0,5 % | 1 % | 1,5 % | 2 % |', '|---|---:|---:|---:|---:|']
    for c in screen['valid']:
        lines.append('| '+c+' | '+' | '.join(fmt(screen['rows'][c]['results'][k]['fixed']['net']) for k in ('0.5','1.0','1.5','2.0'))+' |')
    lines+=['','Reversal inklusive 7 Basispunkten pauschal je Seite für Gebühren und Slippage sowie realisierter '
            'Fundingraten auf den Eröffnungskurs. Offene Positionen enthalten eine Ausstiegsreserve. '
            'Stress verdoppelt Handelskosten bei unverändertem Funding. Kerzenkurse garantieren keine Ausführung.',
            '', '[Langzeitdaten](year.json) · [Marktvergleich](screen.json) · [Short-Trio](trio.json)', '']
    return '\n'.join(lines)


if __name__=='__main__':
    out=Path('result')
    state=trio.run(time.time_ns()//1000000)
    view=render(json.loads((out/'year.json').read_bytes()),json.loads((out/'screen.json').read_bytes()),state)
    (out/'Dashboard.md').write_text(view)
