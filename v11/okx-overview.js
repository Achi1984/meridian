import {okxStatus} from './paper-status.js?v=B20-M11-FIX11';

const source='https://api.github.com/repos/Achi1984/meridian/contents/';
const amount=new Intl.NumberFormat('de-AT',{maximumFractionDigits:6,signDisplay:'exceptZero'});
const localTime=new Intl.DateTimeFormat('de-AT',{day:'2-digit',month:'2-digit',hour:'2-digit',minute:'2-digit',timeZone:'Europe/Vienna'});
const viennaDay=new Intl.DateTimeFormat('de-AT',{timeZone:'Europe/Vienna',year:'numeric',month:'2-digit',day:'2-digit'});
const clock=new Intl.DateTimeFormat('de-AT',{timeZone:'Europe/Vienna',hour:'2-digit',minute:'2-digit'});
const gapAmount=new Intl.NumberFormat('de-AT',{maximumFractionDigits:1});
const phases={planned:'Geplant',running:'Läuft',final:'Beendet'};
const HOUR=3600000;

function number(value){
  if((typeof value!=='number' && typeof value!=='string') || String(value).trim()==='' || !Number.isFinite(Number(value)))throw Error('number');
  return Number(value);
}
function count(value){
  if(!Number.isSafeInteger(value)||value<0)throw Error('count');
  return value;
}
function observedTime(value){
  if(!Number.isSafeInteger(value))return null;
  try{return clock.format(value);}catch{return null;}
}
function observationGap(value){
  if(!Number.isFinite(value)||value<0)return 'nicht verfügbar';
  if(value<1000)return amountFormat.format(value/1000)+' s';
  if(value<60000)return Math.round(value/1000)+' s';
  if(value<3600000)return gapAmount.format(value/60000)+' min';
  return gapAmount.format(value/3600000)+' h';
}
function row(name,pnl,currency,detail){
  const div=document.createElement('div');
  div.className='okx-metric';
  const title=document.createElement('strong');
  title.textContent=name;
  if(name==='Long'||name==='Short')title.dataset.tradeSide=name.toLowerCase();
  const value=document.createElement('strong');
  value.textContent='PnL '+signedMoney.format(pnl)+' '+currency;
  value.title=amount.format(pnl)+' '+currency;
  value.className=pnl>0?'paper-gain':pnl<0?'paper-loss':'';
  const note=document.createElement('small');
  note.style.flexBasis='100%';
  note.textContent=detail;
  div.append(title,value,note);
  return div;
}
function reportMetric(name,value,currency,detail,prefix='PnL '){
  const div=document.createElement('div');
  div.className='okx-metric';
  const title=document.createElement('strong');
  title.textContent=name;
  const amount=document.createElement('strong');
  if(value===null || value===undefined){
    amount.textContent='nicht verfügbar';
  }else{
    const parsed=number(value);
    const formatted=name==='Beobachteter Drawdown'?money.format(parsed):signedMoney.format(parsed);
    amount.textContent=(name==='Beobachteter Drawdown'?'':prefix)+formatted+' '+currency;
    amount.title=amountFormat.format(parsed)+' '+currency;
    amount.className=parsed>0?'paper-gain':parsed<0?'paper-loss':'';
  }
  const note=document.createElement('small');
  note.textContent=detail;
  div.append(title,amount,note);
  return div;
}
function tp1Metric(comparison){
  const title='TP1-Vorwärtsvergleich';
  const empty=()=>reportMetric(title,null,'USDT','Noch keine verwertbare Vergleichsauswertung');
  if(!comparison||comparison.status==='unavailable')return empty();
  const status={
    no_journal_yet:'Noch kein Kursjournal',open_trades:'Position offen',
    no_completed_forward_trade:'Noch kein abgeschlossener Trade mit Kursjournal',
    invalid_journal:'Ungültiges Kursjournal',insufficient_forward_evidence:'Kursbelege unvollständig',
    completed_trades_and_open_trade:'Abgeschlossene und offene Positionen',completed_trades:'Abgeschlossene Positionen'
  }[comparison.status];
  const {pairsBySide:pairs,openUnresolved:pending,sampleSpan}=comparison;
  const counts=[comparison.paired,pairs?.long,pairs?.short,comparison.tp1ChangedExitPairs,
    pending?.openPositions,pending?.excludedTrades];
  if(!status||!counts.every(n=>Number.isSafeInteger(n)&&n>=0)||
    pairs.long+pairs.short!==comparison.paired||comparison.tp1ChangedExitPairs>comparison.paired)return empty();
  const details=[status,'Paare: '+pairs.long+' Long / '+pairs.short+' Short',
    'Abweichender Ausstieg bei TP1: '+comparison.tp1ChangedExitPairs];
  if(pending.openPositions)details.push('Offen: '+pending.openPositions);
  if(pending.excludedTrades){
    // Detailed exclusion codes remain available in the published comparison data.
    details.push('Ausgeschlossen: '+pending.excludedTrades);
  }
  const span=[sampleSpan?.from,sampleSpan?.to];
  if(span.every(t=>Number.isSafeInteger(t)&&Number.isFinite(new Date(t).getTime()))){
    details.push(localTime.format(span[0])+'–'+localTime.format(span[1])+' Wien');
  }
  if(comparison.paired)details.push('Vollausstieg bei TP1 minus gestaffelter Ausstieg, vor Funding');
  const raw=comparison.differenceUSDT;
  const difference=comparison.paired&&(typeof raw==='number'||typeof raw==='string'&&raw.trim())&&
    Number.isFinite(Number(raw))?Number(raw):null;
  return reportMetric(title,difference,'USDT',details.join(' · '),'Differenz ');
}
function demoRows(report){
  const sessions=Object.values(report.sessions);
  return ['LONG','SHORT'].map(side=>{
    const trades=sessions.filter(t=>t.signal===side);
    const closed=trades.filter(t=>t.state==='closed'&&t.demoFilled);
    const pendingFunding=closed.some(t=>t.demoNetUSDC==null);
    const pnl=closed.reduce((s,t)=>s+number(pendingFunding?t.demoAfterFees:t.demoNetUSDC),0);
    const open=trades.filter(t=>t.state!=='closed'&&t.demoFilled).length;
    const pending=trades.some(t=>t.state==='reserved'||t.state==='exit_due');
    const completed=trades.filter(t=>t.state==='closed');
    const modelResult=field=>amount.format(completed.reduce((sum,t)=>sum+number(t[field]),0));
    return row(side==='LONG'?'Long':'Short',pnl,'USDC',
      (pending?'Orderabgleich · ':'')+open+' offen · '+closed.length+' geschlossen'+(pendingFunding?' · vor Funding':'')+
      (completed.length?' · Paper Basis '+modelResult('modelBase')+' / Filter '+modelResult('modelFiltered')+' USDC':''));
  });
}
const money=new Intl.NumberFormat('de-AT',{minimumFractionDigits:2,maximumFractionDigits:2});
const signedMoney=new Intl.NumberFormat('de-AT',{minimumFractionDigits:2,maximumFractionDigits:2,signDisplay:'exceptZero'});
const amountFormat=new Intl.NumberFormat('de-AT',{maximumFractionDigits:6});
export function capitalReview(drawdown){
  if(!Number.isFinite(drawdown)||drawdown<0)return 'Verlustgrenze ungeprüft';
  return drawdown>=0.1-Number.EPSILON?'Kapitalfreigabe gesperrt · gemeinsame Prüfung erforderlich':'';
}
export function compoundFundingLabel(trades,closed){
  if(!Array.isArray(trades)||!Number.isSafeInteger(closed)||closed<0||trades.length!==closed||
      trades.some(trade=>!Array.isArray(trade?.unverifiedFundingHours)||
        !Number.isFinite(trade.funding?.compound)||!Number.isFinite(trade.funding?.fixed)||
        trade.unverifiedFundingHours.some(hour=>!Number.isSafeInteger(hour)||hour%HOUR!==0)))
    return 'Geschlossene Trades · Funding-Abdeckung unbekannt';
  const unresolved=new Set(trades.flatMap(trade=>trade.unverifiedFundingHours));
  const affected=trades.filter(trade=>trade.unverifiedFundingHours.length>0).length;
  const counts=affected+' '+(affected===1?'betroffener Trade':'betroffene Trades')+' · '+unresolved.size+(unresolved.size===1?' UTC-Stunde':' UTC-Stunden');
  if(!unresolved.size)return 'Geschlossene Trades · Funding-Abdeckung vollständig · '+counts;
  if(trades.some(trade=>!Number.isFinite(trade?.net?.compound)))
    return 'Geschlossene Trades · realisierter PnL unbekannt · '+counts;
  const pnl=trades.reduce((sum,trade)=>sum+trade.net.compound,0);
  if(!Number.isFinite(pnl))return 'Geschlossene Trades · realisierter PnL unbekannt · '+counts;
  return 'Geschlossene Trades · vorläufig realisierter PnL '+signedMoney.format(pnl)+' USDT · '+counts;
}
function compoundAccountPnlLabel(position){
  if(!position)return 'Konto-PnL';
  return 'Konto-PnL · offene Position: '+
    (Array.isArray(position.unverifiedFundingHours)
      ?position.unverifiedFundingHours.length?'Funding ungeklärt':'Funding-Abdeckung vollständig'
      :'Funding-Abdeckung unbekannt');
}
function reviewProgress(minutes,closed,unit){
  if(!Number.isSafeInteger(minutes)||minutes<0||!Number.isSafeInteger(closed)||closed<0)
    return 'Bewertungsfortschritt unbekannt';
  const remaining=Math.max(0,30*1440-minutes);
  const days=Math.floor(remaining/1440),hours=Math.floor(remaining%1440/60),mins=remaining%60;
  const time=[days&&days+' T',hours&&hours+' h',mins&&mins+' min'].filter(Boolean).join(' ');
  const trades=Math.max(0,30-closed);
  const countLabel=unit==='Zyklen'&&trades===1?'Zyklus':unit==='Trades'&&trades===1?'Trade':unit;
  const missing=[time,trades&&trades+' '+countLabel].filter(Boolean);
  return missing.length?'Bis zur Bewertung · noch '+missing.join(' und '):'Stichprobe für die gemeinsame Bewertung erreicht';
}
export function compoundRows(report,previous,sides=['Long','Short']){
  return sides.map(side=>{
    const bot=report.bots[side], a=bot.compound, fixed=bot.fixed;
    const details=document.createElement('details');
    details.className='compound-bot';
    details.dataset.side=side;
    details.open=Boolean(previous.querySelector('[data-side="'+side+'"][open]'));
    const summary=document.createElement('summary');
    const title=document.createElement('strong');
    title.className='compound-direction';
    title.textContent=side+'-Compounder';
    const state=document.createElement('small');
    state.textContent=bot.decision?.reason || (bot.position?'Position offen':
      Number.isFinite(report.start) && report.cursor===report.start?'Erste Auswertung nach '+localTime.format(report.start+3600000)+' Wien':'Wartet');
    const pnl=document.createElement('strong');
    const net=number(a.equity)-1000;
    pnl.textContent=compoundAccountPnlLabel(bot.position)+' '+signedMoney.format(net)+' USDT';
    pnl.className=net>0?'paper-gain':net<0?'paper-loss':'';
    const funding=document.createElement('small');
    funding.textContent=compoundFundingLabel(bot.trades,a.closed);
    const head=document.createElement('div');
    head.className='compound-head';
    head.append(title,state,pnl,funding);
    const metrics=document.createElement('div');
    metrics.className='compound-metrics';
    const balance=document.createElement('b'), risk=document.createElement('b');
    balance.textContent='Konto '+money.format(number(a.equity))+' USDT';
    risk.textContent='Risiko '+money.format(number(a.balance)*0.005)+' USDT';
    metrics.append(balance,risk);
    summary.append(head,metrics);
    const detail=document.createElement('p');
    const percent=n=>number(n*100).toLocaleString('de-AT',{maximumFractionDigits:2})+' %';
    detail.textContent='Max. Drawdown '+percent(number(a.drawdown))+' · '+count(a.closed)+' Trades geschlossen';
    const comparison=document.createElement('p');
    comparison.textContent='Vergleich mit 5 USDT Fixrisiko · PnL '+signedMoney.format(number(fixed.equity)-1000)+
      ' USDT · max. Drawdown '+percent(number(fixed.drawdown));
    details.append(summary);
    if(side==='Long' && report.longStopComparison?.arms){
      const study=report.longStopComparison;
      const line=document.createElement('p');
      line.textContent='Stop-Vergleich ab '+localTime.format(study.start)+' Wien · '+
        [['control','Bisherig'],['protected','Einstand nach 1R']].map(([key,label])=>{
          const arm=study.arms[key];
          return label+' '+signedMoney.format(number(arm.compound.equity)-1000)+' USDT ('+
            count(arm.compound.closed)+' geschlossen'+(arm.position?', offen':'')+')';
        }).join(' · ');
      details.append(line);
    }
    if(Number.isFinite(bot.decision?.closeMs)){
      const stamp=document.createElement('p');
      stamp.textContent='Ausgewerteter Kerzenschluss · '+localTime.format(bot.decision.closeMs)+' Wien';
      details.append(stamp);
    }
    const trades=bot.trades;
    const latest=bot.position||(Array.isArray(trades)?trades.at(-1):null);
    if(latest){
      const stamp=ms=>localTime.format(ms)+' Wien';
      const entry=latest.at??latest.entryBar;
      if(Number.isSafeInteger(entry)){
        const trace=document.createElement('p');
        const parts=['Modellierter Einstieg '+stamp(entry)];
        if(Number.isSafeInteger(latest.entryObservedAt))parts.push('erfasst '+stamp(latest.entryObservedAt));
        else if(Number.isSafeInteger(latest.entryKnownBy))parts.push('spätestens belegt '+stamp(latest.entryKnownBy));
        else parts.push('Erfassungszeit unbekannt');
        if(Number.isSafeInteger(latest.exitBar)){
          parts.push('Ausstieg in der Stundenkerze ab '+stamp(latest.exitBar));
          if(Number.isSafeInteger(latest.exitObservedAt))parts.push('Ausstieg erfasst '+stamp(latest.exitObservedAt));
        }
        trace.textContent=parts.join(' · ');
        details.append(trace);
      }
    }
    const difference=document.createElement('p');
    difference.textContent='Kontowert gegenüber Fixrisiko · '+signedMoney.format(number(a.equity)-number(fixed.equity))+' USDT';
    const review=document.createElement('p');
    const verified=Array.isArray(trades)&&trades.length===a.closed
      ?trades.filter(t=>Array.isArray(t?.unverifiedFundingHours)&&t.unverifiedFundingHours.length===0&&
        Number.isFinite(t.funding?.compound)&&Number.isFinite(t.funding?.fixed)).length:null;
    const minutes=Number.isSafeInteger(report.start)&&Number.isSafeInteger(report.cursor)
      ?(report.cursor-report.start)/60000:null;
    review.textContent=reviewProgress(minutes,verified,'Trades');
    for(const [label,arm] of [['Compound',a],['Fixrisiko',fixed]]){
      const message=capitalReview(arm.drawdown);
      if(message){
        const alert=document.createElement('p');
        alert.textContent=label+' · '+message;
        details.append(alert);
      }
    }
    details.append(detail,review,comparison,difference);
    if(side==='Short' && report.shortSizingComparison){
      const verified=report.shortSizingComparison.verifiedPairs;
      if(verified?.count>0 && Number.isFinite(verified.differenceUSDT)){
        const sizing=document.createElement('p');
        sizing.textContent='Gleiche Einstiege mit geklärtem Funding · '+verified.count+' von '+a.closed+
          ' Abschlüssen · Wiederanlage gegenüber Fixrisiko '+signedMoney.format(verified.differenceUSDT)+' USDT';
        details.append(sizing);
        if(Number.isFinite(verified.largestWinnerCompoundNetUSDT) &&
           Number.isFinite(verified.compoundNetWithoutLargestWinnerUSDT)){
          const concentration=document.createElement('p');
          concentration.textContent='Davon bester Compound-Trade '+signedMoney.format(verified.largestWinnerCompoundNetUSDT)+
            ' USDT · übrige zusammen '+signedMoney.format(verified.compoundNetWithoutLargestWinnerUSDT)+' USDT';
          details.append(concentration);
        }
      }
    }
    if(a.closed>0){
      const costs=document.createElement('p');
      if(Array.isArray(trades)&&trades.length===a.closed&&trades.every(t=>
        Number.isFinite(t?.fees?.compound)&&Number.isFinite(t.funding?.compound))){
        const fees=trades.reduce((sum,t)=>sum+t.fees.compound,0);
        const funding=trades.reduce((sum,t)=>sum+t.funding.compound,0);
        costs.textContent='Geschlossene Compound-Trades · Gebühren '+amount.format(fees)+' USDT · modelliertes Funding '+amount.format(funding)+' USDT';
      }else costs.textContent='Kostenaufschlüsselung für geschlossene Trades unvollständig';
      details.append(costs);
      if(!Array.isArray(trades)||trades.length!==a.closed||trades.some(t=>
        !Array.isArray(t?.unverifiedFundingHours)||t.unverifiedFundingHours.length>0)){
        const warning=document.createElement('p');
        warning.textContent='Funding ungeklärt · betroffene Trades von der Rangliste ausgenommen';
        details.append(warning);
      }
    }
    return details;
  });
}
function entryCoverage(journal, lastClose){
  const quarter=900000;
  const samples=new Map(journal.filter(row=>Number.isSafeInteger(row.close)).map(row=>[row.close,row]));
  const starts=[...samples.values()].filter(row=>row.setup===row.close);
  let complete=0, pending=0;
  for(const start of starts){
    if(start.close+4*quarter>lastClose){pending++;continue;}
    const covered=[0,1,2,3,4].every(offset=>{
      const sample=samples.get(start.close+offset*quarter);
      return sample?.btc && sample.quote && sample.breadth!=='unknown';
    });
    if(covered)complete++;
  }
  return {total:starts.length,complete,pending,incomplete:starts.length-complete-pending};
}

