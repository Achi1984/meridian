"""Read-only inventory of segregated snapshots. Run in directory containing tmp/ inputs."""
import csv, json, re, datetime as dt, pathlib
from zoneinfo import ZoneInfo
from quality import incomplete, listing_status
root=pathlib.Path('tmp')
def read(p):
    return json.loads((root/(p+'.json')).read_text(encoding='utf-8'))
def iso(n):
    if n==None:return ''
    if isinstance(n,str):return n.replace('+00:00','Z')
    return dt.datetime.fromtimestamp(n/(1000 if n>1e11 else 1),tz=dt.timezone.utc).isoformat(timespec='seconds').replace('+00:00','Z')
def dd(x):return None if x is None else 100*x
w=read('w')
rows=[]
def add(group,name,src,t=None,start=None,capital=None,eq=None,net=None,ret=None,draw=None,closed=None,opened=None,fees=None,funding=None,stress=None,note='',sha='',state='',extra='',currency='USDT'):
    if capital and eq is not None and net is None:net=eq-capital
    if capital and net is not None and ret is None:ret=100*net/capital
    if capital and eq is None and net is not None:eq=capital+net
    hours=None
    if isinstance(t,(int,float)) and isinstance(start,(int,float)) and t>start and start>1e11:hours=(t-start)/3600000
    freq=closed*168/hours if hours and hours>=24 and closed is not None else None
    if 'http' not in src:src='https://github.com/Achi1984/meridian/blob/paper-dashboard-data/'+src+'.json'
    if draw is None:note+=' · DD fehlt'
    if fees is None:note+=' · Kosten nicht separat'
    if funding is None:note+=' · Funding nicht separat'
    rows.append([group,name,iso(t),state,currency,capital,eq,net,ret,draw,opened,closed,hours,freq,fees,funding,stress,note.strip(' ·'),src,sha,extra])
ddmap={}
for line in read('v12-reversal-board').splitlines():
    p=[v.strip() for v in line.strip('|').split('|')]
    if len(p)==10 and p[0].startswith('[') and 'state.json' in p[0]:
        ddmap[p[0].split('/state.json')[0].split('/')[-1]]=(float(p[3]),float(p[8].split()[0]),p[2])
act={r['branch']:r for r in w['activity']['rows']}
for r in w['accounts']+w['legacy']:
    if incomplete(r):
        add('00 Unvollständig',r['branch'],'https://github.com/Achi1984/meridian/blob/v12-winners140/report.json',capital=r.get('initial_usdt'),note='Keine auswertbaren Kontodaten',state=r.get('health') or 'unvollständig')
        continue
    b=r['branch']; a=act.get(b,{})
    note=a.get('detail','')
    if r.get('missed') is not None:note+=f" · verpasst {r['missed']}"
    if r.get('blocked') is not None:note+=f" · blockiert {r['blocked']}"
    if r['role']=='legacy':
        src=r['path'][:-5]
        note+=f" · belegt {r['covered_closed']}/{r['closed']}"
        if r.get('covered_realized_usdt') is not None:note+=f" · realisiert, belegter Teil {r['covered_realized_usdt']:.2f}"
    else:
        src='https://github.com/Achi1984/meridian/blob/'+b+'/state.json'
    if 'funding_gaps' in r['warnings']:note+=' · Fundinglücke, Gesamtwert offen'
    if r.get('family')=='mr':note+=' · Funding mit Vorzeichen, Vollständigkeit unbestätigt'
    if r.get('coverage'):note+=' · Märkte '+str(r['coverage'])
    draw=r.get('max_drawdown_pct')
    ex='https://github.com/Achi1984/meridian/blob/v12-winners140/report.json'
    if b in ddmap:
        q,ddv,ts=ddmap[b]
        if r.get('equity_usdt') is not None and abs(q-r['equity_usdt'])<.006 and r.get('observed_ms') and dt.datetime.fromtimestamp(r['observed_ms']/1000,tz=dt.timezone.utc).astimezone(ZoneInfo('Europe/Vienna')).strftime('%d.%m. %H:%M %Z')==ts:
            draw=ddv;note+=' · DD Stichproben bis '+ts
            ex='https://github.com/Achi1984/meridian/blob/v12-reversal-board/Dashboard.md'
    add({'paper':'01 Paper','forward':'02 Vorwärtstest','legacy':'03 Altvergleich'}[r['role']],r.get('name',b),src,r['observed_ms'],r['start_ms'],r['initial_usdt'],r.get('equity_usdt'),r.get('total_net_usdt'),r.get('return_pct'),draw,r.get('closed'),r.get('open'),r.get('reported_cost_usdt'),r.get('reported_funding_usdt'),r.get('stress_total_usdt'),note,r['source_blob_sha'],r['health'],ex)
