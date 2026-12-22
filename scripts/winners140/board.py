"""V12.140. Read-only decision support. All monetary values in USDT."""
from datetime import datetime, timezone
from pathlib import Path
import json
import time
import os
from accounts import report
from phase import select
from rejected import group

LABELS = {'fresh':'aktuell','warmup':'Startphase','invalid':'ungültig',
          'missing':'fehlt','stale':'veraltet'}
PHASE = {'bull':'Bullenmarkt','bear':'Bärenmarkt','neutral':'Neutral','unknown':'Unbekannt'}


def build(inputs, observer, now):
    bundle = inputs['bundle'].copy()
    market = bundle.pop('v12-market126', None)
    data = report(bundle, now)
    data['phase'] = select(market, data['accounts'], now)
    data['barometer_blob_sha'] = market and market.get('blob_sha')
    original = group(inputs['events'], now)
    maker = next(a for a in data['accounts'] if a['branch']=='v12-maker108')
    original['reconciled'] = original['blocks']==maker.get('blocked')
    data['original'] = original
    data['shadow'] = None
    if observer:
        until = observer['observed_until']
        if observer['version']!='V12.136' or observer['source']!='independent_shadow' or not 0 < until <= now:
            raise ValueError('invalid observer version or timestamp')
        data['shadow'] = dict(group(observer['rows'],now,True,until), until=until,
                              missed=observer.get('missed'), panel_error=bool(observer.get('panel_error')), fresh=not observer.get('panel_error') and now-until<=3600000)
    return data


def stamp(ms):
    return datetime.fromtimestamp(ms/1000,timezone.utc).strftime('%d.%m.%Y %H:%M UTC') if ms else '–'


def fmt(x):
    return '–' if x is None else f'{x:.2f}'.replace('.',',')


def summary(counter):
    return ', '.join(f'{k} × {v}' for k,v in sorted(counter.items())) or 'keine'


def render(d):
    phase, original, shadow = d['phase'], d['original'], d['shadow']
    fresh = [x for x in d['accounts'] if x['health']=='fresh']
    positive = [x for x in fresh if x['closed'] and x['total_net_usdt']>0
                and (x.get('stress_total_usdt') or 0)>0]
    lines = ['# Meridian · Winners', '', f"**{stamp(d['as_of_ms'])}** · Paper & Vorwärtstests · USDT", '',
             f"**{len(fresh)} von {len(d['accounts'])} aktuell** · "
             f"{sum(x['open'] for x in fresh)} offen · {sum(x['closed'] for x in fresh)} abgeschlossen",
             '', f"**{len(positive)} Konten** mit Abschlüssen und positivem Netto auch bei verdoppelten Handelskosten.",
             '', '## Marktphase', '',
             f"**{PHASE[phase['phase']]}** · Daten bis {phase['asof'] or '–'} · Nur Beobachtung",
             '', phase['reason'], '',
             'Phasenauswahl · '+(', '.join(phase['selected']) or 'keine'), '',
             *[f"- {k} · {v}" for k,v in phase['checks'].items()], '',
             '## Ergebnis nach Kosten', '',
             'Gesamtnetto enthält offene Bewertungen. Stress verdoppelt die ausgewiesenen Handelskosten. '
             'Fehlende Kennzahlen stehen als Strich. Abweichende Startzeiten und Kapitalgrößen beachten.', '']
    for role, title in [('paper','Paperkonten'),('forward','Vorwärtstests')]:
        lines += ['### '+title, '', '| Konto | Netto | % | Stress | Max. DD % | Offen / Zu | Stand |',
                  '|---|---:|---:|---:|---:|---:|---|']
        for a in d['accounts']:
            if a['role'] != role:
                continue
            b = a['branch']
            label = b.removeprefix('v12-').removeprefix('mr-paper-').upper()
            url = 'https://github.com/Achi1984/meridian/blob/'+b+'/state.json'
            status = LABELS[a['health']]
            if a.get('risk_status'):
                status += ' · Sperre'
            if 'missing_signal_source' in a['warnings']:
                status += ' · Signal fehlt'
            if 'profit_lost_under_stress' in a['warnings']:
                status += ' · Kostenrisiko'
            lines.append(f"| [{label}]({url}) | {fmt(a.get('total_net_usdt'))} | {fmt(a.get('return_pct'))} | "
                         f"{fmt(a.get('stress_total_usdt'))} | {fmt(a.get('max_drawdown_pct'))} | "
                         f"{a.get('open','–')} / {a.get('closed','–')} | {status} |")
        lines.append('')
    lines += ['## Abgelehnte Maker-Signale', '',
              f"**Originalkonto** · {original['blocks']} Ablehnungen · {summary(original['reasons'])}",
              '', summary(original['coins']), '',
              'Archiv und Kontozähler stimmen überein.' if original['reconciled'] else '**Archivabgleich unvollständig.**',
              '', 'Die Originalereignisse belegen keine hypothetischen Ausführungen.', '']
    if d.get('capture_failed'):
        lines += ['**Datenabruf fehlgeschlagen.** Letzter verfügbarer Beobachtungsstand.', '']
    if shadow:
        if shadow['panel_error']:
            lines += ['**Marktdaten unvollständig.** Der letzte bestätigte Kerzenstand bleibt gültig.', '']
        lines += [f"**Separate Beobachtung** · {stamp(shadow['until'])} · "
                  f"{'aktuell' if shadow['fresh'] else 'veraltet'} · verpasste Zeitfenster {shadow['missed']}",
                  '', summary(shadow['reasons']), '',
                  f"Bewertete Ausführungen {shadow['valued']} · ohne Füllung {shadow['excluded'].get('no_fill',0)} · "
                  f"offen oder unbelegt {shadow['excluded'].get('unvalued_or_pending',0)} · "
                  f"ungültige Herkunft oder Zeit {shadow['excluded'].get('unverified_source_or_time',0)}", '',
                  '| Positive Alternativen | Vermiedene Verluste | Differenz | Stress |',
                  '|---:|---:|---:|---:|',
                  '| '+' | '.join(fmt(shadow[k]) for k in ('foregone_positive_usdt','avoided_loss_usdt',
                                                            'delta_usdt','stress_delta_usdt'))+' |', '',
                  'Jeweils gegen Auslassen gerechnet. Summen einzelner Simulationen sind keine Portfoliorendite. '
                  'Funding kann auf dem Minuten-Eröffnungskurs als Näherung beruhen.', '']
    else:
        lines += ['Noch keine separate Beobachtung verfügbar.', '']
    lines += ['[Einzeldaten, Quellen und Warnungen](report.json) · '
              '[Beobachtungsprotokoll](https://github.com/Achi1984/meridian/actions/workflows/winners140.yml)', '']
    return '\n'.join(lines)


if __name__ == '__main__':
    out = Path('result')
    out.mkdir(exist_ok=True)
    state = out/'maker136.json'
    data = build(json.loads(Path('inputs.json').read_bytes()),
                 json.loads(state.read_bytes()) if state.exists() else None,
                 time.time_ns()//1000000)
    data['capture_failed'] = os.getenv('CAPTURE','success') != 'success'
    (out/'report.json').write_text(json.dumps(data,ensure_ascii=False,allow_nan=False,indent=2)+'\n')
    (out/'Dashboard.md').write_text(render(data))