function radarDetails(report, rows){
  const coverage=report.quarterCoverage;
  const nodes=[];
  if(coverage && Number.isSafeInteger(coverage.observed) && Number.isSafeInteger(coverage.expected)){
    const note=document.createElement('p');
    note.textContent='15-Minuten-Fenster seit Umstellung · '+coverage.observed+' / '+coverage.expected+' erfasst';
    if(coverage.observed<coverage.expected)note.textContent+=' · Lücken: '+(coverage.expected-coverage.observed);
    nodes.push(note);
  }
  const study=report.marketTrend?.entryComparison;
  if(Array.isArray(study?.journal) && Number.isSafeInteger(study.cursor)){
    const stats=entryCoverage(study.journal,study.cursor);
    const note=document.createElement('p');
    note.textContent='BTC-Einstiegsvergleich · '+stats.complete+' / '+stats.total+
      ' Impulse im Journal mit vollständiger Folgestunde'+(stats.pending?' · '+stats.pending+' ausstehend':'');
    note.title='Impuls und vier folgende Viertelstunden mit BTC-Daten, Marktbreite und Orderbuch.';
    nodes.push(note);
    for(const [key,label] of [['breadth','Marktbreite'],['pullback','Pullback'],['slowShort','Langsamer Abwärtstrend']]){
      const arm=study[key];
      if(!arm)continue;
      const line=document.createElement('p');
      const pos=arm.position;
      line.textContent=label+' · ';
      if(!pos){
        line.append(arm.rebound?'Rücklauf erkannt · wartet auf Tiefbruch':'Keine offene Position');
        if(key==='slowShort')line.append(' · '+count(arm.closedCount)+' geschlossen · '+signedMoney.format(number(arm.realizedBeforeFundingUSDT))+' USDT');
      }else{
        const side=document.createElement('strong');
        side.dataset.tradeSide=pos.side;
        side.textContent=pos.side==='short'?'Short':pos.side==='long'?'Long':'Position';
        line.append(side);
        const pnl=pos.openPnlBeforeFundingUSDT;
        if(Number.isSafeInteger(pos.markAt) && pos.markAt>=study.cursor && Number.isFinite(pnl)){
          const value=document.createElement('span');
          value.className=pnl>0?'paper-gain':pnl<0?'paper-loss':'';
          value.textContent=signedMoney.format(pnl)+' USDT';
          line.append(' · offen vor Funding ',value);
        }else line.append(' · Bewertung ausstehend');
        const levels=document.createElement('small');
        levels.style.display='block';
        levels.textContent='Einstieg '+money.format(pos.entry)+(Number.isFinite(pos.stop)?' · Stop '+money.format(pos.stop):'')+' USDT';
        line.append(levels);
      }
      if(pos)nodes.unshift(line);else nodes.push(line);
    }
  }
  if(!report.pumpReversal)return nodes;
  const panel=document.createElement('details');
  panel.className='pump-radar';
  panel.open=Boolean(rows?.querySelector('.pump-radar')?.open);
  const heading=document.createElement('summary');
  heading.textContent='Pump-Radar · Short-Chancen';
  panel.append(heading);
  for(const venue of ['OKX','Binance']){
    const state=report.pumpReversal[venue];
    if(!state)continue;
    const title=document.createElement('strong');
    title.textContent=venue;
    const note=document.createElement('p');
    const active=(state.events??[]).filter(event=>report.asOf-event.start<=86400000 ||
      ['direct','retest','twoCloses'].some(arm=>event[arm]?.status==='open'));
    const watch=state.independentWatch;
    const secondary=Boolean(state.errors?.ranking && watch && !state.errors.independentWatch &&
      Math.abs(report.asOf-watch.observedAt)<900000);
    const monitored=secondary?watch.symbols:active.map(e=>e.symbol);
    const unique=[...new Set(monitored)];
    const names=unique.slice(0,5);
    note.textContent=state.errors?.ranking && !secondary?'Rangliste nicht verfügbar':
      (unique.length?'Beobachtung · '+names.join(', ')+(unique.length>5?' · +'+(unique.length-5):''):'Keine Pump-Kandidaten');
    if(secondary)note.textContent+=' · CoinGecko';
    if(state.errors?.ranking)note.textContent+=' · direkter Börsenzugriff gestört';
    const events=state.events??[];
    if(!events.some(e=>[e.direct?.status,e.retest?.status,e.twoCloses?.status].some(status=>status==='open'||status==='closed')))note.textContent+=' · bisher kein Paper-Einstieg';
    panel.append(title,note);
    if(venue==='OKX' && state.routes){
      const routes=Object.entries(state.routes);
      const matched=routes.filter(([,r])=>r.status==='matched').map(([symbol])=>symbol);
      const mapping=document.createElement('small');
      mapping.style.display='block';
      mapping.textContent='Binance-Kandidaten mit OKX-Kontrakt · '+matched.length+' / '+routes.length+
        (matched.length?' · '+matched.join(', '):'');
      panel.append(mapping);
      for(const event of active.filter(e=>e.crossDiscovery)){
        const line=document.createElement('small');
        line.style.display='block';
        const labels={noQuote:'Ausführungskurs fehlt',invalidated:'Stop bereits überschritten',
          insufficientDepth:'Orderbuch zu dünn',open:'Short offen',closed:'Short geschlossen',
          expired:'Rücklauf abgelaufen',gap:'Scanlücke'};
        const reason=event.retest?'Rücklauf · '+(labels[event.retest.status]??'unbekannt'):
          event.direct?'Bruch · '+(labels[event.direct.status]??'unbekannt')+' · Rücklauf ausstehend':
          !event.volumeConfirmedAt?'Volumenbestätigung ausstehend':
          event.failedHigh?'Lokales Tief hält bisher':'Fehlausbruch ausstehend';
        line.textContent=event.symbol+' · '+reason;
        panel.append(line);
      }
    }
    for(const [key,label] of [['direct','Bruch'],['retest','Rücklauf'],['twoCloses','Zwei Schlusskurse']]){
      const legs=events.map(e=>e[key]).filter(Boolean);
      if(!legs.length)continue;
      const closed=legs.filter(leg=>leg.status==='closed');
      const priced=closed.filter(leg=>Number.isFinite(leg.net));
      const metric=document.createElement('small');
      metric.style.display='block';
      metric.textContent=label+' · '+legs.filter(leg=>leg.status==='open').length+' offen · '+closed.length+' geschlossen';
      if(priced.length){
        const net=priced.reduce((sum,leg)=>sum+leg.net,0);
        const value=document.createElement('b');
        value.className=net>0?'paper-gain':net<0?'paper-loss':'';
        value.textContent=' · '+signedMoney.format(net)+' USDT';
        metric.append(value);
      }
      if(closed.length>priced.length)metric.append(' · Funding ausstehend: '+(closed.length-priced.length));
      panel.append(metric);
    }
  }
  return [...nodes,panel];
}
function radarArchiveRows(report, rows){
  const channel=report.dailyChannel;
  const channelRows=[];
  if(channel){
    const labels={scheduled:'Start '+localTime.format(channel.start)+' Wien',unavailable:'Marktdaten fehlen',entry_window_missed:'Einstiegsfenster verpasst',observed:'Beobachtung aktiv'};
    const pos=channel.position;
    const when=channel.lastAttempt && channel.status==='unavailable'?channel.lastAttempt:channel.checkedAt;
    const detail=(labels[channel.status]||'Status unbekannt')+' · '+(pos?(pos.side===1?'Long':'Short')+' offen':'Keine Position')+
      ' · '+count(channel.closed)+' geschlossen · Stand '+localTime.format(when)+' Wien';
    channelRows.push(row('BTC-Tagesausbruch · Paper',number(channel.cash)-1000+number(channel.openNet),'USDT',detail));
    if(pos){
      const fill=document.createElement('small');
      fill.textContent='Einstieg '+money.format(pos.entry)+' · Stop '+money.format(pos.stop)+' USDT · Kurs erfasst '+localTime.format(pos.entryQuote.observedAt)+' Wien';
      channelRows.push(fill);
    }
  }
  return [...channelRows,...radarDetails(report,rows)];
}
export function daytraderRows(report, rows){
  const bot=report.marketTrend.daytrader;
  const pos=bot.position;
  const signal={neutral:'Neutral',long:'Long',short:'Short',unknown:'Unbekannt'}[bot.signal];
  if(!signal)throw Error('signal');
  const realized=number(bot.realizedBeforeFundingUSDT);
  const summary=row('Kumuliert realisiert',realized,'USDT','Signal '+signal+' · '+count(bot.closedCount)+' Trades geschlossen · vor Funding');
  const signalLabel=document.createElement('b');
  signalLabel.textContent='Signal '+signal;
  signalLabel.dataset.tradeSide=bot.signal;
  const note=summary.querySelector('small');
  note.textContent=' · '+count(bot.closedCount)+' Trades geschlossen · vor Funding';
  note.prepend(signalLabel);
  const dashboard=report.daytraderDashboard??{};
  const dashboardRows=[];
  const day=typeof dashboard.day==='string'?dashboard.day:'Europe/Vienna';
  dashboardRows.push(reportMetric('Tagesergebnis',
    dashboard.realizedBeforeFundingUSDT??null,'USDT',day+' · realisiert vor Funding · Europe/Vienna'));
  const valuation=dashboard.openValuation;
  const valuationAt=Number.isSafeInteger(valuation?.at)?localTime.format(valuation.at)+' Wien':'Zeit nicht verfügbar';
  dashboardRows.push(reportMetric('Letzte offene Bewertung',
    valuation?.pnlBeforeFundingUSDT??null,'USDT',valuation?'vor Funding · Stand '+valuationAt:'Keine offene Bewertung'));
  const drawdown=dashboard.observedDrawdown??{};
  const observationCount=Number.isSafeInteger(drawdown.valuationCount)&&drawdown.valuationCount>=0
    ?drawdown.valuationCount:'nicht verfügbar';
  const firstAt=observedTime(drawdown.firstValuationAt);
  const lastAt=observedTime(drawdown.lastValuationAt);
  const window=firstAt&&lastAt&&drawdown.firstValuationAt<=drawdown.lastValuationAt
    ?'beobachtet '+firstAt+'–'+lastAt:'Beobachtungsfenster nicht verfügbar';
  const valuationLabel=observationCount===1?'Bewertung':'Bewertungen';
  const drawdownDetail=window+' · '+observationCount+' '+valuationLabel+' · größte Lücke '+
    observationGap(drawdown.largestGapMs)+
    (drawdown.status==='available'?' · beobachtet vor Funding':' · Historie nicht verfügbar');
  dashboardRows.push(reportMetric('Beobachteter Drawdown',
    drawdown.status==='available'?drawdown.usdt:null,'USDT',drawdownDetail));
  dashboardRows.push(tp1Metric(dashboard.tp1ForwardComparison));
  const volumeStudy=report.marketTrend.volumeFilterStudy;
  if(volumeStudy){
    const detail=comparison('BTC-Volumenfilter · 15-Minuten-Kerzen',rows,'daytrader-volume-filter');
    const coverage=document.createElement('p');
    coverage.textContent='Seit '+localTime.format(volumeStudy.startClose)+' Wien · vollständig '+count(volumeStudy.completeBars)+
      ' · unvollständig '+count(volumeStudy.incompleteBars)+' · ausgelassen '+count(volumeStudy.missedBars);
    detail.append(coverage);
    for(const [side,label] of [['long','Long'],['short','Short']]){
      const arm=volumeStudy[side];
      const stat=document.createElement('p');
      stat.textContent=label+' · Bewegung und Marktbreite erfüllt: '+count(arm.eligible)+
        ' · nur am BTC-Volumen gescheitert: '+count(arm.blocked)+' · davon bei 1,25× bis unter 1,5×: '+count(arm.nearMiss);
      detail.append(stat);
    }
    dashboardRows.push(detail);
  }
  if(!pos){
    const flat=document.createElement('small');
    flat.textContent='Basisstrategie · keine offene Position';
    return [summary,...dashboardRows,flat];
  }
  if(!['long','short'].includes(pos.side))throw Error('position side');
  const side=pos.side==='long'?'Long':'Short';
  const details='Einstieg '+money.format(number(pos.entry))+' · Stop '+money.format(number(pos.stop))+
    ' USDT · '+money.format(number(pos.remaining)*100)+' % offen';
  const open=document.createElement('div');
  const direction=document.createElement('strong');
  direction.dataset.tradeSide=pos.side;
  direction.textContent=side+' offen';
  const levels=document.createElement('small');
  levels.textContent=details;
  open.append(direction,levels);
  return [summary,...dashboardRows,open];
}

