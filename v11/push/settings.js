import {appAccess} from '../app-access.js?v=B20-M11-FIX11';
import {enablePush, disablePush} from './subscription.js';

const byId = id => document.getElementById(id);
const login = byId('login');
const password = byId('password');
const controls = byId('controls');
const status = byId('status');
const enable = byId('enable');
const disable = byId('disable');
const ios = /iPad|iPhone|iPod/.test(navigator.userAgent) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
const homeRequired = ios && !navigator.standalone && !matchMedia('(display-mode: standalone)').matches;
const supported = window.isSecureContext && 'Notification' in window && 'PushManager' in window && 'serviceWorker' in navigator;
byId('install').hidden = !homeRequired;

appAccess.subscribe(({status: state}) => {
  const unlocked = state === 'unlocked';
  login.hidden = unlocked;
  controls.hidden = !unlocked;
  enable.disabled = disable.disabled = !supported || homeRequired;
  status.textContent = unlocked && !supported ? 'Dieser Browser unterstützt hier keine Push-Mitteilungen.' : '';
});
login.addEventListener('submit', async event => {
  event.preventDefault();
  const attempt = appAccess.verify(password.value);
  password.value = '';
  const result = await attempt;
  if (result !== 'unlocked') status.textContent = result === 'rejected' ? 'Passwort nicht akzeptiert.' : 'Lesezugang derzeit nicht erreichbar.';
});

const context = {access: appAccess, notifications: window.Notification, workers: navigator.serviceWorker};
async function change(action, success) {
  if (!appAccess.isUnlocked() || enable.disabled) return;
  enable.disabled = disable.disabled = true;
  status.textContent = 'Gerätefreigabe wird geprüft …';
  try {
    await action(context);
    if (appAccess.isUnlocked()) status.textContent = success;
  } catch (error) {
    if (appAccess.isUnlocked()) status.textContent = error.message || 'Die Änderung konnte nicht bestätigt werden.';
  } finally {
    if (appAccess.isUnlocked()) enable.disabled = disable.disabled = false;
  }
}
enable.onclick = () => change(enablePush, 'Meridian hat die Push-Anmeldung für dieses Gerät bestätigt.');
disable.onclick = () => change(disablePush, 'Push ist auf diesem Gerät deaktiviert.');
byId('lock').onclick = () => appAccess.lock();
window.addEventListener('pagehide', () => appAccess.lock());
