// Standalone wallet evidence never contributes to equity, coverage or orders.
export function pionexReadNotice(sync,now){
  const empty={text:'',until:Infinity};
  if(sync?.status!=='ERROR')return empty;
  const labels={spot:'Spot',futures:'Futures',positions:'Positionen',wallet:'Wallet'};
  const date=t=>new Date(t).toLocaleString('de-AT',{timeZone:'Europe/Vienna',dateStyle:'short',timeStyle:'short'})+' Wien';
  const lines=['Pionex · Kontoabgleich unvollständig'];
  const last=Date.parse(sync.lastSuccessAt);
  if(Number.isFinite(last)&&last<=now)lines.push('Letzter erfolgreicher Kontoabgleich '+date(last));
  const reads=sync.readStatus;
  if(reads){
    for(const [key,name] of Object.entries(labels)){
      const code=reads[key];
      const label=code==='OK'?'Antwort erhalten':code==='pionex_read_api_APIKEY_EXPIRED'?'Schlüssel abgelaufen':'nicht bestätigt';
      lines.push(name+' – '+label);
    }
  }else if(/^pionex_read_api_APIKEY_EXPIRED(?:$|:)/.test(sync.error))lines.push('API-Schlüssel als abgelaufen gemeldet');
  const w=sync.walletObservation,t=Date.parse(w?.observedAt),until=t+900000;
  if(reads?.wallet==='OK'&&t<=now&&now<until&&Number.isFinite(w.totalInUsdt)&&w.totalInUsdt>=0){
    lines.push('Einzelabruf der Wallet vom '+date(t)+' · '+w.totalInUsdt.toLocaleString('de-AT',{minimumFractionDigits:2,maximumFractionDigits:2})+' USDT · außerhalb der Gesamtsumme. Risiko ungeprüft.');
    return {text:lines.join(' · '),until};
  }
  return {...empty,text:lines.join(' · ')};
}