function comparison(label,previous,key){
  const details=document.createElement('details');
  details.className='okx-comparison';
  details.dataset.comparison=key;
  details.open=Boolean(previous?.querySelector('[data-comparison="'+key+'"][open]'));
  const summary=document.createElement('summary');
  summary.textContent=label;
  details.append(summary);
  return details;
}
function decemberGridStudy(study,previous){
  const note=document.createElement('p');
  note.textContent='Dezembervergleich · Daten unvollständig';
  const {startInclusive,endExclusive,barsCovered,barsExpected,phase}=study;
  const bar=15*60000;
  if(study.study!=='1831-frozen-btc-spot-grid'||study.market!=='spot'||study.instrument!=='BTC-USDT'||
      study.bar!=='15m'||startInclusive!==Date.UTC(2026,11,2)||endExclusive!==Date.UTC(2026,11,9)||
      barsExpected!==(endExclusive-startInclusive)/bar||!Number.isSafeInteger(barsCovered))return note;
  const period=localTime.format(startInclusive)+' bis '+localTime.format(endExclusive)+' Wien';
  if((phase==='scheduled'||phase==='waiting')&&barsCovered===0){
    note.textContent='Dezembervergleich · '+(phase==='scheduled'?'Geplant':'Wartet auf erste vollständige Kerze')+' · '+period;
    return note;
  }
  const final=phase==='final';
  if((!final&&phase!=='collecting')||study.provisional!==!final||barsCovered<1||barsCovered>barsExpected||
      final!==(barsCovered===barsExpected)||study.valuationAt!==startInclusive+barsCovered*bar)return note;
  const variants=[['fixed','Fest'],['adaptive','Adaptiv'],['model','KI-Filter'],['hold','Halten']];
  const details=comparison('Dezembervergleich · '+(final?'Endstand':'Vorläufig')+' · '+barsCovered+' / '+barsExpected+' Kerzen',previous,'december-grid');
  const scope=document.createElement('p');
  scope.textContent=period+' · Bewertung am '+localTime.format(study.valuationAt)+' Wien · Startwert je 1.000 USDT';
  details.append(scope);
  for(const [key,name] of variants){
    const arm=study.arms?.[key], marked=arm?.markToMarket, sold=arm?.hypotheticalLiquidation;
    if(![marked?.equity,sold?.equity,marked?.vsHold,sold?.vsHold].every(Number.isFinite)||
        !Number.isSafeInteger(arm.fills)||arm.fills<0)return note;
    const element=document.createElement('p');
    const difference=value=>key==='hold'?'':' ('+signedMoney.format(value)+' USDT ggü. Halten)';
    element.textContent=name+' · Marktwert '+money.format(marked.equity)+' USDT'+difference(marked.vsHold)+
      ' · Bei hypothetischem Verkauf '+money.format(sold.equity)+' USDT'+difference(sold.vsHold)+
      (key==='hold'?'':' · '+arm.fills+' modellierte Ausführungen');
    details.append(element);
  }
  return details;
}

