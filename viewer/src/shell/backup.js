// The player's saves, progress and settings as one file: to keep, or to carry between the browser, a phone and the app (each keeps
// its own, in localStorage).
import { KEYS, isBackup, snapshot, write } from '../saves.js';

export const backupText = () => JSON.stringify(snapshot());

// resolves false when it was called off; the app (android/) asks where to with the phone's own dialog
export async function saveBackup() {
  const d = new Date(), two = n => String(n).padStart(2, '0');
  const name = `rezelos-kayitlar-${d.getFullYear()}-${two(d.getMonth() + 1)}-${two(d.getDate())}.json`;
  const text = backupText();
  if (window.RezelosApp) {
    const done = new Promise(r => { window.rezelosSaved = r; });
    window.RezelosApp.saveFile(name, text);
    return done;
  }
  const url = URL.createObjectURL(new Blob([text], { type: 'application/json' }));
  const a = Object.assign(document.createElement('a'), { href: url, download: name });
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 60000);
  return true;
}

// the content of a backup the player picks; null when it is not one. Never resolves when the picker is closed without a file.
export function pickBackup() {
  return new Promise(resolve => {
    const input = Object.assign(document.createElement('input'), { type: 'file' });      // (no `accept`: phones grey the file out)
    input.style.display = 'none';
    document.body.appendChild(input);
    input.addEventListener('cancel', () => input.remove());
    input.addEventListener('change', async () => {
      const file = input.files?.[0];
      input.remove();
      if (!file) return;
      try {
        const v = file.size < 20e6 ? JSON.parse(await file.text()) : null;
        resolve(isBackup(v) ? v : null);
      } catch { resolve(null); }
    });
    input.click();
  });
}

// put in the place of what is here; the page starts again with it
export function restoreBackup(v) {
  const before = Object.values(KEYS).map(key => [key, localStorage.getItem(key)]);
  if (!Object.entries(KEYS).every(([k, key]) => write(key, v[k]))) {          // no room: all as it was
    for (const [key, old] of before) { if (old == null) localStorage.removeItem(key); else localStorage.setItem(key, old); }
    return false;
  }
  location.reload();
  return true;
}
