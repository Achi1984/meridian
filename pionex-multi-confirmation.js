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
    if(compatible(row,prior.manualTerms))row.manualTerms=prior.manualTerms;
  }
}

// Display-only inference from synchronized native-coin PnL and the wallet USD price.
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
  return typical>0?'LONG':'SHORT';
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
    row.estimatedSide=estimateFromSamples(points);
  }
}

// Retain unavailable IDs during partial reads. A complete list retires closed IDs.
export function syncMultiConfirmations(state,snapshot){
  observeDirections(state.pionexAccount,snapshot);
  const saved=new Map((Array.isArray(state.pionexMultiNotes)?state.pionexMultiNotes:[]).map(row=>[row.buOrderId,row]));
  for(const [id,row] of uniqueMultiRows(state.pionexAccount)){
    if(row?.manualTerms)saved.set(id,row);
  }
  carryMultiConfirmations({wallet:{botEntries:[...saved.values()]}},snapshot);
  const complete=snapshot.walletStatus==='OK'&&Array.isArray(snapshot.wallet?.botEntries)&&
    snapshot.wallet.botPaginationComplete===true&&snapshot.wallet.botScopeCategoriesVerified===true;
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
    updates.push([row,{side:entry.side,leverage:entry.leverage,confirmedAt:new Date(time).toISOString()}]);
  }
  for(const [row,note] of updates)row.manualTerms=note;
  current.privateRevision++;
  current.privateUpdatedAt=new Date(time).toISOString();
  current.privateUpdateSource='pionex_multi_confirmation';
  return {status:200,ok:true,count:updates.length};
}