function gridModelDecisions(report){
  const note=document.createElement('p');
  const {noAdaptiveQuote,insufficientNeighbors,nonpositiveScore,full,half,
    permittedWithFill,permittedWithoutFill}=report.modelGateBars??{};
  const counts=[noAdaptiveQuote,insufficientNeighbors,nonpositiveScore,full,half,permittedWithFill,permittedWithoutFill];
  const decisions=report.decisions;
  if(!counts.every(n=>Number.isSafeInteger(n)&&n>=0)||
      noAdaptiveQuote+insufficientNeighbors+nonpositiveScore+full+half!==report.bars||
      permittedWithFill+permittedWithoutFill!==full+half||
      decisions?.full!==full||decisions.half!==half||decisions.pause!==insufficientNeighbors+nonpositiveScore||
      permittedWithFill>report.accounts.model.fills||report.accounts.model.fills>2*permittedWithFill){
    note.textContent='KI-Filter · Entscheidungsdaten unvollständig';
    return note;
  }
  note.textContent='KI-Filter · '+report.bars+' Kerzen · '+noAdaptiveQuote+' ohne adaptive Limits · '+
    insufficientNeighbors+' pausiert wegen zu weniger Trainingsbeispiele · '+nonpositiveScore+' pausiert bei Modellwertung ≤ 0';
  if(full+half>0){
    note.textContent+=' · Freigabe mit voller Größe auf '+full+' Kerzen, mit halber Größe auf '+half+
      ' · davon '+permittedWithFill+' mit und '+permittedWithoutFill+' ohne modellierte Ausführung';
  }else{
    note.textContent+=' · Keine Freigabe';
  }
  return note;
}

function gridPauseComparison(report){
  const note=document.createElement('p');
  const {basis,pausedBars,hypotheticalFillBars,positiveBars,negativeBars,tiedBars,sumExcessUSDT}=report.modelPauseComparison??{};
  const counts=[pausedBars,hypotheticalFillBars,positiveBars,negativeBars,tiedBars];
  if(basis!=='independent_full_size_quote_vs_hold_at_same_bar_close_after_fees'||
      !counts.every(value=>Number.isSafeInteger(value)&&value>=0)||pausedBars!==report.decisions?.pause||
      positiveBars+negativeBars+tiedBars!==pausedBars||hypotheticalFillBars>pausedBars||
      positiveBars+negativeBars>hypotheticalFillBars||!Number.isFinite(sumExcessUSDT)||
      (!positiveBars&&!negativeBars&&sumExcessUSDT!==0)){
    note.textContent='Pausierte Limits · Vergleichsdaten unvollständig';
  }else if(!pausedBars){
    note.textContent='Pausierte Limits · Noch keine pausierte Kerze für den Vergleich';
  }else{
    note.textContent='Pausierte Limits bei voller Größe · '+hypotheticalFillBars+' von '+pausedBars+' Kerzen mit simulierter Ausführung'+
      ' · Limitstrategie minus Halten nach Gebühren '+signedMoney.format(sumExcessUSDT)+' USDT'+
      ' · Summe unabhängiger Vergleiche je Kerze';
  }
  return note;
}

export function gridRows(report,previous){
  const rows=[];
  const details=comparison('Risiko, Gebühren und Testfortschritt',previous,'grid');
  for(const [key,name] of [['fixed','Fest'],['adaptive','Adaptiv'],['model','KI-Filter']]){
    const a=report.accounts[key];
    const fills=count(a.fills);
    const basis=fills===0?'Wertänderung des Startbestands':'Kontowert seit Teststart';
    const benchmark=Number.isFinite(a.vsHold)?' · '+amount.format(a.vsHold)+' USDT ggü. Halten':'';
    const risk=capitalReview(a.drawdownFraction);
    rows.push(row(name,number(a.equity)-1000,'USDT',basis+benchmark+(risk?' · '+risk:'')));
    const note=document.createElement('p');
    note.textContent=name+' · '+fills+' Ausführungen'+
      (Number.isSafeInteger(a.cycles)?' · '+a.cycles+' geschlossene Zyklen':'')+
      (Number.isFinite(a.drawdown)?' · Max. Drawdown '+money.format(a.drawdown)+' USDT':'')+
      (Number.isFinite(a.drawdownFraction)?' · '+money.format(a.drawdownFraction*100)+' %':'')+
      (Number.isFinite(a.fees)?' · Gebühren '+money.format(a.fees)+' USDT':'')+' · '+
      reviewProgress(Number.isSafeInteger(report.bars)?report.bars*15:null,a.cycles,'Zyklen');
    details.append(note);
  }
  if(report.modelGateBars!==undefined)details.append(gridModelDecisions(report));
  if(report.modelPauseComparison!==undefined)details.append(gridPauseComparison(report));
  if(Number.isFinite(report.holdEquity)){
    const reference=document.createElement('p');
    reference.textContent='Halten ab Teststart · 500 USDT in BTC und 500 USDT in Cash · Kontowert '+money.format(report.holdEquity)+' USDT';
    details.append(reference);
  }
  rows.push(details);
  if(report.decemberWindow)rows.push(decemberGridStudy(report.decemberWindow,previous));
  return rows;
}
function carryValue(value){
  try{return number(value);}catch{return null;}
}
function carryMetric(name,pnl,detail,breakdown,benchmarks,key,previous){
  const metric=document.createElement('div');
  metric.className='okx-metric';
  const title=document.createElement('strong');
  title.textContent=name;
  const value=document.createElement('strong');
  if(pnl===null){
    value.textContent='PnL nicht verfügbar';
  }else{
    value.textContent='PnL '+amount.format(pnl)+' USDT';
    value.title=amount.format(pnl)+' USDT';
    value.className=pnl>0?'paper-gain':pnl<0?'paper-loss':'';
  }
  const notes=[detail,breakdown,benchmarks].map(text=>{
    const note=document.createElement('small');
    note.style.flexBasis='100%';
    note.textContent=text;
    return note;
  });
  const audit=document.createElement('details');
  audit.className='okx-comparison carry-accounting';
  audit.dataset.account=key;
  audit.open=previous?.querySelector('.carry-accounting[data-account="'+key+'"]')?.open===true;
  const summary=document.createElement('summary');
  summary.textContent='Funding und Modellkosten';
  audit.append(summary,notes[1]);
  metric.append(title,value,notes[0],audit,notes[2]);
  return metric;
}
export function carryRows(report,previous){
  const active=[], cash=[];
  for(const [key,name] of [['always','Durchgehend abgesichert'],['filtered','Mit Funding-Filter']]){
    const a=report.accounts?.[key]??{};
    const planned=report.phase==='planned';
    const quantity=planned?null:carryValue(a.quantity),open=quantity===null||quantity>0;
    const funding=carryValue(a.funding),basis=carryValue(a.basis),costs=carryValue(a.costs);
    const exitReserve=carryValue(a.exitReserve),pnl=planned?null:carryValue(a.pnl);
    const equity=planned?null:carryValue(a.equity);
    const cashBenchmark=carryValue(a.cashBenchmark),holdBenchmark=carryValue(a.holdBenchmark);
    const components=[funding,basis,costs,exitReserve];
    const reconciled=components.every(value=>value!==null)?funding+basis-costs-exitReserve:null;
    const consistent=reconciled!==null&&pnl!==null&&
      Math.abs(reconciled-pnl)<=1e-12*Math.max(1,Math.abs(reconciled),Math.abs(pnl));
    const cashPnl=equity!==null&&cashBenchmark!==null?equity-cashBenchmark:null;
    const benchmarkConsistent=cashPnl!==null&&pnl!==null&&
      Math.abs(cashPnl-pnl)<=1e-12*Math.max(1,Math.abs(cashPnl),Math.abs(pnl));
    const missing=[quantity,...components,pnl,equity,cashBenchmark,holdBenchmark].some(value=>value===null);
    const reasons=[];
    if(planned)reasons.push('geplant');
    if(missing)reasons.push('Werte fehlen');
    if(reconciled!==null&&pnl!==null&&!consistent)reasons.push('Modellabgleich widersprüchlich');
    if(cashPnl!==null&&pnl!==null&&!benchmarkConsistent)reasons.push('Kontowert/Cash/PnL widersprüchlich');
    const status=reasons.length?'Abdeckung unvollständig · '+reasons.join(', '):'Abgleich vollständig';
    const shown=(value,unsigned=false)=>value===null?'nicht verfügbar':
      (unsigned?amount.format(value).replace(/^\+/,''):amount.format(value))+' USDT';
    const detail=(quantity===null?'Positionsstatus unbekannt':open?'BTC Spot + Short':'Cash')+
      ' · Konto '+(equity===null?'nicht verfügbar':money.format(equity)+' USDT')+
      ' · '+(!planned&&Number.isSafeInteger(a.settlementsHeld)&&a.settlementsHeld>=0?a.settlementsHeld:'unbekannt')+
      ' Funding-Abrechnungen';
    const accounting='Kumuliert · Funding '+shown(funding)+' · Basis '+shown(basis)+
      ' · angefallene Modellkosten '+shown(costs,true)+
      ' · geschätzte Liquidationskosten auf offenen Beinen '+shown(exitReserve,true)+
      ' · Abgleich (Funding + Basis − Kosten − Exitreserve) '+shown(reconciled)+
      ' · berichteter PnL '+shown(pnl)+' · '+status;
    const comparison=benchmarkConsistent
      ?'Abstand zum Cash-Benchmark '+shown(cashPnl)+' · zum BTC-Halten '+shown(equity===null||holdBenchmark===null?null:equity-holdBenchmark)
      :cashPnl!==null&&pnl!==null
        ?'Benchmarkvergleich nicht verfügbar · Kontowert, Cash-Benchmark und berichteter PnL nicht konsistent'
        :'Benchmarkvergleich nicht verfügbar · erforderliche Kontowerte fehlen';
    const metric=carryMetric(name,pnl,detail,accounting,comparison,key,previous);
    (open?active:cash).push(metric);
  }
  if(!active.length || !cash.length)return [...active,...cash];
  const details=document.createElement('details');
  details.className='okx-comparison carry-cash';
  details.open=previous?.querySelector('.carry-cash')?.open===true;
  const summary=document.createElement('summary');
  summary.textContent='Varianten ohne Position ('+cash.length+')';
  details.append(summary,...cash);
  return [...active,details];
}
function carryBookLines(report){
  const {config,createdAt,start,armedAt,counts,slots}=report;
  const validTime=value=>Number.isSafeInteger(value)&&value>0&&value<=8640000000000000;
  if(config?.version!==1||config.spot!=='BTC-USDT'||config.swap!=='BTC-USDT-SWAP'||
      !validTime(start)||!validTime(createdAt)||
      (armedAt!==null&&(!validTime(armedAt)||armedAt<createdAt))||!Array.isArray(slots))throw Error('book report');
  const expected=count(counts.expectedDecisions);
  if(slots.length!==expected||(expected>0&&armedAt===null))throw Error('observation count');
  const clockLabel=at=>localTime.format(at)+' Wien';
  if(!expected)return [
    armedAt===null?'Aktivierung ausstehend':'Erste Beobachtung ausstehend',
    'Geplanter erster Termin '+clockLabel(start)
  ];
  const last=slots.at(-1)?.slot;
  if(!validTime(last)||last<start)throw Error('observation time');
  const pairs=count(counts.validPairs),actions=count(counts.eligibleActions),missed=count(counts.missedSlots);
  const matched=count(counts.matchedActions),partial=count(counts.partialCoverage);
  const unresolved=count(counts.unresolvedDecisions),references=count(counts.unresolvedReferences);
  if(pairs+missed>expected||missed>unresolved||actions>expected||matched+partial>actions||matched+partial>pairs||
      unresolved>expected||references>unresolved)throw Error('observation coverage');
  return [
    'Gültige Kurspaare '+pairs+' / '+expected+' Termine · letzter Termin '+clockLabel(last),
    'Modellaktionen '+actions+' · davon vollständig abgedeckt '+matched+' · teilweise '+partial,
    'Ungeklärte Termine '+unresolved+' · ohne bestätigte Referenz '+references+' · Erfassungsfenster verpasst '+missed
  ];
}

