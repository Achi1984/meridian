import {pionexReadGet} from './pionex-read-client.js';

// A submitted whole-position CLOSE is evidence of a trigger, never of execution.
// Only the account snapshot receives the redacted projection. No order IDs leave here.
export async function readPositionStops(rows,positionTime,{apiKey,apiSecret,fetchImpl,now=Date.now}={}){
  try{
    const start=now();
    if(!Number.isSafeInteger(positionTime)||Math.abs(positionTime-start)>30000)return 'NO_FRESH_POSITION_TIME';
    const reply=await pionexReadGet('/uapi/v1/trade/allTriggers',
      {state:'SUBMITTED',triggerFunction:'POSITION',limit:500},
      {apiKey,apiSecret,fetchImpl,now,timeoutMs:3000});
    const end=now(),at=reply.timestamp,orders=reply.data?.triggers;
    if(!Number.isSafeInteger(at)||at<start-12000||at>end||positionTime>end||
       end-Math.min(positionTime,at)>30000)return 'STALE';
    if(!Array.isArray(orders)||orders.length>500||
       ![undefined,null,''].includes(reply.data.nextPageCursor))return 'INCOMPLETE';
    const ids=new Set();
    for(const o of orders){
      if(o?.state!=='SUBMITTED'||o.triggerFunction!=='POSITION'||o.orderId!=null||
         typeof o.triggerId!=='string'||!o.triggerId.trim()||ids.has(o.triggerId)||
         typeof o.triggerPositionId!=='string'||!o.triggerPositionId.trim()||
         !['GREATER_EQUAL','LESS_EQUAL'].includes(o.triggerType))return 'INCOMPLETE';
      ids.add(o.triggerId);
    }
    if(!rows.length)return orders.length?'TRIGGERS_WITHOUT_POSITION':'NO_ACTIVE_TRIGGERS';
    const matches=[];
    for(const r of rows){
      const short=r.side==='SHORT';
      if(r.source!=='PIONEX_FUTURES_READ_API'||(!short&&r.side!=='LONG')||
         !Number.isFinite(r.netSize)||!r.netSize||!(r.avgPrice>0)||!(r.markPrice>0)||
         rows.filter(x=>x.positionId===r.positionId||(x.symbol===r.symbol&&x.side===r.side)).length!==1)continue;
      const candidates=orders.filter(o=>o.triggerPositionId===r.positionId&&
        o.triggerType===(short?'GREATER_EQUAL':'LESS_EQUAL'));
      if(candidates.length!==1)continue;
      const [o]=candidates;
      if(o.symbol!==r.symbol||o.side!==(short?'BUY':'SELL')||
         (o.positionSide&&o.positionSide!==r.positionSide)||o.type!=='CLOSE'||
         ![undefined,''].includes(o.size)||![undefined,''].includes(o.amount)||
         !['MARKPRICE','LASTPRICE'].includes(o.triggerPriceType)||
         typeof o.triggerPrice!=='string'||!/^\d+(?:\.\d+)?$/.test(o.triggerPrice))continue;
      const stop=Number(o.triggerPrice);
      if(!Number.isFinite(stop)||stop<=0||
         (o.triggerPriceType==='MARKPRICE'&&(short?stop<=r.markPrice:stop>=r.markPrice)))continue;
      matches.push([r,{source:'PIONEX_POSITION_CLOSE_V1',symbol:r.symbol,side:r.side,
        stop,basis:o.triggerPriceType,observed:Math.min(positionTime,at)}]);
    }
    for(const [row,evidence] of matches)row.stopEvidence=evidence;
    return matches.length?'MATCHED':'NO_MATCH';
  }catch{return 'UNAVAILABLE'}
}
