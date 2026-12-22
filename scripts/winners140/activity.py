"""V12.142 · Diagnose only the evidence in each V12.137 account snapshot."""
import datetime as dt
import re

from accounts import audit, signal_gap


def stamp(ms):
    return dt.datetime.fromtimestamp(ms / 1000, dt.timezone.utc).strftime('%d.%m.%Y %H:%M UTC')


def mr_detail(row, state, now):
    # These messages describe the latest observation only, never the whole history.
    status = row['source_status']
    if signal_gap(row):
        return 'signal_gap', 'Signalquelle oder Marktphase nicht aktuell'
    if 'Liquidität' in status:
        return 'liquidity', 'Liquiditätsprüfung nicht bestanden'
    if 'Risikolimit' in status:
        return 'risk', 'Risikolimit erreicht'
    if 'kein bestätigtes Autorensignal' in status:
        sector = status.split(' · ')[0]
        prefix = sector+' · ' if re.fullmatch(r'[A-Za-z0-9 -]{1,32}', sector) else ''
        return 'authors', prefix+'Autorensignal fehlt'
    if status == 'Kein positiver Sektor stärker als BTC':
        return 'sector', status
    if row['version'] in ('MR07','MR08','MR09') and status == 'Kein passender Termin':
        calendar = state.get('calendar')
        targets = []
        if isinstance(calendar, dict):
            for event in calendar.values():
                if not isinstance(event,dict):
                    continue
                day = event.get('day')
                if not audit.integer(day,1) or day % 86400:
                    continue
                target = day * 1000 + (-7 if row['version']=='MR07' else 1) * audit.DAY
                if now < target <= now + 16 * audit.DAY:
                    targets.append(target)
        hint = ' · nächster möglicher Beginn '+stamp(min(targets)) if targets else ''
        return 'calendar', 'Kein passender Termin'+hint
    return 'unknown', 'Kein eindeutiger Grund dokumentiert'


def diagnosis(row, state, now):
    if row['risk_status']:
        return 'risk', 'Einstiegssperre oder Tagespause'
    if row['pending']:
        return 'pending', f"{row['pending']} Order(n) warten auf Ausführung"
    if row['open'] or row['closed']:
        return 'traded', f"{row['open']} offen, {row['closed']} abgeschlossen"
    if row['family']=='mr':
        return mr_detail(row, state, now)
    if row['family'] in ('maker','young'):
        expired = state.get('expired')
        if audit.integer(expired,1):
            return 'expired', f'{expired} Order(n) ohne Ausführung verfallen'
    if row['blocked']:
        return 'blocked', 'Einstiege abgelehnt'
    if row['family']=='young':
        c = row['coverage']
        markets = state.get('eligible',[])
        symbol = markets[0] if len(markets)==1 else ''
        note = ' · '+symbol if re.fullmatch('[A-Z0-9]{1,24}',symbol) else ''
        return 'universe', f"{c['eligible']}/{c['universe']} handelbar{note} · kein Einstieg belegt"
    if row['missed']:
        return 'gap', 'Zeitfenster verpasst · Signal unbekannt'
    return 'unknown', 'Kein eindeutiger Grund dokumentiert'