export function mountCarryBookObserver(section){
  const details=document.createElement('details');
  details.className='okx-comparison carry-books';
  const heading=document.createElement('summary');
  heading.textContent='OKX-Orderbuch · Kursbeobachtung';
  const body=document.createElement('div');
  body.className='okx-body';
  details.append(heading,body);
  section.append(details);
  let busy=false,nextRead=0;
  function show(lines){
    body.replaceChildren(...lines.map(text=>{
      const line=document.createElement('small');line.textContent=text;return line;
    }));
  }
  async function refresh(){
    if(!section.open||!details.open||document.hidden||busy||Date.now()<nextRead)return;
    busy=true;nextRead=Date.now()+60000;
    try{
      if(!body.childElementCount)show(['Beobachterbericht wird geladen …']);
      const response=await fetch(source+'btc-carry-book-observer-report.json?ref=paper-dashboard-data',{
        credentials:'omit',cache:'no-store',headers:{Accept:'application/vnd.github.raw+json'},signal:AbortSignal.timeout(10000)
      });
      if(response.status===404){show(['Noch kein Beobachterbericht veröffentlicht.']);return;}
      if(!response.ok)throw Error('observer response');
      show(carryBookLines(await response.json()));
    }catch{show(['Beobachterbericht derzeit nicht lesbar.']);}
    finally{busy=false;}
  }
  details.addEventListener('toggle',refresh);
  section.addEventListener('toggle',refresh);
  return refresh;
}

function swingRows(report, previous){
  function element(tag, text, className){
    const node=document.createElement(tag);
    node.textContent=text;
    if(className)node.className=className;
    return node;
  }
  function result(label, value){
    return element('strong', label+' '+signedMoney.format(value)+' USDT',
      value>0?'paper-gain':value<0?'paper-loss':'');
  }
  return [['fib','Fibonacci'],['pullback','Rücksetzer · 20h-Mittel']].map(([key,label])=>{
    const arm=report.arms[key], pos=arm.position;
    const balance=number(arm.balances.compound), fixed=number(arm.balances.fixed);
    const card=document.createElement('details');
    card.className='swing-arm';
    card.dataset.arm=key;
    card.open=Boolean(previous.querySelector('[data-arm="'+key+'"][open]'));
    const summary=document.createElement('summary');
    const line=element('span','','swing-line');
    line.append(element('strong',label),result('PnL',balance-1000));
    const metrics=element('span','','swing-line swing-meta');
    const side=pos?(pos.d===1?'long':pos.d===-1?'short':null):'neutral';
    if(!side)throw Error('position direction');
    const badge=element('b',{long:'Long offen',short:'Short offen',neutral:'Keine Position'}[side]);
    badge.dataset.tradeSide=side;
    metrics.append(badge,element('span',count(arm.closed)+' geschlossen'));
    summary.append(line,metrics);
    card.append(summary);
    if(pos){
      card.append(element('p','Einstieg '+money.format(number(pos.entry))+' · Stop '+money.format(number(pos.stop))+' USDT'),
        element('p','Restposition '+Math.round(number(pos.remaining)*100)+' % · '+count(pos.stage)+' von 2 Gewinnstufen erreicht'));
    }
    card.append(element('p','Realisiertes Guthaben '+money.format(balance)+' USDT'),
      result('PnL bei Fixrisiko',fixed-1000),
      element('p','Compounding gegenüber Fixrisiko '+signedMoney.format(balance-fixed)+' USDT'));
    return card;
  }).concat(element('small','Realisierter PnL nach Modellgebühren · vor Funding'));
}
export function scalpPairSummary(paired){
  if(!paired)return null;
  const n=paired.paired_count;
  if(!Number.isSafeInteger(n)||n<0)return 'Haltedauervergleich · Daten unvollständig';
  if(!n)return paired.coverage?.status==='complete'?'Noch keine gemeinsam geschlossenen Einstiege':
    'Keine Paare im verfügbaren Journal · Abdeckung unklar';
  const ten=paired.paired_net_usdt?.['10'], twenty=paired.paired_net_usdt?.['20'];
  const delta=paired.difference_20_minus_10_usdt;
  if(![ten,twenty,delta].every(Number.isFinite))return 'Haltedauervergleich · Daten unvollständig';
  const coverage=paired.coverage?.status==='complete'?'':' · Journalabdeckung unvollständig';
  return n+' gemeinsame '+(n===1?'Position':'Positionen')+' · 10 min '+signedMoney.format(ten)+
    ' USDT · 20 min '+signedMoney.format(twenty)+' USDT · Differenz (20 − 10 min) '+
    signedMoney.format(delta)+' USDT · modelliert vor Funding'+coverage;
}

function scalpCostDetails(paired){
  if(!Number.isSafeInteger(paired?.paired_count)||paired.paired_count<=0)return [];
  const lines=[];
  for(const duration of ['10','20']){
    const arm=paired.cost_attribution?.[duration];
    const totals=arm?.usdt;
    if(arm?.matched_model_count!==paired.paired_count||arm.unsupported_count!==0||
        arm.mismatch_count!==0||!totals)return [];
    const {gross_move:gross,impact_cost:impact,fees,net}=totals;
    const published=paired.paired_net_usdt?.[duration];
    if(![gross,impact,fees,net,published].every(Number.isFinite)||impact<0||fees<0||
        Math.abs(net-published)>1e-7||Math.abs(gross-impact-fees-net)>1e-7)return [];
    lines.push(duration+' min · Brutto '+signedMoney.format(gross)+' · Preiseffekt −'+money.format(impact)+
      ' · Gebühren −'+money.format(fees)+' · Netto '+signedMoney.format(net)+' USDT');
  }
  return lines;
}

function scalpQuoteCoverage(audit,previous){
  if(!audit||typeof audit!=='object')return null;
  const observed=audit.observedExecutions;
  const coverage={
    opportunistic_observation_cadence:'stichprobenartige Abdeckung',
    opportunistic_entries_with_targeted_timeout_exits:'Einstiege stichprobenartig · Timeout-Quotes gezielt ergänzt'
  }[audit.coverageMode];
  const label='Timeout-Quotes · '+(coverage||'Abdeckung unbekannt')+
    ' · '+(observed===0?'0 beobachtete Ausführungen':'Ausführungen unbekannt');
  const details=comparison(label,previous,'scalp-quotes');

  const validCount=value=>Number.isSafeInteger(value)&&value>=0;
  const {eligibleClosedTrades,missingEntry,missingExit,paired}=audit;
  if(audit.status!=='hypothetical_only'||typeof coverage!=='string'||
      observed!==0||![eligibleClosedTrades,missingEntry,missingExit,paired].every(validCount)||
      paired>eligibleClosedTrades||missingEntry>eligibleClosedTrades||missingExit>eligibleClosedTrades){
    const note=document.createElement('p');
    note.textContent='Quote-Abgleich · Daten unvollständig';
    details.append(note);
    return details;
  }

  const counts=document.createElement('p');
  counts.textContent='Quote-Paare · '+paired+' von '+eligibleClosedTrades+' auswertbaren Timeout-Trades';
  details.append(counts);
  const missing=document.createElement('p');
  missing.textContent='Fehlende Quotes · Einstieg '+missingEntry+' · Ausstieg '+missingExit+' (kann sich überschneiden)';
  details.append(missing);

  const admittedAt=audit.prospectiveStart;
  if(Number.isSafeInteger(admittedAt)){
    const date=new Date(admittedAt);
    if(Number.isFinite(date.getTime())){
      const admission=document.createElement('small');
      admission.textContent='Prospektiv zugelassen ab '+date.toISOString();
      details.append(admission);
    }
  }

  const result=document.createElement('p');
  if(!paired){
    result.textContent='Kein vergleichbares Ergebnis';
  }else if(Number.isFinite(audit.modeledNetUSDT)&&Number.isFinite(audit.quoteBasedNetUSDT)){
    result.textContent='Netto vor Funding · Modell '+signedMoney.format(audit.modeledNetUSDT)+
      ' USDT · hypothetischer Orderbuchwert '+signedMoney.format(audit.quoteBasedNetUSDT)+' USDT (gleiche Modellmenge aus 100 USDT · verfügbare Orderbuchmenge unbekannt)';
  }else{
    result.textContent='Vergleichswerte unvollständig';
  }
  details.append(result);
  return details;
}

