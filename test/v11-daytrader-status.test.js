import {test} from 'node:test';
import assert from 'node:assert/strict';
import {daytraderStatus} from '../v11/paper-status.js';

const now = Date.UTC(2026, 11, 3, 20);
function status(bot, panel, age = 0) {
  return daytraderStatus({closedAt: now - age, daytrader: bot, panel}, now);
}

test('neutral bar reports observed BTC movement, turnover and confirmation breadth for the same side', () => {
  const coins = ['ETH','SOL','XRP','DOGE','ADA','AVAX','LINK'];
  const panel = Object.fromEntries(coins.map((coin, i) => [coin, {buying:i === 0, selling:i > 4}]));
  panel.BTC = {changePct:-0.96, volumeMultiple:0.83};
  const neutral = {signal:'neutral', quoteStatus:'unavailable'};
  assert.deepEqual(status(neutral, panel), ['on','Wartet auf Signal',
    'BTC 1h -0,96 % (ab −1,5 %) · Volumen 0,83× (ab 1,5×) · Short 2/7 Altcoins (ab 4)', now]);
  panel.BTC.changePct = 1.32;
  assert.match(status(neutral, panel)[2], /Long 1\/7 Altcoins/);
  delete panel.SOL;
  assert.doesNotMatch(status(neutral, panel)[2], /Altcoins/);
});

test('open positions and pending quote checks take precedence over a fresh entry signal', () => {
  const open = {position:{side:'long'}, signal:'neutral', quoteStatus:'available'};
  assert.deepEqual(status(open).slice(0,3), ['on','Aktiv','Longposition offen']);
  assert.deepEqual(status({...open, signal:'unknown'}).slice(0,3), ['warn','Marktdaten fehlen','Longposition offen']);
  assert.match(status({...open, quoteStatus:'unavailable'})[2], /Longposition offen.*Ausstiegsprüfung/);
  assert.deepEqual(status({signal:'short', quoteStatus:'unavailable'}).slice(0,2), ['warn','Kurs fehlt']);
  assert.match(status({signal:'short', entered:true, quoteStatus:'unavailable'})[2], /bereits gehandelt/);
  assert.equal(status({signal:'unknown'})[0], 'warn');
  assert.equal(status(open, null, 46*60000)[1], 'Stand veraltet');
  assert.equal(status(open, null, -2*60000)[0], 'unknown');
});
