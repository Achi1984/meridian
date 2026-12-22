// Confirmations belong to an individual Multi order within the private account state.
function uniqueMultiRows(account){
  const rows=new Map();
  const entries=account?.wallet?.botEntries;
  for(const row of Array.isArray(entries)?entries:[]){
    if(row?.buOrderType!=='futures_lite'||typeof row.buOrderId!=='string'||!row.buOrderId)continue;
    rows.set(row.buOrderId,rows.has(row.buOrderId)?null:row);
  }
  return rows;
}

function compatible(row,note){
  return (!row.positionSide||row.positionSide===note.side)&&(!row.leverage||row.leverage===note.leverage);
}

export function carryMultiConfirmations(previous,next){
  const before=uniqueMultiRows(previous);
  for(const [id,row] of uniqueMultiRows(next)){
    const prior=before.get(id);
    if(!row||!prior?.manualTerms||prior.investmentToken!==row.investmentToken||prior.cateType!==row.cateType)continue;
    if(compatible(row,prior.manualTerms)){
      row.manualTerms={...prior.manualTerms};
      if(row.termsConflict||row.liteConflict||row.manualTerms.reference?.investment!==row.investmentAmount||
         (Number.isFinite(prior.dynamicMargin)&&prior.dynamicMargin!==row.dynamicMargin))delete row.manualTerms.reference;
    }
  }
}

// Model-only inference from synchronized native-coin PnL and the wallet USD price.
function sample(account,row){
  const coin=row?.investmentToken;
  if(!coin||account?.walletStatus!=='OK'||row.cateType!=='inverse'||
     (row.profitToken&&row.profitToken!==coin)||!Number.isFinite(row.profit)||
     !Number.isFinite(row.investmentAmount)||row.investmentAmount<=0)return null;
  const price=account.wallet.prices?.[coin]?.priceInUsd,time=Date.parse(account.updatedAt);
  if(!Number.isFinite(price)||price<=0||!Number.isFinite(time))return null;
  return {time,price,profit:row.profit};
}

function estimateFromSamples(points){
  if(points.length<4)return null;
  const slopes=[];
  let up=false,down=false;
  for(let i=1;i<points.length;i++){
    const a=points[i-1],b=points[i],move=b.price/a.price-1;
    if(Math.abs(move)<0.0008)continue;
    const slope=(b.profit-a.profit)/(1/a.price-1/b.price);
    if(!Number.isFinite(slope)||slope===0)return null;
    slopes.push(slope);
    if(move>0)up=true;else down=true;
  }
  if(slopes.length<3||!up||!down)return null;
  slopes.sort((a,b)=>a-b);
  const typical=slopes[Math.floor(slopes.length/2)];
  if(slopes.some(x=>Math.abs(x/typical-1)>0.25))return null;
  // Detect funding, fees or a position change even on a near-flat price interval.
  for(let i=1;i<points.length;i++){
    const a=points[i-1],b=points[i],expected=typical*(1/a.price-1/b.price);
    if(Math.abs((b.profit-a.profit)-expected)>Math.max(Math.abs(expected)*0.25,Math.abs(typical/a.price)*0.00025))return null;
  }
  return typical;
}

function observeDirections(previous,next){
  const priorRows=uniqueMultiRows(previous);
  for(const [id,row] of uniqueMultiRows(next)){
    const current=sample(next,row);
    if(!current)continue;
    const prior=priorRows.get(id),last=sample(previous,prior);
    let points=[];
    if(last&&prior.investmentToken===row.investmentToken&&prior.investmentAmount===row.investmentAmount&&
       current.time>last.time&&current.time-last.time<=900000){
      points=prior.directionSamples?.at(-1)?.time===last.time?prior.directionSamples.slice(-7):[last];
    }
    points.push(current);
    row.directionSamples=points;
    const exposure=estimateFromSamples(points);
    row.estimatedSide=exposure==null?null:exposure>0?'LONG':'SHORT';
  }
}

