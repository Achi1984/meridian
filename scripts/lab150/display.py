"""Human-readable companion to report.json."""
from datetime import datetime, timezone
from math import fsum
import repair


def stamp(ms):
    return datetime.fromtimestamp(ms/1000,timezone.utc).strftime('%d.%m.%Y %H:%M UTC')


def fmt(x):
    return '–' if x is None else f'{x:+.2f}'.replace('.',',')


def table(group,rows):
    lines=['| Markt / Regel | Zu | Offen | Netto | Stress | Kosten | Funding | Max. DD % |',
           '|---|---:|---:|---:|---:|---:|---:|---:|']
    for name,r in sorted(rows.items(),key=lambda x:-x[1]['net']):
        cost=r['fees']+r.get('slippage',0)
        lines.append(f"| {name} | {r['closed']} | {r['open']} | {fmt(r['net'])} | "
                     f"{fmt(r['stress'])} | {cost:.2f} | {fmt(r['funding'])} | {r['dd']:.2f} |")
    if group=='reversal' and rows:
        lines.extend(['','**Mittelwert je Konto** · gleich gewichtet über die verfügbaren Märkte.', '',
                      '| Schwelle | Märkte | Zu gesamt | Ø Netto | Ø Stress |',
                      '|---|---:|---:|---:|---:|'])
        for key in ('0.5','1','1.5','2','adaptive'):
            arms=[r for name,r in rows.items() if name.split('/')[1]==key]
            if arms:
                avg=[fmt(fsum(r[f] for r in arms)/len(arms)) for f in ('net','stress')]
                lines.append(f"| {key} | {len(arms)} | {sum(r['closed'] for r in arms)} | {avg[0]} | {avg[1]} |")
    return lines


def render(d):
    p=d['portfolio']
    lines=['# Meridian · Strategievergleich', '',
           f"**Daten bis {stamp(d['end'])}** · Nur Paper · USDT · Stundenabschluss exklusiv",
           '', '## V12.150 · Eigenständiges Kombi-Portfolio','',
           f"Start {stamp(d['launch'])} · 1.000 USDT · 50 % Reversal, 50 % Short. "
           "Freie Anteile bleiben unverzinst.",'']
    if d['gaps']:
        lines+=['**Fehlende Marktstände** · '+', '.join(d['gaps'])+'. Betroffene Werte fehlen.', '']
    if d['end']<=d['launch']:
        lines+=['Wartet auf den ersten vollständigen Stundenabschluss nach Start.', '']
    elif p['missing']:
        lines+=['**Bewertung offen** · '+', '.join(p['missing']), '']
    lines+=['| Kontowert | Netto | Stress netto | Freier Anteil |','|---:|---:|---:|---:|',
            f"| {fmt(p['equity'])} | {fmt(p['net'])} | {fmt(p['stress'])} | {p['cash_weight']:.0%} |",
            '', '| Richtung | Bester Kandidat | 21 Tage Stress | 9 Tage netto | 9 Tage Stress | Aufnahme |',
            '|---|---|---:|---:|---:|---|']
    for g,v in d['picks'].items():
        k=v['candidate']
        check=d['check'][g].get(k,{})
        lines.append(f"| {g} | {k or '–'} | {fmt(d['train'][g].get(k,{}).get('stress'))} | "
                     f"{fmt(check.get('net'))} | {fmt(check.get('stress'))} | {v['selected'] or 'Cash'} |")
    lines+=['','Auswahl vor Start fixiert. Pro Richtung höchster Stressgewinn unter den zulässigen Kandidaten. '
            'Mindestens fünf Abschlüsse in der Entwicklung, zwei in der Kontrolle. In beiden Abschnitten '
            'müssen realisierter Gewinn, Netto und Stress positiv sowie der maximale Rückgang unter 15 % sein. '
            'Kein Nachrücken und keine Übernahme früherer Gewinne.', '']
    if d.get('repair'):
        lines+=[repair.render(d['repair']), '']
    else:
        lines+=['BTC-Fundingprüfung nicht verfügbar.', '']
    for key,label in [('forward','Vorwärtsvergleich'),('history','Historischer Vergleich über 30 Tage')]:
        lines+=['## '+label,'']
        if key=='history':
            lines+=[f"{stamp(d['cutoff']-30*86400000)} bis {stamp(d['cutoff'])}. "
                    'Der durchgehende Lauf ist von den beiden getrennt gestarteten Auswahlzeiträumen zu unterscheiden.', '']
        if not any(d[key].values()):
            lines+=['Noch keine bewertbaren Zeitfenster.', '']
            continue
        for g,title in [('reversal','V12.146/147 · Reversal, Schwellen in Prozent'),('short','V12.148 · Short')]:
            lines+=['### '+title,'']+table(g,d[key][g])+['']
    lines+=['## Rechenbasis', '',
            'Jede Variante startet mit 1.000 USDT. Netto enthält offene Bewertungen mit Ausstiegsreserve. '
            'Positives Funding ist eine Gutschrift. Kosten umfassen Ein- und Ausstieg. '
            'Reversal verwendet den ursprünglichen pauschalen Satz von 7 Basispunkten je Seite. '
            'Short verwendet 5 Basispunkte Gebühr und 3 Basispunkte Slippage pro Seite. '
            'Stress verdoppelt die Handelskosten bei denselben Stückzahlen. Funding bleibt unverändert. '
            'Alle Füllungen sind simuliert. Kerzenkurse belegen keine ausführbare Orderbuchtiefe.', '',
            'Die adaptive Schwelle ist das Vierfache der Standardabweichung von 96 vorherigen '
            '15-Minuten-Logrenditen, begrenzt auf 0,5 bis 2 %. Der letzte Messblock bleibt außen vor.', '',
            '[Rohbericht](report.json) · [Methode](https://github.com/Achi1984/meridian/blob/main/scripts/lab150/README.md)', '']
    return '\n'.join(lines)
