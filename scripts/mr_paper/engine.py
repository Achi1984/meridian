"""Forward-only simulated accounts. Time is UTC epoch seconds throughout."""
from copy import deepcopy
from math import isclose, isfinite
from study import DAY, GROUPS, MARKETS, midnight

SIZE = 100
COST = .0008
BOTS = {'MR07':'Short vor Freigabe', 'MR08':'Short nach Freigabe',
        'MR09':'Short nach Freigabe im Bärenmarkt', 'MR10':'Sektor-Long mit Social-Signal'}
LONG = {s for members in GROUPS.values() for s in members}
ALLOWED = LONG | set(MARKETS.values())


def signals(s, data, now):
    if not data:
        return [], 'Quelle fehlt'
    bot = s['bot']
    sector = data['sector']
    if bot == 'MR10':
        if not DAY <= now-sector['asof'] < 3*DAY or not sector['groups']:
            return [], 'Sektordaten fehlen oder sind veraltet'
        group = max(sector['groups'], key=lambda x:x['vs_btc_7d'])
        if min(group['vs_btc_7d'],group['median_7d']) <= 0:
            return [], 'Kein positiver Sektor stärker als BTC'
        items = []
        for symbol in group['members']:
            a = data['attention'].get(symbol)
            if (symbol not in LONG or not a or a['spike'] is not True or a['censored']
                    or not 0 <= now-a['time'] <= 5400 or a['reference_windows']<6):
                continue
            items.append((a['authors'],symbol,a['time']))
        if not items:
            return [], group['name']+' · kein bestätigtes Autorensignal'
        _,symbol,stamp = max(items)
        return [(symbol,'social:'+symbol+':'+str(stamp),None)],group['name']

    cal = data['calendar']
    observed = cal['observed']
    if not 0 <= now-observed <= 7200:
        return [], 'Kalender veraltet'
    # Observe before D. Only replace future dates from a fresh, complete snapshot.
    if 'calendar' in data['errors'] or 'llama' in data['errors']:
        return [], 'Kalender unvollständig'
    if observed >= s.get('seen',0):
        s['seen'] = observed
        frozen = {k:v for k,v in s['calendar'].items() if v['day']<=observed}
        for e in cal['events']:
            symbol = MARKETS.get(e['token'])
            day = midnight(e['day'])
            if not symbol or not observed<day<=observed+15*DAY:
                continue
            key = e['token']+':'+e['day']
            previous = s['calendar'].get(key,{})
            frozen[key] = dict(day=day,symbol=symbol,seen=observed,
                               first=previous.get('first',observed))
        s['calendar'] = frozen
    else:
        return [], 'Älterer Forschungsstand'
    if bot=='MR09':
        context = sector.get('context') or {}
        if context.get('phase')!='bear' or not 0<=now-context.get('fetched',0)/1000<=30*3600:
            return [], 'Keine aktuelle Bärenphase'
    candidates = []
    for key,v in sorted(s['calendar'].items()):
        day = v['day']
        target = day-7*DAY if bot=='MR07' else day+DAY
        if not 0<=now-target<6*3600:
            continue
        if bot=='MR07' and (v['first']>=target or v['seen']<target-7200):
            # Need a pre-window observation, never backfill a late announcement.
            continue
        if bot!='MR07' and not 0 < day-v['seen'] <= 12*3600:
            continue
        candidates.append((v['symbol'],key,target+7*DAY))
    return candidates,'Freigabefenster' if candidates else 'Kein passender Termin'


def mark(p, price):
    p['mark'] = price
    p['gross'] = p['side']*p['qty']*(price-p['entry'])
    p['cost'] = COST*p['qty']*(price+p['entry'])
    p['net'] = p['gross'] + p['funding'] - p['cost']


def totals(s):
    rows = s['closed']+list(s['positions'].values())
    return 1000+sum(p['net'] for p in rows)


def validate(s, bot):
    if (bot not in BOTS or s['bot']!=bot or s['initial']!=1000 or s['paper'] is not True
            or len(s['positions'])>3 or not isclose(s['equity'],totals(s),abs_tol=1e-8)):
        raise ValueError('account mismatch')
    for p in s['closed']+list(s['positions'].values()):
        if (p['symbol'] not in ALLOWED or p['side']!=(1 if bot=='MR10' else -1)
                or not isclose(p['qty']*p['entry'],SIZE) or not isfinite(p['net'])
                or p['key'] not in s['used'] or p['due']<=p['at']):
            raise ValueError('invalid position')
        expected = deepcopy(p)
        mark(expected,p['mark'])
        if not isclose(expected['net'],p['net'],abs_tol=1e-8):
            raise ValueError('incorrect net')


def advance(state, bot, data, now, market):
    validate(state,bot)
    s = deepcopy(state)
    if now<=s['last']:
        raise ValueError('stale run')
    s['start'] = s['start'] or now
    s['last'] = now
    s['source'] = data.get('source','unavailable')
    held = s['positions']
    # Price and settle existing positions even when the signal source fails.
    for sym,p in list(held.items()):
        q = market(sym,p)
        p['funding'] -= p['side']*SIZE*q['rates']
        p['next'] = q['next']
        p['cadence'] = q['cadence']
        p['updated'] = q['time']
        mark(p,q['bid'] if p['side']==1 else q['ask'])
        if q['time']>=p['due']:
            p['exit'] = q['time']
            s['closed'].append(held.pop(sym))
    s['equity'] = totals(s)
    s['peak'] = max(s['peak'],s['equity'])
    s['max_dd'] = max(s['max_dd'],1-s['equity']/s['peak'])
    s['halt'] = s['halt'] or s['max_dd']>=.15
    candidates,reason = signals(s,data,now)
    notes = []
    for sym,key,due in candidates:
        if s['halt'] or len(held)>=3 or (len(held)+1)*SIZE>s['equity']:
            notes.append('Risikolimit')
            break
        if key in s['used'] or sym in held:
            continue
        try:
            q = market(sym,None)
        except (ValueError,OSError,KeyError,IndexError) as exc:
            notes.append(sym+' · '+type(exc).__name__)
            continue
        if q['ask']/q['bid']-1>.002 or q['volume']<1_000_000:
            notes.append(sym+' · Liquidität')
            continue
        side = 1 if bot=='MR10' else -1
        entry = q['ask'] if side==1 else q['bid']
        p = dict(symbol=sym,side=side,key=key,at=q['time'],entry=entry,
                 qty=SIZE/entry,due=due or q['time']+7*DAY,source=s['source'],
                 next=q['next'],cadence=q['cadence'],funding=0.,updated=q['time'])
        mark(p,q['bid'] if side==1 else q['ask'])
        held[sym] = p
        s['used'].append(key)
        notes.append(sym+' eröffnet')
    s['status'] = 'Einstiegssperre' if s['halt'] else ' · '.join([reason]+notes)
    s['equity'] = totals(s)
    s['max_dd'] = max(s['max_dd'],1-s['equity']/s['peak'])
    s['halt'] = s['halt'] or s['max_dd']>=.15
    validate(s,bot)
    return s