// Scenario only. No maintenance tier, funding forecast or exchange liquidation
// boundary. Preserve independent, ordered observations across gateway restarts.
function inverseStress(snapshot,row,prior,at,reset){
  const current=sample(snapshot,row);
  const sources=[row.liteRisk,row.liteNested,row.liteOrder?.fields,row.liteOrder?.nested,row.liteAccount].filter(Boolean);
  const detail=snapshot.walletBotProbe?.details?.find(d=>d.wallet?.buOrderId===row.buOrderId)?.detail;
  if(detail)sources.push(detail,detail.buOrderData??{});
  if(sources.some(r=>(r.profitToken!=null&&r.profitToken!==row.investmentToken)||
      (r.status!=null&&String(r.status).toLowerCase()!=='running')||
      (r.buOrderId!=null&&r.buOrderId!==row.buOrderId)||
      (r.buOrderType!=null&&r.buOrderType!=='futures_lite'))||
      new Set(sources.map(r=>r.positionId).filter(Boolean)).size>1)return {points:[],result:null};
  // The BTC COIN-M app presents PnL in BTC. A missing wallet unit is
  // a scenario assumption only. Never override an explicit different token.
  const assumed=row.profitToken==null&&row.investmentToken==='BTC';
  if(!current||reset||(!assumed&&row.profitToken!==row.investmentToken)||
     Math.abs(current.time-at)>60000)return {points:[],result:null};
  const points=(prior?.points??[]).filter(p=>at-p.time<=3600000&&p.assumed===assumed);
  if(at-points.at(-1)?.time>900000)points.length=0;
  if(!points.length||at-points.at(-1).time>=60000)points.push({...current,time:at,assumed});
  else return {points,result:null};
  if(points.length>12)points.shift();
  const exposure=estimateFromSamples(points);
  if(!exposure)return {points,result:null};
  if(assumed){
    const ratio=Math.abs(exposure)/current.price/row.investmentAmount;
    if(!Number.isFinite(ratio)||ratio<0.1||ratio>25||Math.abs(current.profit)>row.investmentAmount*2)
      return {points,result:null};
  }
  const side=exposure>0?'LONG':'SHORT';
  if([row.positionSide,row.manualTerms?.side,...sources.flatMap(r=>[r.positionSide,r.positionDirection])]
    .some(s=>s&&String(s).toUpperCase()!==side))return {points:[],result:null};
  const equity=row.investmentAmount+current.profit;
  // Inverse PnL = signed notional * (1/P - 1/P_shock).
  const loss=Math.abs(exposure)/current.price/(side==='LONG'?9:11);
  if(!Number.isFinite(equity)||!Number.isFinite(loss)||loss<=0)return {points,result:null};
  return {points,result:equity<=loss};
}

