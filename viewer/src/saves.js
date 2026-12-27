// The player's saves, progress and settings. The browser keeps them (localStorage: at hand at once, also with no server that
// can write), and on a computer the game's own server (serve.ps1, serve.mjs) keeps the same in a file, Documents\Rezelos\
// kayitlar.json: so they outlive cleared browser data and are the same in every browser and in a newly unpacked version.
//
// Each side carries the time it was last changed (stamp); `synced` is the one both had last. Changed on one side only: that
// one is taken. On both (two browsers played by turns, saves from before there was a file): put together, slot by slot.
export const KEYS = { saves: 'rezelos.saves', progress: 'rezelos.progress', settings: 'rezelos.settings' };
export const MARK = 'rezelos-kayit';
const STAMP = 'rezelos.stamp', SYNCED = 'rezelos.synced', PATH = '/kayit';
const HEADERS = { 'X-Rezelos': '1' };      // what another site's page cannot send here unasked
const WAIT_MS = 800;

let folder = null, seen = 0, timer = null, busy = false, again = false, merged = null;
export const saveFolder = () => folder;                 // null: only the browser keeps them
export const onMerged = fn => { merged = fn; };         // the other window's saves, put into the ones the page holds

const plain = v => v && typeof v === 'object' && !Array.isArray(v);
export const isBackup = v => plain(v) && v.type === MARK && Object.keys(KEYS).every(k => plain(v[k]));

const read = key => { try { const v = JSON.parse(localStorage.getItem(key)); return plain(v) ? v : {}; } catch { return {}; } };
export function snapshot() {
  const d = { type: MARK, version: 1, time: new Date().toISOString(), stamp: +localStorage.getItem(STAMP) || 0 };
  for (const [k, key] of Object.entries(KEYS)) d[k] = read(key);
  return d;
}

// false when the browser has no room (or keeps nothing)
export function write(key, value) {
  try {
    localStorage.setItem(key, JSON.stringify(value));
    localStorage.setItem(STAMP, Math.max(Date.now(), (+localStorage.getItem(STAMP) || 0) + 1));
  } catch { return false; }
  soon();
  return true;
}

function take(d) {
  for (const [k, key] of Object.entries(KEYS)) localStorage.setItem(key, JSON.stringify(d[k]));
  localStorage.setItem(STAMP, d.stamp);
}

const played = d => Object.keys(d.saves).length > 0 || Object.keys(d.progress.cleared || {}).length > 0 || Object.keys(d.progress.scenes || {}).length > 0;

function merge(a, b) {
  const [old, now] = a.stamp <= b.stamp ? [a, b] : [b, a];
  const saves = { ...old.saves };
  for (const [k, s] of Object.entries(now.saves)) if (!saves[k] || (s?.time || 0) >= (saves[k].time || 0)) saves[k] = s;
  const progress = { ...old.progress, ...now.progress };
  for (const k of ['cleared', 'keys', 'seen']) progress[k] = { ...old.progress[k], ...now.progress[k] };
  for (const k of ['routes', 'scenes']) {
    progress[k] = { ...old.progress[k] };
    for (const [id, list] of Object.entries(now.progress[k] || {})) progress[k][id] = [...new Set([...(progress[k][id] || []), ...list])];
  }
  const settings = Object.keys(now.settings).length ? now.settings : old.settings;
  return { ...now, saves, progress, settings, stamp: Math.max(Date.now(), now.stamp + 1) };
}

async function ask(init) {
  const stop = new AbortController(), t = setTimeout(() => stop.abort(), 3000);
  try {
    const r = await fetch(PATH, { cache: 'no-store', signal: stop.signal, ...init, headers: { ...HEADERS, ...init?.headers } });
    return r.ok && r.headers.get('X-Rezelos') ? await r.json() : null;
  } catch { return null; } finally { clearTimeout(t); }
}

async function push(d) {
  const r = await ask({ method: 'POST', body: JSON.stringify(d), headers: { 'Content-Type': 'application/json' } });
  if (!r) { folder = null; return false; }              // it cannot be written there: the settings must not say it is
  seen = d.stamp;
  localStorage.setItem(SYNCED, d.stamp);
  return true;
}

// before anything reads them (boot.js)
export async function syncSaves() {
  const f = await ask();
  if (!f) return;
  folder = f.folder;
  const mine = snapshot(), file = isBackup(f.data) ? f.data : null, synced = +localStorage.getItem(SYNCED) || 0;
  const dirty = mine.stamp ? mine.stamp !== synced : played(mine);
  if (!file) { if (dirty || played(mine)) await push({ ...mine, stamp: mine.stamp || Date.now() }); return; }
  seen = file.stamp;
  if (file.stamp === synced && !dirty) return;
  if (file.stamp === synced) { await push(mine); return; }
  if (!dirty) { take(file); localStorage.setItem(SYNCED, file.stamp); return; }
  const both = merge(mine, file);
  take(both);
  await push(both);
}

function soon() {
  if (folder && !timer) timer = setTimeout(flush, WAIT_MS);
}

async function flush() {
  clearTimeout(timer);
  timer = null;
  if (busy) { again = true; return; }
  busy = true;
  try {
    const f = await ask();
    if (!f) return;                                     // the server is closed: the next start finds this side changed
    let d = snapshot();
    // another window wrote meanwhile, or the browser's data was cleared under the open game
    const cleared = !localStorage.getItem(SYNCED) || Object.values(KEYS).some(k => localStorage.getItem(k) == null);
    if (isBackup(f.data) && (f.data.stamp !== seen || cleared)) {
      d = merge(d, f.data);
      take(d);
      merged?.(d);
    }
    await push(d);
  } finally {
    busy = false;
    if (again) { again = false; soon(); }
  }
}

document.addEventListener('visibilitychange', () => { if (document.hidden && timer) flush(); });