p=w['portfolio']
add('04 Virtuelles Portfolio',p['version'],'https://github.com/Achi1984/meridian/blob/v12-winners140/report.json',p['last'],p['start'],1000,p['equity'],p['net'],draw=p['max_dd']*100,opened=sum(bool(s['holding']) for s in p['slots']),stress=p['stress_net'],note='Eigene Auswahl, nicht mit Unterkonten addieren')
v=read('v12-volume176')
start,t=re.findall(r'20\d\d-\d\d-\d\d \d\d:\d\d:\d\d UTC',v)[:2]
tm=lambda s:dt.datetime.strptime(s,'%Y-%m-%d %H:%M:%S UTC').replace(tzinfo=dt.timezone.utc).timestamp()*1000
for l in v.splitlines():
    if l.startswith('| V12.'):
        n,*values=[z.strip() for z in l.strip('|').split('|')]
        cap,eq,net,real,stress,cost,fund,op,cl=map(float,values)
        add('05 Volumen '+('Schatten' if 'Schatten' in n else 'Paper'),n,'https://github.com/Achi1984/meridian/blob/v12-volume176/Dashboard.md',tm(t),tm(start),cap,eq,net,closed=int(cl),opened=int(op),fees=cost,funding=fund,stress=stress,note='Offene Bewertung inkl. Ausstiegsreserve')
for p in ('btc-entry-quartile-forward','btc-direction-forward'):
    x=read(p)
    for n,r in (x.get('accounts') or x['matchedAccounts']).items():
        if p=='btc-direction-forward' and n!='directional':continue
        add('06 BTC Einstieg',p+' '+n,p,x['through'],x.get('start') or x['terms']['start'],1000,r['equityUSDT'],draw=dd(r['maxDrawdown']),closed=r['closed'],opened=int(bool(r['openSide'])),fees=r['closedAndMarkedFeesUSDT'],funding=r['modeledFundingUSDT'],note='Fundingmodell · bestätigt '+str(r['fundingVerified']),state=x['phase'])
p='btc-funding-carry';x=read(p)
for n,r in x['accounts'].items():
    add('07 BTC Carry',n,p,x['asOf'],x['start'],r['cashBenchmark'],r['equity'],r['pnl'],draw=dd(r['drawdown']),closed=r['exits'],opened=int(bool(r['quantity'])),fees=r['costs'],funding=r['funding'],note='Basis und Ausstiegsreserve separat in der Quelle',state=x['phase'])
p='whale-copy-forward';x=read(p)
for n,r in x['summary'].items():
    if 'equity' not in r:continue
    add('08 Whale Copy',n,p,x['checkedAt'],x['startedAt'],x['books']['initialCash'],r['equity'],closed=r['closed'],opened=r['open'],fees=r['fees'],funding=r['funding'],note='Max. DD in USDT '+str(round(r['maxDrawdownUSDT'],4))+' · Funding bestätigt '+str(r['fundingVerified']))
p='wld-breakout-forward';x=read(p)
for n,r in x['accounts'].items():
    add('09 WLD Vorwärtstest',n,p,x['observed_ms'],x['start_ms'],x['rules']['initial_usdt'],r['equity'],r['total_net'],draw=r['drawdown_pct'],closed=r['trades'],opened=int(bool(r['position'])),fees=r['round_trip_fees_including_open_mark']+r['round_trip_slippage_including_open_mark'],funding=r['total_funding_paid'],note='Kerzenmodell, inkl. Slippage · Cubrik-Export separat prüfen')
p='meridian-forward-mt';x=read(p);peak=1;drop=0
for _,eq in x['curve']:
    peak=max(eq,peak);drop=max(drop,1-eq/peak)
add('10 MT Vorwärtstest',x['id'],p,x['asOf'],x['firstAllocation'],ret=x['returnPct'],draw=dd(drop),note='Tageskurve, Kosten in % '+str(x['costsPct']),currency='%')
p='meridian-forward';x=read(p)
for n,r in x['variants'].items():
    add('11 Trend-Beobachtung',n,p,x['asOf'],x['forwardStart'],note='Veraltete Kerzen '+str(sum(c['barStatus']=='stale' for c in r['coins'].values()))+'/'+str(len(r['coins']))+' · kein Portfolioergebnis',currency='%')