// Private per-order samples. Wallet investment can change for reasons other
// than margin. Neither amount substitutes for an exchange liquidation price.
function trackLite(state,snapshot,report,rows){
  const at=snapshot.walletObservedAt, checked=Date.parse(report?.checkedAt);
  const old=state.pionexLiteSamples;
  if(!report || snapshot.walletStatus!=='OK'||snapshot.wallet?.botPaginationComplete!==true||
     snapshot.wallet.botScopeCategoriesVerified!==true||!Array.isArray(snapshot.wallet.botEntries)||
     snapshot.walletBotRisk?.supportedScope?.identityComplete!==true||
     !Number.isSafeInteger(at)||!(at<=checked && checked-at<900000)||at<=old?.at)return;
  const before=new Map((old?.rows??[]).map(r=>[r.id,r]));
  const samples=[],summary={tracked:0,explicit:0,changed:0};
  const stress={at,tested:[],warnings:[],reset:[],assumed:[]};
  let event=null;
  for(const [id,row] of rows){
    if(!row||!row.cateType||!row.investmentToken||row.liteConflict||row.termsConflict||
       !/^[A-Z0-9]{1,16}$/.test(row.investmentToken))continue;
    const token=row.investmentToken,category=row.cateType;
    const previous=before.get(id);
    const prior=previous?.token===token && previous.category===category?previous:null;
    const amount=Number.isFinite(row.investmentAmount)&&row.investmentAmount>=0?row.investmentAmount:null;
    const margin=Number.isFinite(row.dynamicMargin)&&row.dynamicMargin>=0?row.dynamicMargin:null;
    const changed=margin!=null&&prior?.margin!=null&&margin!==prior.margin;
    const invested=amount!=null&&prior?.amount!=null&&amount!==prior.amount;
    if(amount!=null||margin!=null)summary.tracked++;
    if(margin!=null)summary.explicit++;
    let change=prior?.change;
    if(changed||invested){
      change={at,kind:changed?'margin':'investment'};
      summary.changed++;
      if(row.manualTerms)delete row.manualTerms.reference;
      delete row.estimatedSide;
      delete row.directionSamples;
    }
    if(!change||checked-change.at>=900000||report.assessedKeys?.includes('bot:'+id)||
       report.assessedKeys?.includes('linkedLite:'+id))change=null;
    if(change&&(!event||change.at>event.at||change.at===event.at&&change.kind==='margin'))event=change;
    const covered=report.assessedKeys?.includes('bot:'+id)||report.assessedKeys?.includes('linkedLite:'+id);
    const {points,result}=inverseStress(snapshot,row,prior,at,changed||invested||covered||
      prior!=null&&margin!==(prior.margin??null));
    if(covered||invested||changed)stress.reset.push(id);
    if(!covered){
      if(points.length&&row.profitToken==null)stress.assumed.push(id);
      if(result!=null)stress.tested.push(id);
      if(result===true)stress.warnings.push(id);
    }
    samples.push({id,token,category,points,amount:amount??prior?.amount??null,margin:margin??prior?.margin??null,
      lastChangedAt:changed||invested?at:prior?.lastChangedAt??null,change});
  }
  state.pionexLiteSamples={at,rows:samples};
  if(rows.size&&report.coverageComplete===false){
    report.liteStress=stress;
    summary.nativeUnits=samples.filter(s=>rows.get(s.id).profitToken===s.token).length;
    summary.assumedUnits=stress.assumed.length;
    summary.stressTested=stress.tested.length;
    summary.stressWarnings=stress.warnings.length;
    summary.stressSamples=Math.max(0,...samples.map(s=>s.points.length));
  }
  report.liteTracking=summary;
  if(event)report.liteChange=event;
}

// Retain unavailable IDs during partial reads. A complete list retires closed IDs.
export function syncMultiConfirmations(state,snapshot,report){
  observeDirections(state.pionexAccount,snapshot);
  const saved=new Map((Array.isArray(state.pionexMultiNotes)?state.pionexMultiNotes:[]).map(row=>[row.buOrderId,row]));
  for(const [id,row] of uniqueMultiRows(state.pionexAccount)){
    if(row?.manualTerms)saved.set(id,row);
  }
  carryMultiConfirmations({wallet:{botEntries:[...saved.values()]}},snapshot);
  const complete=snapshot.walletStatus==='OK'&&Array.isArray(snapshot.wallet?.botEntries)&&
    snapshot.wallet.botPaginationComplete===true&&snapshot.wallet.botScopeCategoriesVerified===true;
  trackLite(state,snapshot,report,uniqueMultiRows(snapshot));
  if(complete)saved.clear();
  for(const [id,row] of uniqueMultiRows(snapshot)){
    if(row?.manualTerms)saved.set(id,row);
    else saved.delete(id);
  }
  state.pionexMultiNotes=[...saved.values()].map(({buOrderId,buOrderType,investmentToken,cateType,manualTerms})=>
    ({buOrderId,buOrderType,investmentToken,cateType,manualTerms}));
}