def analyze(bundle, accounts, now_ms):
    rows = []
    for a in accounts:
        branch, health = a['branch'], a['health']
        row = dict(branch=branch, health=health, age_ms=None, span_ms=None, entries=None,
                   entries_per_day=None, blocked=None, missed=None, reason=health,
                   detail='Kontostand fehlt oder ist ungültig')
        rows.append(row)
        if health not in ('fresh','warmup','stale'):
            continue
        receipt = bundle.get(branch)
        raw = receipt.get('raw') if isinstance(receipt,dict) else None
        if (not isinstance(raw,str) or receipt.get('blob_sha') != a.get('source_blob_sha')
                or audit.blob_sha(raw) != a['source_blob_sha']):
            row.update(health='invalid', reason='invalid', detail='Quelle stimmt nicht überein')
            continue
        observed, start = a['observed_ms'], a['start_ms']
        if observed:
            row['age_ms'] = now_ms - observed
        if health=='stale':
            row.update(detail='Stand veraltet')
            continue
        if health=='warmup' or not observed:
            row.update(health='warmup',reason='warmup',detail='Startphase')
            if now_ms < start < now_ms + 366 * audit.DAY:
                row['detail'] += ' · Start '+stamp(start)
            continue
        entries = a['open'] + a['closed']
        span = observed - start
        rate = entries * audit.DAY / span if span >= audit.DAY else None
        reason, detail = diagnosis(a, audit.decode(raw), now_ms)
        row.update(entries=entries, entries_per_day=rate, span_ms=span, blocked=a['blocked'],
                   missed=a['missed'], reason=reason, detail=detail)
    fresh = [r for r in rows if r['health']=='fresh']
    return dict(as_of_ms=now_ms, fresh=len(fresh), rows=rows,
                zero_entries=sum(r['entries']==0 for r in fresh),
                under_one_day=sum(r['span_ms']<audit.DAY for r in fresh),
                unknown_cause=sum(r['reason'] in ('unknown','universe','gap') for r in fresh),
                blocked_accounts=sum(bool(r['blocked']) for r in fresh),
                missed_accounts=sum(bool(r['missed']) for r in fresh))


def value(x):
    return '–' if x is None else str(x)


def hours(ms):
    return '–' if ms is None else f'{ms/audit.HOUR:.1f}'.replace('.',',')


def render(result):
    lines = ['## Handelsfrequenz und verpasste Zeitfenster', '',
             f"Aktuelle Konten · {result['fresh']}", '',
             f"Davon ohne Einstieg · {result['zero_entries']}", '',
             f"Davon mit weniger als 24 Stunden Laufzeit · {result['under_one_day']}", '',
             f"Konten mit Ablehnungen · {result['blocked_accounts']}", '',
             f"Konten mit dokumentierten Zeitlücken · {result['missed_accounts']}", '',
             f"Ohne dokumentierten Auslöser für die Inaktivität · {result['unknown_cause']}", '',
             f"Mit Kerzendaten nachgerechnet · {result.get('reconstructed',0)} Konten. "
             "Je Marktfenster zählt die erste verfehlte Bedingung, höchstens über die letzten 24 Stunden. "
             "Abgleich der letzten 97 Kerzen mit dem Kontostand. Die Nachrechnung ist kein Originalprotokoll.", '',
             '<details>', '<summary>Aktivität je Konto</summary>', '',
             '| Konto | Laufzeit h | Alter h | Einstiege | Pro Tag | Abgelehnt | Verpasst | Befund |',
             '|---|---:|---:|---:|---:|---:|---:|---|']
    for r in result['rows']:
        label = r['branch'].removeprefix('v12-').removeprefix('mr-paper-').upper()
        rate = r['entries_per_day']
        daily = '–' if rate is None else f'{rate:.2f}'.replace('.',',')
        lines.append(f"| {label} | {hours(r['span_ms'])} | {hours(r['age_ms'])} | "
                     f"{value(r['entries'])} | {daily} | {value(r['blocked'])} | "
                     f"{value(r['missed'])} | {r['detail']} |")
    lines += ['', 'Laufzeit vom Start bis zur letzten Beobachtung einschließlich möglicher Lücken. '
              'Alter seit dieser Beobachtung. Einstiege sind offene plus abgeschlossene Trades. '
              'Tagesraten erst ab 24 Stunden. Ein Strich bedeutet fehlende oder nicht anwendbare Daten.', '',
              'Verpasste Zeitfenster belegen keinen entgangenen Gewinn. MR-Befunde betreffen den '
              'letzten Lauf. Kalendervorschauen setzen weitere Bestätigungen voraus.', '', '</details>', '']
    return '\n'.join(lines)