p='meridian-forward-listing';x=read(p);r=x['summary']
status,details=listing_status(r)
add('12 Listing Vorwärtstest',x['id'],p,x['asOf'],x['start'],ret=r['realizedPctAccount']+r['openPctAccount'],closed=r['closed'],opened=r['open'],note=details,state=status,currency='%')
p='okx-demo-d2';x=read(p);add('13 Demo OKX',x['id'],p,x['asOf'],eq=float(x['equityUsd']),opened=len(x['positions']),currency='USD',note='Kontowert, kein Agentenergebnis')
p='btc-regime-hybrid';x=read(p)
for n,r in x['forward']['accounts'].items():
    assert abs(r['balance']-r['realizedNetBeforeFunding']-r['modeledSettledFunding']-1000)<.00001
    add('14 BTC Regime',n,p,x['forward']['through'],x['forward']['start'],1000,r['equity'],draw=dd(r['maxDrawdown']),closed=r['closed'],opened=int(bool(r['openSide'])),fees=r['closedFees'],funding=r['modeledSettledFunding']+r['modeledOpenFunding'],note='Gebühren abgeschlossener Trades · Funding modelliert per Stunden-Open',state=x['phase'])
p='btc-hybrid-short-exception';x=read(p)
for n,r in x['results'].items():
    assert abs(x['books'][n]['compound']['equity']-r['totalNet']-1000)<.00001
    add('15 BTC Ausnahme',n,p,x['through'],x['start'],1000,net=r['totalNet'],draw=dd(r['maxDrawdown']),closed=r['closed'],opened=int(bool(r['openSide'])),note='Modellierte Ausführungen · '+('Fundinglücke, Ergebnis vorläufig' if not r['fundingVerified'] else 'Funding belegt'),state=x['phase'])
p='wallet-paper';x=read(p)
for n in ['copy','confirmation']:
    r=x[n]
    add('16 Wallet',n,p,x['asOf'],x['start'],eq=r.get('valuation',{}).get('equityBeforeExitFees'),closed=r['closed'],opened=len(r['positions']) if 'positions' in r else None,note='Vor Ausstiegsgebühren · Startwert nicht belegt',state=x['phase'])
p='btc-fear-forward';x=read(p)
add('17 BTC Fear','BTC Fear',p,x['generatedUTC'],note='Beobachtung · Episoden '+str(len(x['episodes'])),currency='–')
p='btc-grid-paper';x=read(p)
for n,r in x['accounts'].items():
    add('18 Älterer Grid-Stand',n,p,x['asOf'],eq=r['equity'],draw=dd(r['drawdownFraction']),fees=r['fees'],note='Separater Stand, kein Betriebsnachweis · Zyklen '+str(r['cycles']),state=x['phase'])
for p in ['btc-macd-ema200-forward','xrp-confirmation-forward']:
    x=read(p)
    for n,r in x['accounts'].items():
        add('19 Älterer Teststand',p+' '+n,p,x.get('observed_ms',x['next_ms']),x['start_ms'],eq=r['equity'],draw=r['drawdown_pct'],fees=r['fees']+r['slippage'],funding=r['funding'],closed=r['trades'],opened=int(bool(r['position'])),note='Separater Stand, kein Betriebsnachweis · Gebühren plus Slippage'+(' · Zeit des nächsten Bars' if 'observed_ms' not in x else ''))
headers='Gruppe|Konto|Datenstand UTC|Quellstatus|Einheit|Startkapital|Wert|Netto|Netto %|Max. DD %|Offen|Abschlüsse|Laufzeit h|Abschlüsse je 7 Tage hochgerechnet|Kosten laut Quelle|Funding laut Quelle|Stress netto|Hinweise|Quelle|Quell-Blob|Zusatzquelle'.split('|')
rows.sort(key=lambda r:(r[0],r[8] is None,-(r[8] or 0),r[9] if r[9] is not None else 1e5))
with open('inventory.csv','w',encoding='utf-8-sig',newline='') as f:
    wri=csv.writer(f,delimiter=';');wri.writerow(headers)
    for row in rows:
        wri.writerow([str(round(x,5)).replace('.',',') if type(x)==float else (chr(39)+x if isinstance(x,str) and x.lstrip().startswith(('=', '+', '-', '@')) else x) for x in row])

print(len(rows), 'rows written')
