// Display-only controls in the protected laboratory's shadow root.
const search = el('variant-search');
const clearSearch = el('variant-clear');
const comparison = el('variant-comparison');
const closeComparison = el('variant-close');
let selectedVariant = null;
let returnTarget = null;

function matchesVariant(row) {
  return row.variant.toLowerCase().includes(search.value.trim().toLowerCase());
}

function compareButton(cell, variant) {
  if (!variant.trim()) return;
  cell.replaceChildren();
  const button = add(cell, 'button', variant);
  button.type = 'button';
  button.className = 'variant-open';
  button.setAttribute('aria-label', variant + ' über Testphasen vergleichen');
  button.setAttribute('aria-controls', comparison.id);
  button.onclick = () => {
    selectedVariant = variant;
    returnTarget = button;
    showComparison();
    closeComparison.focus();
    comparison.scrollIntoView({block:'nearest'});
  };
  if (selectedVariant === variant) returnTarget = button;
}

function showComparison() {
  const title = el('variant-title');
  const list = el('variant-list');
  clearSearch.hidden = !search.value;
  list.replaceChildren();
  title.textContent = '';
  comparison.hidden = selectedVariant === null;
  if (comparison.hidden) return;
  title.textContent = selectedVariant;
  const matching = rows.filter(row => row.variant === selectedVariant);
  if (!matching.length) {
    add(list, 'p', 'Im aktuellen Bericht nicht mehr enthalten.');
    return;
  }
  const order = ['train','train_stress','desk','desk_stress','quant','quant_stress','holdout','stress','forward'];
  const rank = key => order.includes(key) ? order.indexOf(key) : order.length;
  matching.sort((a,b) => rank(a.phase)-rank(b.phase) || a.phase.localeCompare(b.phase));
  const counts = new Map();
  for (const row of matching) counts.set(row.phase, (counts.get(row.phase) || 0)+1);
  for (const row of matching) {
    const item = add(list,'article','');
    const heading = add(item,'div','');
    add(heading,'h4',phaseName(row.phase));
    const net = add(heading,'span',Number.isFinite(row.net) ? fmt(row.net,2)+' USDT' : '–');
    if (Number.isFinite(row.net)) net.className = row.net>0 ? 'pos' : row.net<0 ? 'neg' : '';
    const metrics = add(item,'dl','');
    for (const [label,value] of [
      ['Trades',fmt(row.trades)],
      ['Drawdown',Number.isFinite(row.drawdown) ? fmt(row.drawdown*100,2)+' %' : '–'],
      ['Ohne besten Trade',Number.isFinite(row.ex_best) ? fmt(row.ex_best,2)+' USDT' : '–']
    ]) {
      const pair = add(metrics,'div','');
      add(pair,'dt',label); add(pair,'dd',value);
    }
    if (counts.get(row.phase)>1) add(item,'small','Mehrere Einträge für diese Phase').className='duplicate';
    add(item,'small','Status · '+(row.status || '–'));
  }
}

function clearComparison() {
  selectedVariant = null;
  returnTarget = null;
  showComparison();
}
closeComparison.onclick = () => {
  const target = returnTarget;
  clearComparison();
  (target?.isConnected ? target : search).focus();
};
search.oninput = () => { clearComparison(); draw(); };
clearSearch.onclick = () => { search.value=''; search.oninput(); search.focus(); };
