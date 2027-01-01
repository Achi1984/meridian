import {createHash} from 'node:crypto';

const MAX_AGE=15*60_000, MAX_GAP=45*60_000, MAX_POSITIONS=1000;
const hash=value=>createHash('sha256').update(value).digest('hex');

export function snapshotPositions(snapshot,now){
  if(snapshot?.source!=='PIONEX_READ_API'||snapshot.readOnly!==true||
     snapshot.futuresPositionsComplete!==true||!Array.isArray(snapshot.futuresPositions)||
     snapshot.futuresPositions.length>MAX_POSITIONS)return null;
  const observed=Date.parse(snapshot.positionsObservedAt);
  if(!Number.isFinite(observed)||observed>now||now-observed>MAX_AGE)return null;
  const keys=new Set(),seen=new Set();
  for(const row of snapshot.futuresPositions){
    if(row?.source!=='PIONEX_FUTURES_READ_API'||typeof row.positionId!=='string'||
       !row.positionId.trim()||row.positionId.length>256||!['LONG','SHORT'].includes(row.side)||
       !Number.isFinite(row.netSize))return null;
    const id=hash(row.positionId+'\0'+row.side);
    if(seen.has(id))return null;
    seen.add(id);
    if(row.netSize!==0)keys.add(id);
  }
  return {at:observed,keys:[...keys].sort()};
}

export function positionPlan(previous,snapshot,now=Date.now()){
  const current=snapshotPositions(snapshot,now);
  if(!current||current.at<=(previous?.at??0))return {baseline:previous,events:[]};
  if(!previous||!Array.isArray(previous.keys)||current.at-previous.at>MAX_GAP)
    return {baseline:current,events:[]}; // initial or gap rebaseline, no fabricated position transitions
  const p=new Set(previous.keys),c=new Set(current.keys);
  const opened=current.keys.some(key=>!p.has(key)),closed=previous.keys.some(key=>!c.has(key));
  const events=[];
  if(opened)events.push({id:'position-open:'+current.at,category:'position',
    title:'Meridian · Neue Position erkannt',body:'Eine neue Futures-Position wurde beobachtet. Details in Meridian prüfen.',at:current.at});
  if(closed)events.push({id:'position-close:'+current.at,category:'position',
    title:'Meridian · Position nicht mehr offen',body:'Eine bisher offene Futures-Position wird nicht mehr als offen gemeldet. Details in Meridian prüfen.',at:current.at});
  return {baseline:current,events};
}