export function scalpRows(report,previous){
  const side=report.position?.side;
  const status=side===1?'Long offen':side===-1?'Short offen':'Keine Position';
  const rows=[row('BTC · 1 Minute',number(report.balance)-1000,'USDT',status+' · '+count(report.closed)+
    ' geschlossen · '+count(report.minutes)+' Minuten ausgewertet · realisiert vor Funding')];
  const research=comparison('Haltedauer, Abdeckung und Orderbuch',previous,'scalp');
  if(report.entryTimingResults){
    for(const [key,label] of [['timely','Binnen 2 min erkannt'],['delayed','Später erkannt'],['unknown','Zeitpunkt unbekannt']]){
      const group=report.entryTimingResults[key];
      if(group)research.append(row(label,group.pnl,'USDT',count(group.closed)+' geschlossen · Replay vor Funding seit Messbeginn'));
    }
  }
  if(report.timeoutComparison){
    const detail=document.createElement('p');
    const arms=report.timeoutComparison.arms;
    detail.textContent='Haltedauer im Minuten-Replay · '+['10','20'].map(n=>
      n+' min: '+signedMoney.format(number(arms[n].balance)-1000)+' USDT ('+count(arms[n].closed)+' geschlossen)').join(' · ');
    research.append(detail);
    const summary=scalpPairSummary(report.timeoutComparison.paired);
    if(summary){
      const paired=document.createElement('p');
      paired.textContent=summary;
      research.append(paired);
      for(const line of scalpCostDetails(report.timeoutComparison.paired)){
        const detail=document.createElement('p');
        detail.textContent=line;
        research.append(detail);
      }
    }
  }
  if(report.coverage){
    const stats=report.coverage;
    const note=document.createElement('small');
    const prior=count(stats.unclassified);
    if(count(stats.delayed)>report.minutes/2){
      const quality=document.createElement('small');
      quality.className='okx-quality';
      quality.textContent='Überwiegend nachträglich ausgewertet · '+count(stats.timely)+' von '+count(report.minutes)+' Minuten binnen 2 min';
      rows.push(quality);
    }
    note.textContent='Signalprüfung seit Messbeginn · '+count(stats.timely)+' binnen 2 Min · '+
      count(stats.delayed)+' später'+(prior?' · '+prior+' frühere Minuten ohne Zeitmessung':'')+
      ' · '+count(stats.signals)+' Signale · '+count(stats.entries)+' modellierte Einstiege';
    research.append(note);
  }
  if(report.activityFilterComparison){
    const study=report.activityFilterComparison;
    const validCount=n=>Number.isSafeInteger(n)&&n>=0;
    const accepted=study.qualifying?.entries, skipped=study.skipped?.entries;
    const closed=study.paired?.closed, delayed=study.delayedEntriesExcluded;
    const note=document.createElement('p');
    if(study.basis!=='modeled_minute_replay_before_funding'||
        !Number.isSafeInteger(study.lookbackMinutes)||study.lookbackMinutes<=0||
        !Number.isFinite(study.minRangeFraction)||study.minRangeFraction<=0||
        ![accepted,skipped,closed,delayed].every(validCount)||closed>accepted+skipped){
      note.textContent='Aktivitätsfilter · Daten unvollständig';
    }else{
      const threshold=(100*study.minRangeFraction).toLocaleString('de-AT',{maximumFractionDigits:4});
      note.textContent='Aktivitätsfilter · '+study.lookbackMinutes+'-Minuten-Spanne mindestens '+threshold+' % · '+accepted+' zugelassen · '+skipped+' übersprungen · '+delayed+' verspätet';
      const {baselineNetUSDT,filteredNetUSDT,differenceUSDT}=study.paired;
      if(!closed)note.textContent+=' · Noch kein abgeschlossener Vergleich';
      else if([baselineNetUSDT,filteredNetUSDT,differenceUSDT].every(Number.isFinite)){
        note.textContent+=' · '+closed+' geschlossen · Modell vor Funding: mit Filter '+signedMoney.format(filteredNetUSDT)+
          ' USDT · ohne Filter '+signedMoney.format(baselineNetUSDT)+' USDT · Differenz '+signedMoney.format(differenceUSDT)+' USDT';
      }else note.textContent+=' · Ergebnis unvollständig';
    }
    research.append(note);
  }
  if(report.quoteAudit){
    const audit=report.quoteAudit;
    const note=document.createElement('p');
    const matched=count(audit.matchedEntries??0);
    note.textContent='Orderbuch binnen 10 s · '+count(audit.timely)+' von '+count(audit.samples)+
      ' Stichproben · '+matched+' vergleichbare Einstiege';
    if(matched){
      const bps=number(audit.sumAdverseBps)/matched;
      note.textContent+=' · Ø '+money.format(Math.abs(bps))+' Basispunkte '+
        (bps>0?'schlechter als im Modell':bps<0?'besser als im Modell':'Abweichung');
    }
    research.append(note);
    const quoteCoverage=scalpQuoteCoverage(audit.roundTripComparison,previous);
    if(quoteCoverage)research.append(quoteCoverage);
  }
  if(research.children.length>1)rows.push(research);
  return rows;
}
function walletCoverage(report){
  const end=report.asOf;
  const start=Math.max(report.start,end-3600000);
  if(!Number.isFinite(start)||!Number.isFinite(end)||end<=start||!Array.isArray(report.windows))return null;
  let cursor=start, observed=0;
  for(const window of report.windows){
    if(!Number.isFinite(window?.start)||!Number.isFinite(window.end))continue;
    const from=Math.max(cursor,window.start),to=Math.min(end,window.end);
    if(to>from){
      observed+=to-from;
      cursor=to;
    }
  }
  const elapsed=end-start;
  return {observed,elapsed};
}
function walletRows(report){
  const copy=report.copy, confirmation=report.confirmation;
  const decisions=Object.values(confirmation.decisions);
  const rows=[
    row('Wallet-Kopie',number(copy.balance)-1000,'USDT',Object.keys(copy.positions).length+' offen · '+copy.closed+' geschlossen · vor Funding'),
    row('BTC-Pullback mit Bestätigung',number(confirmation.balance)-1000,'USDT',decisions.filter(d=>d.accepted).length+' bestätigt · '+decisions.filter(d=>d.coverage==='incomplete').length+' unvollständig beobachtet · vor Funding')
  ];
  const note=document.createElement('small');
  note.textContent=report.error?'Datenerfassung unterbrochen · '+report.error:
    report.comparisonError?'Pullback-Abgleich ausstehend':
    '3 Wallets · BTC und ETH · je 1.000 USDT Paper-Startkapital';
  const coverage=walletCoverage(report);
  if(coverage){
    const sample=document.createElement('p');
    const minutes=ms=>(ms/60000).toLocaleString('de-AT',{maximumFractionDigits:1});
    sample.textContent='Beobachtung bis Berichtszeit · '+minutes(coverage.observed)+' von '+minutes(coverage.elapsed)+' min';
    if(coverage.elapsed-coverage.observed>=1000)
      sample.append(' · '+minutes(coverage.elapsed-coverage.observed)+' min ohne Abdeckung');
    rows.push(sample);
  }
  return [...rows,note];
}
function shortRows(report){
  return [['historyFilter','Mit Historienfilter'],['control','Ohne Historienfilter']].map(([key,name])=>{
    const a=report[key];
    const risk=capitalReview(a.drawdownFraction);
    return row(name,number(a.equity)-1000,'USDT',count(a.open)+' offen · '+count(a.closed)+' geschlossen'+(risk?' · '+risk:''));
  });
}

export function macdStatus(report,now,maxAgeMinutes){
  if(report.mode!=='forward'||report.ordersPlaced!==false||report.replayResultsIncluded!==false)
    throw Error('unexpected MACD report');
  switch(report.status){
    case 'collecting':
      if(!Number.isSafeInteger(report.lastObservationAt)||report.lastObservationAt<=0||report.lastObservationAt>now+60000)
        throw Error('invalid observation time');
      return now-report.lastObservationAt>maxAgeMinutes*60000?['🟡','Stand veraltet']:['🟢','Sammelt Kerzen'];
    case 'complete':return ['🔴','Sieben-Tage-Test beendet'];
    case 'blocked_missing_bar':return ['🟡','Gestoppt · Kerze fehlt'];
    case 'missed_observation_window':return ['🟡','Gestoppt · Beobachtungsfenster verpasst'];
    case 'blocked_warmup_receipt_boundary':return ['🟡','Wartet auf vollständigen Startdatensatz'];
    default:throw Error('unknown MACD status');
  }
}

export function macdRows(report){
  const note=document.createElement('p');
  if(report.status==='blocked_warmup_receipt_boundary'){
    note.textContent='Der Sieben-Tage-Vergleich hat noch nicht begonnen.';
    return [note];
  }
  const {modeled,observed}=report.comparison;
  if(modeled.basis!=='bar_open_proxy_not_observed_execution'||observed.basis!=='quote_observations'||
      report.rules.funding!=='excluded')throw Error('unknown MACD valuation');
  const strategy=modeled.crossover, baseline=modeled.baseline;
  const bars=count(strategy.barCount), total=count(report.rules.forwardBars);
  if(count(baseline.barCount)!==bars||bars>total||!total)throw Error('invalid MACD coverage');
  const observations=count(observed.crossover.fillCount);
  note.textContent=bars+' / '+total+' Viertelstundenkerzen · '+observations+' beobachtete MACD-Ausführungen';
  if(observed.crossover.netPnl==null)note.textContent+=' · Beobachteter PnL offen';
  else note.textContent+=' · Beobachteter PnL '+signedMoney.format(number(observed.crossover.netPnl))+' USDT';
  const pending=strategy.pendingSignal;
  if(report.status==='collecting'&&[1,-1].includes(pending?.side)&&
      Number.isSafeInteger(pending.observedAt)&&pending.observedAt>0&&
      Number.isSafeInteger(pending.eligibleBarAt)&&pending.eligibleBarAt>pending.observedAt){
    note.textContent+=' · '+(pending.side===1?'Long':'Short')+'-Signal erfasst '+localTime.format(pending.observedAt)+
      ' · frühester Modelleinstieg '+localTime.format(pending.eligibleBarAt)+' Wien';
  }
  if(!bars)return [note];
  const openSide={0:'Flat',1:'Long offen','-1':'Short offen'}[strategy.openSide];
  if(!openSide)throw Error('invalid MACD position');
  const position=strategy.openPosition;
  let positionLabel=openSide;
  if(strategy.openSide!==0&&position?.side===strategy.openSide&&Number.isFinite(position.entryFill)&&
      position.entryFill>0&&Number.isSafeInteger(position.entryAt)&&position.entryAt>0){
    positionLabel+=' · Einstieg '+money.format(position.entryFill)+' USDT am '+localTime.format(position.entryAt)+' Wien';
  }
  const trades=positionLabel+' · '+count(strategy.longTrades)+' Long · '+count(strategy.shortTrades)+' Short · '+count(strategy.closedTradeCount)+' geschlossen';
  const strategyNet=number(strategy.netPnl), holdNet=number(baseline.netPnl);
  let breakdown='';
  if(Number.isFinite(strategy.realizedNetPnl)&&Number.isFinite(strategy.unrealizedNetPnl)){
    breakdown=' · Realisiert '+signedMoney.format(strategy.realizedNetPnl)+' USDT';
    if(strategy.openSide!==0){
      breakdown+=' · Offen '+signedMoney.format(strategy.unrealizedNetPnl)+' USDT (inkl. geschätzter Ausstiegsgebühr)';
    }
  }
  return [row('MACD · Modell',strategyNet,'USDT',trades+breakdown+' · vor Funding'),
    row('Buy-and-Hold · Modell',holdNet,'USDT','MACD minus Buy-and-Hold '+signedMoney.format(strategyNet-holdNet)+' USDT · vor Funding'),note];
}

function studyNote(text){
  const note=document.createElement('p');
  note.textContent=text;
  return note;
}

function studyWindow(report){
  if(!Number.isSafeInteger(report.start)||!Number.isSafeInteger(report.end)||report.start>=report.end)throw Error('study window');
  return localTime.format(report.start)+' bis '+localTime.format(report.end)+' Wien';
}

function pairedModelResults(controlName,challengerName,control,challenger,currency){
  if(![control,challenger].every(Number.isFinite))throw Error('paired results');
  return [row(controlName,control,currency,'Modell nach Gebühren · vor Funding'),
    row(challengerName,challenger,currency,'Differenz zur Kontrolle '+signedMoney.format(challenger-control)+' '+currency+' · vor Funding')];
}

