const journal = 'https://raw.githubusercontent.com/Achi1984/meridian/paper-dashboard-data/top100-runner-breadth.json';
const variants = [
  ['original', 'Original'],
  ['noUsdPegs', 'Ohne USD-Stablecoins'],
  ['noUsdPegsAndBreadth', 'Ohne USD-Stablecoins + Marktbreite']
];
const formatter = new Intl.NumberFormat('de-AT', {minimumFractionDigits:2, maximumFractionDigits:2});
const time = new Intl.DateTimeFormat('de-AT', {timeZone:'Europe/Vienna', day:'2-digit',
  month:'2-digit', hour:'2-digit', minute:'2-digit'});
const amount = value => typeof value === 'string' && /^-?\d+(\.\d+)?$/.test(value) && Number.isFinite(Number(value))
  ? formatter.format(Number(value))+' USDT' : 'unbekannt';
const count = n => Number.isSafeInteger(n) && n >= 0 ? n : 'unbekannt';

export function mountTop100Comparison(section, add, fetchImpl, now) {
  const panel = add(section, 'details', '');
  panel.id = 'top100-paper-comparison';
  add(panel, 'summary', 'Top 100 · Drei Paperkonten');
  const status = add(panel, 'p', '');
  status.setAttribute('role','status');
  const list = add(panel, 'div', '');
  const link = add(panel, 'a', 'Paperjournal auf GitHub');
  link.href = 'https://github.com/Achi1984/meridian/blob/paper-dashboard-data/top100-runner-breadth.json';
  let busy = false;
  async function refresh(){
    if (!section.open || !panel.open || busy) return;
    busy = true;
    try {
      status.textContent = 'Konten werden geladen …';
      const response = await fetchImpl(journal, {cache:'no-store', credentials:'omit', signal:AbortSignal.timeout(10000)});
      if (!response.ok) throw Error();
      const data = await response.json();
      if (!Number.isSafeInteger(data.asOf) || data.asOf <= 0 || data.asOf > now()+60000 ||
          !variants.every(([id]) => data.summary?.[id] && typeof data.summary[id].complete === 'boolean')) throw Error();
      list.replaceChildren();
      for (const [id,label] of variants) {
        const a = data.summary[id];
        const row = add(list,'section','');
        add(row,'h4',label);
        add(row,'p','Kontowert '+amount(a.complete ? a.liquidationEquityUSDT : null)+' · Netto '+amount(a.complete ? a.netUSDT : null));
        add(row,'p',count(a.open)+' offen · '+count(a.closed)+' abgeschlossen');
        add(row,'small','Größter beobachteter Rückgang '+amount(a.observedMaxDrawdownUSDT)+
          ' · Netto ohne besten Coin '+amount(a.complete ? a.netExBestAssetUSDT : null));
        if (!a.complete) add(row,'p','Bewertung unvollständig');
      }
      status.textContent = 'Stand '+time.format(data.asOf)+' Wien'+(now()-data.asOf > 1800000 ? ' · veraltet' : '');
    } catch {
      list.replaceChildren();
      status.textContent = 'Paperjournal derzeit nicht verfügbar.';
    } finally { busy = false; }
  }
  panel.addEventListener('toggle', refresh);
  return refresh;
}