export function confirmMultiTerms(current,body,time=Date.now()){
  const account=current?.pionexAccount;
  const entries=body?.entries;
  if(!Array.isArray(entries)||!entries.length||entries.length>100)return {status:400,error:'invalid_entries'};
  const age=time-Date.parse(account?.updatedAt);
  if(current?.pionexAccountSync?.status!=='OK'||account?.walletStatus!=='OK'||!Number.isFinite(age)||age<0||age>900000||
     !Number.isFinite(Date.parse(body.snapshotAt))||Date.parse(body.snapshotAt)>Date.parse(account.updatedAt)||time-Date.parse(body.snapshotAt)>900000||
     !Number.isSafeInteger(current.privateRevision))return {status:409,error:'snapshot_changed'};
  const rows=uniqueMultiRows(account),seen=new Set(),updates=[];
  for(const entry of entries){
    if(!entry||!['LONG','SHORT'].includes(entry.side)||!Number.isFinite(entry.leverage)||entry.leverage<=0||
       typeof entry.id!=='string'||seen.has(entry.id))return {status:400,error:'invalid_terms'};
    seen.add(entry.id);
    const row=rows.get(entry.id);
    if(!row||row.investmentToken!==entry.coin||(row.manualTerms?.confirmedAt??null)!==entry.previous||!compatible(row,entry))return {status:409,error:'position_changed'};
    const note={side:entry.side,leverage:entry.leverage,confirmedAt:new Date(time).toISOString()};
    if(entry.reference!=null){
      const {price,investment,observedAt}=entry.reference;
      const lastChange=current.pionexLiteSamples?.rows?.find(r=>r.id===entry.id)?.lastChangedAt;
      if(row.termsConflict||row.liteConflict||observedAt<lastChange||Date.parse(body.snapshotAt)<lastChange||
         row.cateType!=='inverse'||!Number.isFinite(price)||price<=0||!Number.isFinite(investment)||
         investment<=0||investment!==row.investmentAmount||!Number.isSafeInteger(observedAt)||
         observedAt>time||time-observedAt>=3600000||account.wallet.botPaginationComplete!==true||
         account.wallet.botScopeCategoriesVerified!==true)return {status:409,error:'reference_changed'};
      note.reference={price,investment,observedAt};
    }
    updates.push([row,note]);
  }
  for(const [row,note] of updates)row.manualTerms=note;
  if(Array.isArray(current.pionexLiquidationMonitor?.references))
    current.pionexLiquidationMonitor.references=current.pionexLiquidationMonitor.references.filter(r=>!seen.has(r.id));
  current.privateRevision++;
  current.privateUpdatedAt=new Date(time).toISOString();
  current.privateUpdateSource='pionex_multi_confirmation';
  return {status:200,ok:true,count:updates.length};
}

// Separate, time-limited comparison. Never contributes to exchange coverage.
export function compareMultiReferences(snapshot,report,marks){
  const at=Date.parse(report?.checkedAt);
  const rows=[];
  if(!Number.isFinite(at)||snapshot?.walletStatus!=='OK'||snapshot.wallet?.botPaginationComplete!==true||
     snapshot.wallet.botScopeCategoriesVerified!==true||snapshot.walletBotRisk?.supportedScope?.identityComplete!==true||
     !(snapshot.walletObservedAt<=at && at-snapshot.walletObservedAt<900000))return rows;
  for(const [id,row] of uniqueMultiRows(snapshot)){
    const note=row?.manualTerms,ref=note?.reference;
    if(!ref||row.termsConflict||report.assessedKeys?.includes('linkedLite:'+id)||row.liteConflict||row.cateType!=='inverse'||!compatible(row,note)||
       row.investmentAmount!==ref.investment||!Number.isFinite(ref.price)||ref.price<=0||
       !(ref.observedAt<=at && at<ref.observedAt+3600000)||
       !['LONG','SHORT'].includes(note.side)||!/^[A-Z0-9]{1,16}$/.test(row.investmentToken)||
       report.assessedKeys?.includes('bot:'+id)||report.liteCoverage?.checked===report.liteCoverage?.total)continue;
    const symbol=row.investmentToken+'_USDT_PERP';
    const markPrice=marks?.get(symbol);
    const valid=Number.isFinite(markPrice)&&markPrice>0;
    const distancePct=valid?Number(((note.side==='LONG'?1:-1)*(markPrice-ref.price)/markPrice*100).toPrecision(14)):null;
    rows.push({kind:'reference',id,confirmedAt:note.confirmedAt,symbol,direction:note.side,markPrice:valid?markPrice:null,
      referencePrice:ref.price,expiresAt:ref.observedAt+3600000,distancePct:Number.isFinite(distancePct)?distancePct:null});
  }
  return rows;
}