export function fibConfirmationRows(report){
  if(report.study!=='fib-confirmation-15m-v1'||report.currency!=='USD')throw Error('unexpected Fib study');
  const {candidates,confirmed,paired,unresolved,skipped,immediateNetUSD,confirmedNetUSD}=report.summary;
  [candidates,confirmed,paired,unresolved,skipped].forEach(count);
  if(confirmed>candidates||paired>candidates)throw Error('Fib sample');
  const rows=[studyNote(studyWindow(report)+' · '+candidates+' von mindestens 50 Signalen · '+confirmed+' von mindestens 20 bestätigten Einstiegen'),
    studyNote(paired+' abgeschlossene Vergleiche · '+skipped+' übersprungen · '+unresolved+' ungeklärt'+
      (report.missedBars===undefined?'':' · '+count(report.missedBars)+' verpasste Kerzen'))];
  if(paired)rows.push(...pairedModelResults('Sofortiger Einstieg','Bestätigter Einstieg',immediateNetUSD,confirmedNetUSD,'USD'));
  return rows;
}

export function macdTrendRows(report){
  if(report.study!=='btc-macd-4h-trend-v1')throw Error('unexpected MACD trend study');
  const n=count(report.completedIntervals), accepted=count(report.acceptedIntervals);
  if(accepted>n)throw Error('MACD sample');
  const rows=[studyNote(studyWindow(report)+' · '+count(report.observedBars)+' beobachtete Kerzen · '+count(report.missedBars)+' verpasst'),
    studyNote(n+' von mindestens 30 abgeschlossenen Vergleichen · '+accepted+' mit Trendfreigabe · '+count(report.unresolvedIntervals)+' ungeklärt')];
  if(n)rows.push(...pairedModelResults('MACD ohne Filter','MACD mit Trendfilter',report.controlNetBeforeFunding,report.filteredNetBeforeFunding,'USDT'));
  return rows;
}

