"""V12.145. Forward-only virtual index of flat, eligible paper strategies."""
from collections import Counter
import math
from copy import deepcopy

DAY = 86400000
START = 1000.
SLOTS = 3
VERSION = 'V12.145'


def number(x):
    return type(x) in (float, int) and math.isfinite(x)


def usable(row, now):
    if not row or row.get('health') != 'fresh':
        return False
    if not all(number(row.get(k)) for k in ('initial_usdt','total_net_usdt','stress_total_usdt',
                                             'observed_ms','start_ms','closed','open')):
        return False
    return (0 < row['start_ms'] <= row['observed_ms'] <= now
            and row['initial_usdt'] > 0 and row['stress_total_usdt'] <= row['total_net_usdt']+1e-8
            and row.get('source_blob_sha') and row.get('version'))


def gate(row, selected, now):
    if row.get('role') == 'forward':
        return 'Vorwärtstest'
    if row.get('health') != 'fresh':
        return 'Kein aktueller Stand'
    if row.get('risk_status') or 'missing_signal_source' in row.get('warnings', []):
        return 'Sperre oder Signallücke'
    if not number(row.get('closed')) or row['closed'] < 30:
        return 'Weniger als 30 Abschlüsse'
    if row['role'] != 'paper' or not usable(row,now):
        return 'Unvollständige Kostendaten oder abweichendes Kontomodell'
    if not number(row.get('realized_net_usdt')) or min(
            row['realized_net_usdt'],row['total_net_usdt'],row['stress_total_usdt']) <= 0:
        return 'Kein Gewinn nach Kosten und Stress'
    if not number(row.get('max_drawdown_pct')) or not 0 <= row['max_drawdown_pct'] < 15:
        return 'Rückgang unbekannt oder zu hoch'
    if (row['family']=='phase' or row['branch']=='mr-paper-mr09') and row['branch'] not in selected:
        return 'Keine Phasenfreigabe'
    if row['open'] or row.get('pending'):
        return 'Einstieg erst bei leerem Konto'
    return None


def snapshot(row):
    return dict(branch=row['branch'], version=row['version'], start=row['start_ms'],
                initial=row['initial_usdt'], observed=row['observed_ms'], closed=row['closed'],
                sha=row['source_blob_sha'], equity=row['initial_usdt']+row['total_net_usdt'],
                stress=row['stress_total_usdt'])


