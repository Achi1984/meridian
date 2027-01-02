"""#3963: offline descriptive comparison. No broker, no selection for trading."""
import csv
import hashlib
from datetime import date
from itertools import combinations, product
from math import fsum, isfinite
from pathlib import Path
from statistics import correlation, mean, stdev
from prepare import calendar

ROOT = Path(__file__).resolve().parent
DIGEST = '84bdc1531f143a1e879e47dced288498dd8cb85d80925b6794c07cce3ed518dc'
NAMES = ['TTF135','ALGO','WLD','RE134']
BASKETS = [(x,) for x in NAMES] + list(combinations(NAMES,2))
PHASES = ['oben+','oben-','unten+','unten-']
YEARS = (2024,2025,2026)


def read(path=ROOT/'panel.csv'):
    if hashlib.sha256(path.read_bytes()).hexdigest() != DIGEST:
        raise ValueError('panel checksum')
    with path.open() as f:
        rows = list(csv.DictReader(f))
    if [date.fromisoformat(r['week']) for r in rows] != sum(map(calendar,YEARS),[]):
        raise ValueError('week index')
    for i,r in enumerate(rows):
        if i%47 >= 26 and r['phase'] not in PHASES:
            raise ValueError('phase')
        for col in NAMES + [name+'_s' for name in NAMES]:
            r[col] = float(r[col])
            if not isfinite(r[col]) or r[col] <= -1:
                raise ValueError(col)
    return rows


def allocation(history, names):
    if len(history)!=26:
        raise ValueError('history')
    series = [[r[k] for r in history] for k in names]
    vols = [stdev(s) for s in series]
    if len(names)==2 and min(vols)>0:
        inv = [1/v for v in vols]
        penalty = 1+max(0,correlation(*series))
        raw = [v/fsum(inv)/penalty for v in inv]
    else:
        raw = [1/len(names)]*len(names)
    return [w if v and mean(s)>0 else 0 for w,v,s in zip(raw,vols,series)]


def simulate(returns, weights, bp):
    fee = bp/10000
    total = peak = 1000.
    dd = 0.
    held = [0.]*len(weights[0])
    pnl = []
    for t,(r,w) in enumerate(zip(returns,weights,strict=True)):
        if len(held)!=len(w) or min(w)<0 or sum(w)>1+1e-12:
            raise ValueError('weight')
        post = total
        for _ in range(12):
            turnover = fsum(abs(a*post-b) for a,b in zip(w,held))
            post = total-fee*turnover
        held = [post*a*(1+b) for a,b in zip(w,r,strict=True)]
        end = post*(1-fsum(w)) + fsum(held)*(1-fee if t==len(weights)-1 else 1)
        if not isfinite(end) or end<=0:
            raise ValueError('wealth')
        pnl.append(end-total)
        peak = max(peak,end)
        dd = max(dd,100*(1-end/peak))
        total = end
    return pnl,dd


def adjusted(weekly):
    if len(weekly)!=21 or not all(map(isfinite,weekly)):
        raise ValueError('block test')
    sums = [fsum(weekly[i:i+3]) for i in range(0,21,3)]
    hits = sum(fsum(a*b for a,b in zip(sums,signs))>=fsum(sums)-1e-10
               for signs in product([-1,1],repeat=7))
    return min(1.,60*hits/128)


def ranking(rows):
    if not rows or len(set(map(len,rows.values())))!=1:
        raise ValueError('rank coverage')
    if any(len(s) not in (2,3) or not all(map(isfinite,s)) for s in rows.values()):
        raise ValueError('rank data')
    return sorted(rows,key=lambda j:(-sum(x>0 for x in rows[j]),-min(rows[j]),j))


def study(rows):
    me,ra,ev = [],[],[]
    for year in YEARS:
        data = [r for r in rows if r['week'].startswith(str(year))]
        for j,names in enumerate(BASKETS,1):
            num = f'{10*(year-2024)+j:02d}'
            key = dict(year=year,id=j,basket='+'.join(names))
            base = [1/len(names)]*len(names)
            dynamic = [allocation(data[t-26:t],names) for t in range(26,47)]
            risk = dict(case='RA'+num,**key,exposure=mean(map(sum,dynamic)))
            evidence = dict(case='EV'+num,**key)
            phases = dict(case='ME'+num,**key)
            for mode,w in [('fixed',[base]*21),('dynamic',dynamic)]:
                for bp,suffix in [(7,''),(21,'_s')]:
                    r = [[row[k+suffix] for k in names] for row in data[26:]]
                    pnl,dd = simulate(r,w,bp)
                    label = f'{mode}_{bp}'
                    risk[label+'_net'] = fsum(pnl)
                    risk[label+'_dd'] = dd
                    if bp==21:
                        evidence[mode+'_stress'] = fsum(pnl)
                        evidence[mode+'_ex3'] = fsum(sorted(pnl)[:-3])
                        evidence[mode+'_p60'] = adjusted(pnl)
                    if mode=='fixed':
                        for phase in PHASES:
                            subset = [v for v,row in zip(pnl,data[26:]) if row['phase']==phase]
                            phases[phase+'_n'] = len(subset)
                            phases[phase+'_'+str(bp)] = mean(subset) if subset else None
            me.append(phases)
            ev.append(evidence)
            ra.append(risk)
    return me,ra,ev


