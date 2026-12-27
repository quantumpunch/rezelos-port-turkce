// How many pixels the picture is drawn with, and a frame counter to judge it by.
// 自動 (a phone's default) starts at 0.85 of the full size and goes down a step while the frames come late, unless fewer
// pixels turn out not to help (then it is not the drawing that is slow, and it goes back); what it found is remembered. With
// frames to spare it tries a step up again, unless that step was too slow since the game was opened. Loading is not judged.
import * as PIXI from 'pixi.js';
import { W, H, isTouch } from './screen.js';
import { settings, saveSettings } from './shell/ui.js';

export const QUALITY = { auto: '自動', high: '高', medium: '中', low: '低' };
const FIXED = { high: 1, medium: 0.75, low: 0.55 };
const STEPS = [0.85, 0.7, 0.6, 0.5];
const LATE_MS = 26, EASY_MS = 18;    // the middle frame gap that counts as slow, and as easy (60 a second is 16.7)
const EASY_WINDOWS = 5;              // of 2 s, before a step up
const forced = +new URLSearchParams(globalThis.location?.search || '').get('res') || 0;      // ?res=0.7

export const qualityOf = () => (QUALITY[settings.quality] ? settings.quality : isTouch ? 'auto' : 'high');
export const startResolution = () => forced || FIXED[qualityOf()] || (STEPS.includes(settings.autoRes) ? settings.autoRes : STEPS[0]);

let app = null, stage = null, gaps = [], before = null, late = 0, easy = 0, best = 0, settled = false, judging = false;

export function setupQuality(a, s) {
  app = a; stage = s;
  apply(startResolution(), true);
  let last = 0, since = performance.now();
  const frame = t => {
    if (last && !document.hidden && t - last < 1000) { gaps.push(t - last); count(t, t - last); }
    last = t;
    if (gaps.length >= 8 && t - since >= 2000) { judge(gaps.sort((x, y) => x - y)[gaps.length >> 1]); gaps = []; since = t; }
    requestAnimationFrame(frame);
  };
  requestAnimationFrame(frame);
  showFps(settings.fps || new URLSearchParams(location.search).has('fps'));
}

// from the main program, once the game has loaded
export function judgeFrames() { gaps = []; judging = true; }

export function setQuality(q) {
  settings.quality = q;
  settings.autoRes = null;
  saveSettings();
  before = null; late = easy = best = 0; settled = false; gaps = [];
  apply(startResolution());
}

function judge(ms) {
  if (forced || settled || !judging || qualityOf() !== 'auto') return;
  const at = app.renderer.resolution, k = STEPS.indexOf(at);
  if (k < 0) return;
  if (before) {                                       // a step down was taken: did it help?
    const helped = ms < before.ms * 0.92;
    if (!helped) { settled = true; apply(before.res); } else best = k;
    before = null;
    remember();
    return;
  }
  late = ms > LATE_MS ? late + 1 : 0;
  easy = ms < EASY_MS ? easy + 1 : 0;
  if (late >= 2 && k < STEPS.length - 1) {
    before = { ms, res: at };
    late = 0;
    apply(STEPS[k + 1]);
  } else if (easy >= EASY_WINDOWS && k > best) {
    easy = 0;
    apply(STEPS[k - 1]);
    remember();
  }
}

function remember() {
  settings.autoRes = app.renderer.resolution;
  saveSettings();
}

function apply(res, first = false) {
  const R = app.renderer;
  if (R.resolution === res && !first) return;
  R.resolution = res;
  R.resize(W, H);
  R.plugins.interaction.resolution = res;
  // the card layer's filter draws through a buffer of the screen's size; one of another size is rounded up to a power of two
  PIXI.settings.FILTER_RESOLUTION = res;
  for (const f of [stage.cardFilter, stage.profileFilter]) if (f) f.resolution = res;
  R.filter.texturePool.setScreenSize({ width: Math.ceil(W * res - 1e-6), height: Math.ceil(H * res - 1e-6) });
  if (!first) app.render();
}

// ---- the counter: frames a second, the longest wait among them, the share of the full size drawn ----
let el = null, n = 0, worst = 0, from = 0;
export function showFps(on) {
  if (on && !el) {
    el = document.createElement('div');
    el.id = 'fps';
    document.body.appendChild(el);
  }
  if (el) el.hidden = !on;
}

function count(t, gap) {
  if (!el || el.hidden) return;
  n++;
  worst = Math.max(worst, gap);
  if (t - from < 1000) return;
  el.textContent = `${Math.round(n * 1000 / (t - from))} fps · ${Math.round(worst)} ms · %${Math.round(app.renderer.resolution * 100)}`;
  n = worst = 0; from = t;
}
