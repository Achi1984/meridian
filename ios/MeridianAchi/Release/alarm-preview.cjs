'use strict'
// Offline reference reducer for a future server. No I/O, timers, credentials or sender.
// One state per isolated account. Only normalized risk facts, never account IDs.
function assess(previous, event, now) {
  const result = (status,state=previous,preview=null) => ({status,state,preview,send:false})
  const safe = n => Number.isSafeInteger(n) && n>=0
  if(!safe(now) || !event || event.kind !== 'private-risk' ||
     Object.keys(event).some(k=>!['kind','at','complete','critical','overlap'].includes(k)) ||
     !safe(event.at) || event.at>now || now-event.at>=1800000 ||
     typeof event.complete!=='boolean' || !safe(event.critical) || !safe(event.overlap))
    return result('unknown')
  const {at,complete,critical,overlap}=event
  if(previous && at<=previous.at){
    if(at===previous.at && complete===previous.complete &&
       critical===previous.critical && overlap===previous.overlap) return result('repeat')
    return result('conflict')
  }
  const lastCritical=previous?.heldCritical??0, lastOverlap=previous?.heldOverlap??0
  const state={at,complete,critical,overlap,
    heldCritical:complete?critical:Math.max(lastCritical,critical),
    heldOverlap:complete?overlap:Math.max(lastOverlap,overlap)}
  if(critical>lastCritical || overlap>lastOverlap)
    return result('review',state,{title:'Meridian',body:'Bitte die Risikoübersicht prüfen.'})
  return result(!complete?'unknown':critical||overlap?'active':'clear',state)
}
module.exports={assess}