def report(me,ra,ev):
    grouped = {j:[e for e in ev if e['id']==j] for j in range(1,11)}
    stress = {j:[x['fixed_stress'] for x in group] for j,group in grouped.items()}
    old = ranking({k:v[:-1] for k,v in stress.items()})
    lines = ['# Meridian Scout · Top 10 der Forschung','',
        'Stand 02.01.2027 · [Prüfplan #3963](https://github.com/Achi1984/meridian/issues/3963). '
        'Vier Einzelstrategien und alle sechs gleichgewichteten Paare. '
        'Je 21 Wochen pro Jahr mit 1.000 USDT Neustart. Keine Handelsfreigabe.','',
        'Stressnetto in USDT bei erhöhten Kosten. Δ ist der Ranggewinn gegenüber 2024–25. '
        'DD ist der größte jährliche Rückgang auf Wochenbasis im Stress. '
        'Ohne Top 3 zeigt das schwächste Stressjahr nach Abzug der drei besten Wochen je Jahr.','',
        '| Rang | Korb | Δ | 2024 | 2025 | 2026 | DD % | Ohne Top 3 | Ausschlussgrund |',
        '|---:|---|---:|---:|---:|---:|---:|---:|---|']
    order = ranking(stress)
    for pos,j in enumerate(order,1):
        a,b,c = stress[j]
        dd = max(r['fixed_21_dd'] for r in ra if r['id']==j)
        ex = min(e['fixed_ex3'] for e in grouped[j])
        reason = ', '.join(str(y) for y,v in zip(YEARS,stress[j]) if v<=0)
        why = 'Stress ≤ 0 in '+reason if reason else 'Nur Entwicklungsdaten'
        lines.append(f"| {pos} | {grouped[j][0]['basket']} | {old.index(j)+1-pos:+d} | "
                     f"{a:+.2f} | {b:+.2f} | {c:+.2f} | {dd:.2f} | {ex:+.2f} | {why} |".replace(".",","))
    lines += ['', 'ALGO bezeichnet ALGO 120. Δ ist ein historischer Vergleich, keine Änderung seit dem letzten Bericht. '
              'Die Rangfolge berücksichtigt zuerst die Anzahl positiver Stressjahre, dann das schlechteste Stressjahr und zuletzt die Korb-ID.',
              '', '## Dynamische Gewichtung gegenüber Gleichgewichtung','']
    for bp,label in [(7,'Basis'),(21,'Stress')]:
        lower = [r for r in ra if r[f'dynamic_{bp}_dd'] < r[f'fixed_{bp}_dd']]
        both = sum(r[f'dynamic_{bp}_net'] > r[f'fixed_{bp}_net'] for r in lower)
        lines.append(f'- {label} · {len(lower)}/30 mit kleinerem Drawdown, davon {both} auch mit höherem Netto.')
    exposure = mean(r['exposure'] for r in ra)
    lines += ['',f'Dynamisch im Mittel {100*exposure:.1f}'.replace('.',',') + ' % investiert gegenüber 100 % fest. '
              'Das geringere Risiko kann durch die höhere Cashquote entstehen.',
              '', '## Marktphasen vor Wochenbeginn','',
              'Mittlerer wöchentlicher Stressbeitrag in USDT. BTC relativ zum 200-Tage-Schnitt, '
              'Plus bei steigendem Schnitt über 28 Tage, sonst Minus. Leere Gruppen bleiben unbewertet.','']
    counts = [sum(m[p+'_n'] for m in me if m['id']==1) for p in PHASES]
    lines += ['| Korb | '+' | '.join(f'{p} ({n})' for p,n in zip(PHASES,counts))+' |',
              '|---|---:|---:|---:|---:|']
    for j in order:
        vals = []
        for p,n in zip(PHASES,counts):
            value = fsum(m[p+'_n']*(m[p+'_21'] or 0) for m in me if m['id']==j)
            vals.append(f'{value/n:+.2f}'.replace('.',',') if n else '–')
        lines.append('| '+grouped[j][0]['basket']+' | '+' | '.join(vals)+' |')
    smallest = min(e[mode+'_p60'] for e in ev for mode in ('fixed','dynamic'))
    p_text = f'{smallest:.4f}'.replace('.',',')
    carried = sum(bool(r['open']) for i,r in enumerate(read()) if i%47>=26)
    lines += ['','## Grenzen','',
              f'63 gemeinsame Wochen. Die Körbe überschneiden sich. {carried} Wochenstarts mit Altbestand im Ausgangspanel. '
              'Die Simulation lässt Umbuchungen zu, deren Ausführbarkeit offen ist. '
              f'Kein unabhängiger Nachweis. Der kleinste beobachtete korrigierte p-Wert beträgt {p_text}. '
              'Selbst im besten Fall wären mit sieben Blöcken nur 60/128 ≈ 0,469 erreichbar.',
              '', 'Außerhalb der Rangliste bleiben PF173 (anderer Zeitraum und Kapitaleinsatz), '
              'QT/BTC (abweichende Ereignisstichprobe), WT (überlappende Fenster und Datenlücken), '
              'QF (keine vollständige Vorwärtswoche zum Stichtag) und NS01 (gesperrte Gesamtwertung).',
              '', '[Methodik und Datenquellen](README.md) · [ME](ME.csv) · [RA](RA.csv) · [EV](EV.csv)']
    return '\n'.join(lines)+'\n'


if __name__ == '__main__':
    tables = study(read())
    for name,table in zip(['ME','RA','EV'],tables):
        with (ROOT/(name+'.csv')).open('w',newline='') as f:
            writer = csv.DictWriter(f,fieldnames=table[0],lineterminator='\n')
            writer.writeheader()
            writer.writerows(table)
    (ROOT/'Top10.md').write_text(report(*tables))