def advance(prior, accounts, selected, now):
    rows = {r['branch']:r for r in accounts}
    if len(rows) != len(accounts):
        raise ValueError('duplicate account')
    state = deepcopy(prior) if prior is not None else dict(
        version=VERSION, start=now, last=0, day=-1, peak=START, max_dd=0., paused=False,
        slots=[dict(value=START/SLOTS, stress=START/SLOTS, holding=None) for _ in range(SLOTS)])
    slots = state['slots']
    if (state['version']!=VERSION or len(slots)!=SLOTS or state['last']>now
            or not all(number(s[k]) for s in slots for k in ('value','stress'))):
        raise ValueError('invalid portfolio checkpoint')
    if now==state['last']:
        return state
    excluded = {b:gate(r,selected,now) for b,r in rows.items()}
    ranked = sorted((b for b in rows if excluded[b] is None),
                    key=lambda b:(-rows[b]['stress_total_usdt']/rows[b]['initial_usdt'],b))
    gaps, changes = [], []
    for slot in slots:
        h = slot['holding']
        if not h:
            continue
        row = rows.get(h['branch'])
        if h.get('waiting'):
            if not usable(row,now) or excluded[h['branch']] is not None or (
                    row['start_ms']!=h['start'] or row['version']!=h['version']):
                slot['holding']=None
            elif row['observed_ms']>=h['admitted']:
                current=snapshot(row)
                slot['holding']=dict(current,units=slot['value']/current['equity'],
                                     admitted=h['admitted'],baseline=current['observed'])
                changes.append('+ '+h['branch'])
            continue
        if not usable(row,now):
            gaps.append(h['branch'])
            continue
        current = snapshot(row)
        if (any(current[k]!=h[k] for k in ('start','version','initial'))
                or current['observed'] < h['observed'] or current['closed'] < h['closed']
                or (current['observed']==h['observed'] and
                    any(current[k]!=h[k] for k in ('equity','stress','closed')))):
            gaps.append(h['branch'])
            continue
        slot['value'] += h['units']*(current['equity']-h['equity'])
        slot['stress'] += h['units']*(current['stress']-h['stress'])
        h.update(current)
    equity = math.fsum(s['value'] for s in slots)
    stressed = math.fsum(s['stress'] for s in slots)
    if not gaps:
        state['peak'] = max(state['peak'],equity)
        state['max_dd'] = max(state['max_dd'],100*(1-equity/state['peak']))
        state['paused'] |= state['max_dd']>=15 or any(s['value']<=0 for s in slots)
        # One decision each UTC day. Already open positions continue to be marked.
        if now//DAY > state['day'] or state['paused']:
            state['day'] = now//DAY
            locked = {s['holding']['branch'] for s in slots if s['holding'] and
                      (rows[s['holding']['branch']]['open'] or rows[s['holding']['branch']].get('pending'))}
            picks = [] if state['paused'] else [b for b in ranked if b not in locked][:SLOTS-len(locked)]
            for s in slots:
                h = s['holding']
                if not h or h['branch'] in locked:
                    continue
                if h['branch'] in picks:
                    picks.remove(h['branch'])
                else:
                    changes.append('− '+h['branch'])
                    s['holding']=None
            for s in slots:
                if not s['holding'] and picks:
                    b = picks.pop(0)
                    h = snapshot(rows[b])
                    if h['observed'] < now:
                        s['holding']=dict(h,waiting=True,admitted=now)
                        changes.append('Reserviert '+b)
                    else:
                        s['holding']=dict(h,units=s['value']/h['equity'],admitted=now,baseline=now)
                        changes.append('+ '+b)
    state.update(last=now, gaps=gaps, changes=changes, eligible=ranked,
                 exclusions=dict(Counter(reason for reason in excluded.values() if reason)),
                 equity=None if gaps else equity, net=None if gaps else equity-START,
                 stress_net=None if gaps else stressed-START)
    return state


def render(p):
    def money(x):
        return 'unbewertet' if x is None else f'{x:,.2f}'.replace(',',' ').replace('.',',')
    held = [s['holding']['branch'] for s in p['slots'] if s['holding'] and not s['holding'].get('waiting')]
    waiting = [s['holding']['branch'] for s in p['slots'] if s['holding'] and s['holding'].get('waiting')]
    status = ('Bewertung ausgesetzt' if p['gaps'] else 'Aufnahmestopp' if p['paused']
              else ', '.join(held) if held else 'Vollständig in Cash')
    if waiting:
        status += ' · Warte auf neuen Basisstand für '+', '.join(waiting)
    return '\n'.join(['## Virtuelles Winners-Portfolio', '',
       f"**{status}** · {len(held)}/3 Plätze · {len(p['eligible'])} aufnahmefähig",
       '', '| Start USDT | Wert | Netto | Stress netto | Max. DD % |',
       '|---:|---:|---:|---:|---:|',
       f"| 1 000 | {money(p['equity'])} | {money(p['net'])} | {money(p['stress_net'])} | {money(p['max_dd'])} |",
       '', 'Drei anfangs gleiche Anteile. Tägliche Auswahl nach Stressrendite seit jeweiligem Kontostart. '
       'Nur spätere Wertänderungen zählen. Bei Datenlücken bleibt die Bewertung offen.',
       '', 'Ausschlüsse nach erstem Grund · '+', '.join(f'{v} × {k}' for k,v in p['exclusions'].items())])
