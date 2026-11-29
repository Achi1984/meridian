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

// Retain unavailable IDs during partial reads. A complete list retires closed IDs.
export function syncMultiConfirmations(state,snapshot){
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
