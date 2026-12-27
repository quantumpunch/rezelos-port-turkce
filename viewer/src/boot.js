// The page's start: the saves are brought level with the computer's file first, because the modules read them as they load.
import { syncSaves } from './saves.js';

// what the game uses that a phone's older WebView lacks (Chrome 88-97; the build translates the language only)
const at = function (i) { i = Math.trunc(i) || 0; return this[i < 0 ? this.length + i : i]; };
for (const type of [Array, String]) if (!type.prototype.at) Object.defineProperty(type.prototype, 'at', { value: at, writable: true, configurable: true });
if (!Array.prototype.findLastIndex) {
  Object.defineProperty(Array.prototype, 'findLastIndex', { writable: true, configurable: true, value(fn, self) {
    let i = this.length - 1;
    while (i >= 0 && !fn.call(self, this[i], i, this)) i--;
    return i;
  } });
}
globalThis.structuredClone ||= v => JSON.parse(JSON.stringify(v));      // only for tables that came as JSON

const q = new URLSearchParams(location.search);
const player = !window.RezelosApp && !['dev', 'compare', 'detect', 'framing'].some(k => q.has(k));
(player ? syncSaves().catch(e => console.warn('saves', e)) : Promise.resolve()).then(() => import('./main.js'));