export function createOkxOverview(fibonacci,archivedFib){
  const root=document.createElement('section');
  root.id='okx-overview';
  root.setAttribute('aria-label','OKX-Tradingübersicht');
  const heading=document.createElement('h2');
  heading.textContent='Strategien im Fokus';

  const groups=[
    ['Wallet-Trader · Paper','wallet-paper',walletRows,60],
    ['BTC Fib-Swing-Compounder · Paper','fib-swing-paper',swingRows,120],
    ['BTC Fib · Einstiegsbestätigung · Paper','fib-confirmation-forward',fibConfirmationRows,45],
    ['BTC MACD · Vierstunden-Trendfilter · Paper','btc-macd-trend-paper',macdTrendRows,45],
    ['BTC MACD · 15 min · Paper','btc-macd-forward',macdRows,30],
    ['BTC Volumen-Scalper · Paper','btc-scalp-paper',scalpRows,45],
    ['BTC Volumen-Daytrader · Paper','short-radar',daytraderRows,45],
    ['BTC Long/Short · Demo','okx-filter-demo',demoRows,90],
    ['BTC Short-Compounder · Futures-Paper','btc-compound-paper',compoundRows,90],
    ['BTC Funding-Carry · Paper','btc-funding-carry',carryRows,720],
    ['BTC-Grid · Paper','btc-grid-paper',gridRows,45],
    ['Short nach Fehlausbruch · Paper','okx-rejection-paper',shortRows,360]
  ];
  const positions=document.createElement('h2');
  positions.textContent='Offene Positionen';
  const riskList=document.createElement('ul');
  riskList.id='okx-open-risk';
  const research=document.createElement('p');
  research.className='okx-research';
  for(const [id,title,url] of [
    ['focus-lowvol','LowVol V2 · Wochenerfassung','https://github.com/Achi1984/meridian/issues/1867'],
    ['focus-short-retest','15-Minuten-Short-Retest · neuer Paper-Vergleich','https://github.com/Achi1984/meridian/issues/1868']
  ]){
    const link=document.createElement('a');
    link.id=id;link.href=url;link.textContent=title;
    research.append(link);
  }
  const archive=document.createElement('details');
  archive.id='strategy-archive';
  archive.className='card';
  const archiveTitle=document.createElement('summary');
  archiveTitle.textContent='Strategiearchiv';
  const archivedModels=document.createElement('div');
  archivedModels.id='okx-archived-models';
  const staleTitle=document.createElement('h3');
  staleTitle.textContent='Veraltete Positionsmeldungen (älter als 7 Tage)';
  const staleList=document.createElement('ul');
  staleList.id='okx-stale-risk';
  staleTitle.hidden=staleList.hidden=true;
  archive.append(archiveTitle,staleTitle,staleList,archivedModels);
  archivedModels.append(archivedFib);
  const uncertain=document.createElement('h3');
  uncertain.textContent='Zuletzt offen gemeldet';
  const uncertainList=document.createElement('ul');
  uncertainList.id='okx-unconfirmed-risk';
  root.append(positions,riskList,uncertain,uncertainList,heading,archive);
  const css=document.createElement('style');
  css.textContent=`
    :is(#okx-overview,#okx-archived-models) .okx-metric{display:grid;grid-template-columns:minmax(0,1fr) max-content;gap:3px 8px;padding:7px 0;border-bottom:1px solid var(--line,#334155)}
    :is(#okx-overview,#okx-archived-models) .okx-metric>strong:nth-child(2){text-align:right;font-variant-numeric:tabular-nums}
    :is(#okx-overview,#okx-archived-models) .okx-metric>small{grid-column:1/-1}
    :is(#okx-overview,#okx-archived-models) details.card>summary.okx-head{display:grid;grid-template-columns:minmax(0,1fr) 1rem;align-content:center;align-items:center;gap:3px 8px;cursor:pointer;min-height:48px;text-transform:none;letter-spacing:normal}
    :is(#okx-overview,#okx-archived-models) details.card>summary.okx-head::after{content:'▾';grid-column:2;grid-row:1/3;color:#aac0d5;font-size:.95rem}
    :is(#okx-overview,#okx-archived-models) details.card[open]>summary.okx-head::after{content:'▴'}
    :is(#okx-overview,#okx-archived-models) .okx-head::-webkit-details-marker{display:none}
    :is(#okx-overview,#okx-archived-models) .okx-head>strong{font-size:1rem}
    :is(#okx-overview,#okx-archived-models) details.card>.okx-head>small{grid-column:1;display:block;font:400 .82rem/1.35 system-ui;color:#b8c7d7}
    :is(#okx-overview,#okx-archived-models) details.card>.okx-head>small span{font:inherit}
    :is(#okx-overview,#okx-archived-models) .okx-head>small::before{content:'';display:inline-block;width:.55em;height:.55em;background:var(--status-tone,#94a3b8);border-radius:50%;margin-right:.45em}
    :is(#okx-overview,#okx-archived-models) .okx-comparison>summary{cursor:pointer;min-height:44px;align-content:center}
    :is(#okx-overview,#okx-archived-models) details.card>summary.okx-head{padding:9px 13px;margin:0;line-height:1.3}
    :is(#okx-overview,#okx-archived-models)>details.card{padding:0;margin-block:6px;border-radius:12px}
    :is(#okx-overview,#okx-archived-models) details.card>.okx-body{border-top:1px solid var(--line);padding:4px 13px 10px}
    :is(#okx-overview,#okx-archived-models) .okx-body>small{display:block;line-height:1.45;margin-block:4px}
    :is(#okx-overview,#okx-archived-models) .okx-metric{grid-template-columns:minmax(0,1fr) auto;align-items:baseline}
    :is(#okx-overview,#okx-archived-models) .carry-accounting{grid-column:1/-1;margin:4px 0}
    :is(#okx-overview,#okx-archived-models) .carry-accounting>small{display:block;padding:0 12px 10px;line-height:1.5}
    :is(#okx-overview,#okx-archived-models) .okx-summary-result{display:block;font-variant-numeric:tabular-nums;transform:none}
    :is(#okx-overview,#okx-archived-models) details.card>.okx-head>small .okx-summary-result{font-weight:650}
    :is(#okx-overview,#okx-archived-models) .okx-body>small+small{margin-top:5px}
    :is(#okx-overview,#okx-archived-models) .carry-books{margin:4px 12px 10px}
    :is(#okx-overview,#okx-archived-models) .carry-books>.okx-body{padding:0 12px 8px}
    :is(#okx-overview,#okx-archived-models) .okx-quality{color:#f3c680}
    #okx-open-risk,#okx-unconfirmed-risk,#okx-stale-risk{list-style:none;padding:0;margin:0 0 14px}
    #okx-open-risk li,#okx-unconfirmed-risk li,#okx-stale-risk li{padding:6px 12px;border-inline-start:3px solid #8cc8ff}
    #okx-unconfirmed-risk li,#okx-stale-risk li{border-color:#efc477}
    #okx-open-risk small,#okx-unconfirmed-risk small,#okx-stale-risk small{display:block;color:#b8c7d7}
    #okx-unconfirmed-risk small,#okx-stale-risk small{color:#efc477}
    #okx-overview .okx-research{margin:6px 0}
    #okx-overview .okx-research a{display:flex;align-items:center;min-height:44px}
    #strategy-archive>summary{min-height:48px;cursor:pointer;align-content:center}
    #strategy-archive>.card>summary{font-size:1rem;letter-spacing:0}
    @media(max-width:600px){
      #strategy-archive>details.card{padding:0 14px;margin:8px 0}
      #strategy-archive>details.card[open]{padding-bottom:12px}
      #strategy-archive>details.card>summary{
        display:grid;grid-template-columns:minmax(0,1fr) auto;align-content:center;gap:2px 12px;
        margin-inline:-14px;padding:10px 14px!important;min-height:56px!important
      }
      #strategy-archive>details.card>summary::after{
        content:"";grid-column:2;grid-row:1 / span 2;align-self:center;
        width:8px;height:8px;border:solid currentColor;border-width:0 2px 2px 0;
        transform:rotate(45deg);margin:-4px 3px 0 0
      }
      #strategy-archive>details.card[open]>summary::after{transform:rotate(225deg);margin-top:4px}
      #strategy-archive>details.card>summary:focus-visible{outline-offset:-3px}
      #view-strategies>#strategy-archive.card{padding-inline:0;border-inline:0}
      #view-strategies>#strategy-archive.card>summary{margin-inline:0}
    }
    @media(max-width:600px){#okx-overview>.card{padding:10px 12px;margin-block:6px}#okx-overview>.card h2{margin-block:4px 8px}:is(#okx-overview,#okx-archived-models) .okx-metric{font-size:.94rem}body:has(#nav [data-v="strategies"][aria-current="page"]) #version-toggle{font-size:.75rem;padding:4px 8px;min-height:44px}}
  `;
  root.prepend(css);
  const riskCards=[fibonacci,archivedFib];
  function updateRisk(){
    const confirmed=[],pending=[],stale=[];
    for(const card of riskCards){
      if(card.dataset.openPosition!=='true')continue;
      const at=Number(card.dataset.riskAt);
      const dated=Number.isFinite(at)&&at>0;
      const fresh=dated&&card.dataset.riskStale==='false';
      const item=document.createElement('li');
      item.textContent=card.dataset.riskLabel;
      const note=document.createElement('small');
      const stamp=dated?localTime.format(at)+' Wien':'Zeitpunkt unbekannt';
      note.textContent=(fresh?'Stand ':'Bestätigung ausständig · ')+stamp;
      item.append(note);
      (fresh?confirmed:dated&&Date.now()-at>7*864e5?stale:pending).push(item);
    }
    positions.hidden=riskList.hidden=!confirmed.length;
    uncertain.hidden=uncertainList.hidden=!pending.length;
    riskList.replaceChildren(...confirmed);
    uncertainList.replaceChildren(...pending);
    staleTitle.hidden=staleList.hidden=!stale.length;
    staleList.replaceChildren(...stale);
  }
  fibonacci.addEventListener('fib-positions',updateRisk);
  const updates=groups.map(([title,file,render,maxMinutes])=>{
    const section=document.createElement('details');
    section.id='overview-'+file;
    section.className='card';
    section.dataset.riskLabel=title;
    riskCards.push(section);
    const inFocus=render===daytraderRows||render===compoundRows;
    archivedModels.append(section); // 16.12.: alte Paper-Bots ins Strategiearchiv (Christoph)
    let sibling, siblingRows;
    if(inFocus){
      sibling=document.createElement('details');
      sibling.className='card';
      sibling.id='overview-'+file+'-archive';
      const summary=document.createElement('summary');
      summary.className='okx-head';
      const label=document.createElement('strong');
      label.textContent=render===compoundRows?'BTC Long-Compounder · Paper':'BTC Tagesausbruch und Short-Radar · Paper';
      summary.append(label);
      sibling.dataset.riskLabel=label.textContent;
      siblingRows=document.createElement('div');
      siblingRows.className='okx-body';
      sibling.append(summary,siblingRows);
      archivedModels.append(sibling);
      riskCards.push(sibling);
    }
    const head=document.createElement('summary');
    head.className='okx-head';
    const name=document.createElement('strong');
    name.textContent=title;
    const status=document.createElement('small');
    status.textContent='Daten werden geladen …';
    const rows=document.createElement('div');
    rows.className='okx-body';
    head.append(name,status);
    section.append(head,rows);
    const refreshBooks=render===carryRows?mountCarryBookObserver(section):null;

    return async()=>{
      if(refreshBooks)void refreshBooks();
      try{
        const response=await fetch(source+file+'.json?ref=paper-dashboard-data',{
          credentials:'omit',cache:'no-store',headers:{Accept:'application/vnd.github.raw+json'},signal:AbortSignal.timeout(10000)
        });
        const pairedStudy=render===fibConfirmationRows||render===macdTrendRows;
        if((pairedStudy||render===macdRows)&&response.status===404){
          delete section.dataset.openPosition;
          status.textContent='Noch kein Paperbericht';
          status.style.removeProperty('--status-tone');
          rows.replaceChildren();
          return;
        }
        if(!response.ok)throw Error('response');
        const report=await response.json();
        const time=typeof report.asOf==='number'?report.asOf:Date.parse(report.asOf);
        if(!Number.isFinite(time)||time>Date.now()+60000)throw Error('timestamp');
        let label,light;
        if(pairedStudy){
          const phase=render===fibConfirmationRows?report.status:report.phase;
          if(phase==='complete'){
            light='🔴';label='Vergleichszeitraum beendet';
            const belowMinimum=render===fibConfirmationRows
              ? report.summary.candidates<50||report.summary.confirmed<20
              : report.completedIntervals<30;
            if(belowMinimum)label+=' · Stichprobe zu klein';
          }
          else if(phase!=='collecting')throw Error('study phase');
          else if(Date.now()-time>maxMinutes*60000){light='🟡';label='Stand veraltet';}
          else if(time<report.start){light='🟡';label='Wartet auf erste Beobachtung';}
          else{light='🟢';label='Sammelt Vergleichsdaten';}
        }else if(render===macdRows){
          [light,label]=macdStatus(report,Date.now(),maxMinutes);
        }else if(render===daytraderRows){
          const trend=report.marketTrend;
          if(!Number.isSafeInteger(trend?.closedAt)||trend.closedAt<=0||trend.closedAt>time)throw Error('signal timestamp');
          light='🟢';label='Aktiv';
          if(Date.now()-trend.closedAt>maxMinutes*60000){light='🟡';label='Stand veraltet';}
          else if(trend.daytrader?.signal==='unknown'){light='🟡';label='Marktdaten unvollständig';}
        }else if(render===demoRows){
          const [tone,state,detail]=okxStatus(report);
          light={on:'🟢',warn:'🟡',off:'🔴',unknown:'⚪'}[tone]||'⚪';
          label=state==='Aktiv'?detail:state;
        }else{
          label=phases[report.phase];
          if(!label)throw Error('phase');
          light=report.phase==='running'?'🟢':report.phase==='final'?'🔴':'🟡';
          if(report.phase!=='final' && Date.now()-time>maxMinutes*60000){light='🟡';label='Stand veraltet';}
        }
        const swingFocus=rows.contains(document.activeElement)?document.activeElement.closest('.swing-arm')?.dataset.arm:null;
        const focused=rows.contains(document.activeElement)?document.activeElement.closest('.compound-bot')?.dataset.side:null;
        if(render===compoundRows){
          rows.replaceChildren(...compoundRows(report,rows,['Short']));
          siblingRows.replaceChildren(...compoundRows(report,siblingRows,['Long']));
        }else{
          rows.replaceChildren(...render(report,rows));
          if(render===daytraderRows)siblingRows.replaceChildren(...radarArchiveRows(report,siblingRows));
        }
        if(sibling){
          sibling.dataset.openPosition=String(Boolean(render===compoundRows
            ?report.bots?.Long?.position||Object.values(report.longStopComparison?.arms??{}).some(arm=>arm.position)
            :report.dailyChannel?.position||report.marketTrend?.position||
              Object.values(report.marketTrend?.entryComparison??{}).some(arm=>arm?.position)||
              report.shortComparison?.events?.some(event=>event.immediate?.status==='open'||event.retest?.status==='open')||
              Object.values(report.pumpReversal??{}).some(venue=>venue?.events?.some(event=>
                ['direct','retest','twoCloses'].some(arm=>event[arm]?.status==='open')))));
          sibling.dataset.riskAt=String(time);
          sibling.dataset.riskStale=String(Date.now()-time>maxMinutes*60000);
        }
        const openPosition={
          'wallet-paper':Object.keys(report.copy?.positions??{}).length || Object.values(report.confirmation?.decisions??{}).some(d=>d.accepted&&!d.closed),
          'short-radar':report.marketTrend?.daytrader?.position,
          'btc-macd-forward':render===macdRows&&[1,-1].includes(report.comparison?.modeled?.crossover?.openSide),
          'btc-scalp-paper':report.position,
          'btc-compound-paper':report.bots?.Short?.position,
          'fib-swing-paper':Object.values(report.arms??{}).some(arm=>arm.position),
          'okx-filter-demo':Object.values(report.sessions??{}).some(t=>t.demoFilled && t.state!=='closed'),
          'okx-rejection-paper':report.historyFilter?.open || report.control?.open,
          'btc-grid-paper':Object.values(report.accounts??{}).some(account=>account.btc>0),
          'btc-funding-carry':Object.values(report.accounts??{}).some(a=>a.quantity>0)
        }[file];
        section.dataset.openPosition=String(Boolean(openPosition));
        const riskAt=render===macdRows?report.lastObservationAt:render===daytraderRows?report.marketTrend.closedAt:time;
        section.dataset.riskAt=Number.isSafeInteger(riskAt)?String(riskAt):'';
        section.dataset.riskStale=String(!Number.isSafeInteger(riskAt)||Date.now()-riskAt>maxMinutes*60000||
          (render===macdRows&&report.status!=='collecting')||label==='Marktdaten unvollständig');
        if(swingFocus)rows.querySelector('[data-arm="'+swingFocus+'"] > summary')?.focus({preventScroll:true});
        if(focused)rows.querySelector('[data-side="'+focused+'"] > summary')?.focus({preventScroll:true});
        let coverage='';
        if(render===gridRows && Number.isSafeInteger(report.bars)&&report.bars>=0)
          coverage=' · '+report.bars+' ausgewertete 15-min-Kerzen';
        if(render===compoundRows && Number.isSafeInteger(report.cursor)&&Number.isSafeInteger(report.start)){
          const hours=(report.cursor-report.start)/3600000;
          if(Number.isSafeInteger(hours)&&hours>=0)coverage=' · '+hours+' ausgewertete Stundenkerze'+(hours===1?'':'n');
        }
        const close=render===daytraderRows?report.marketTrend.closedAt:render===gridRows?report.lastClose:render===compoundRows&&report.cursor>report.start?report.cursor:null;
        if(Number.isSafeInteger(close))coverage+=' · Kerzenschluss '+localTime.format(close)+' Wien';
        status.style.setProperty('--status-tone',({'🟢':'#8cc8ff','🟡':label.startsWith('Wartet')?'#94a3b8':'#efc477','🔴':'#94a3b8'})[light]||'#94a3b8');
        status.title='Bericht '+localTime.format(time)+' Wien';
        const updated=viennaDay.format(time)===viennaDay.format(Date.now())?clock.format(time):localTime.format(time);
        status.textContent=label+(openPosition?(section.dataset.riskStale==='true'?' · zuletzt offen':' · Position offen'):'')+' · '+updated;
        let result=null,caption='';
        if(render===scalpRows){
          result=number(report.balance)-1000;
          caption='Realisiert';
        }else if(render===macdRows && openPosition){
          const strategy=report.comparison.modeled.crossover;
          result=number(strategy.netPnl);
          caption=(strategy.openSide===1?'Long':'Short')+' · Modell-PnL vor Funding';
        }else if(render===carryRows && openPosition){
          const active=Object.values(report.accounts).filter(a=>a.quantity>0);
          if(active.length===1){
            result=carryValue(active[0].pnl);
            caption='Spot + Short · Modell-PnL';
          }
        }
        if(result!==null){
          const pnl=document.createElement('span');
          const tone=result<0?' paper-loss':result>0?' paper-gain':'';
          pnl.className='okx-summary-result'+tone;
          pnl.textContent=caption+' '+signedMoney.format(result)+' USDT';
          status.append(pnl);
        }
        if(coverage){const audit=document.createElement('small');audit.textContent=coverage.slice(3);rows.append(audit);}
      }catch{
        section.dataset.riskStale='true';
        if(sibling){
          sibling.dataset.riskStale='true';
          siblingRows.textContent='Bericht nicht verfügbar';
        }
        status.style.setProperty('--status-tone','#efc477');
        status.textContent=section.dataset.openPosition==='true'?'Bericht nicht verfügbar · zuletzt Position offen':'Bericht nicht verfügbar';
        rows.replaceChildren();
      }
    };
  });
  archive.before(fibonacci);
  archivedModels.append(research);
  updateRisk();
  let busy=false;
  async function refresh(){
    if(busy||document.hidden||!root.getClientRects().length)return;
    busy=true;
    try{await Promise.all(updates.map(update=>update()));updateRisk();}finally{busy=false;}
  }
  new IntersectionObserver(entries=>{if(entries.some(e=>e.isIntersecting))void refresh();}).observe(root);
  setInterval(refresh,60000);
  return root;
}
