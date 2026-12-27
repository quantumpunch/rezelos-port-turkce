// The language of the story's texts: the game's Japanese, or a translation laid over it where the text is drawn.
//
// The interface's texts (menus, settings, labels baked into the prefabs) are translated where they are drawn too: uiText,
// called by TMPText.set, looks the Japanese up, so the code that builds them keeps its Japanese strings.
//
// The scenario files stay Japanese: speaker labels are looked up by name (speakers.json), saves point at line ids. So the
// lines are never changed; the drawing code asks here for what to show, and anything without a translation shows in
// Japanese. viewer/tools/translation.py publishes the files from analysis/translations/<language>:
//   /data/<language>/common.json     { names: { <speaker label>: text }, sections: { <section file>: lines translated },
//                                      movies: { <clip>: [{ timeline_ms, text }] },
//                                      ui: { <Japanese>: text }, {0} {1} standing for any text on both sides,
//                                      images: [<path>], pictures with their writing translated: /data/<language>/images/<path> }
//   /data/<language>/<section file>  { lines: { <scenario_id>: text }, choices: { <scenario_id>: [[subject, quote], ...] } }
export const LANGUAGES = { ja: '日本語', tr: 'Türkçe' };

const JAPANESE = /[\u3040-\u30fa\u30fd-\u30ff\u3400-\u9fff]/;       // without ・ and ー, which a translation may keep
const LATIN = 2;                     // letters that take the room, and the reading time, of one Japanese character

let code = 'ja';
let common = {};
let texts = new WeakMap();           // a line -> its text; a branch -> [subject, quote]
const loaded = new Map();            // section file -> its lines, as the viewer holds them (a change of language redoes them)

const json = url => fetch(url).then(r => (r.ok ? r.json() : null)).catch(() => null);

export async function setLanguage(to) {
  const next = to in LANGUAGES ? to : 'ja';
  common = (next !== 'ja' && await json(`/data/${next}/common.json`)) || {};
  code = next;
  readUi(common.ui);
  texts = new WeakMap();
  if (globalThis.document) {
    document.documentElement.lang = code;
    document.title = uiText('Re:ゼロ Lost in Memories');
  }
  await Promise.all([...loaded].map(([file, lines]) => overlay(file, lines)));
}

// call with a section's lines once they are loaded
export async function translateSection(file, lines) {
  loaded.set(file, lines);
  await overlay(file, lines);
}

async function overlay(file, lines) {
  if (!common.sections?.[file]) return;            // asked only for files that exist (the dev server answers any URL)
  const into = texts, o = await json(`/data/${code}/${file}`);
  if (!o) return;
  for (const x of lines) {
    const text = o.lines?.[x.scenario_id];
    if (text) into.set(x, text);
    o.choices?.[x.scenario_id]?.forEach((b, i) => { if (b && x.branch_list[i]) into.set(x.branch_list[i], b); });
  }
}

export const lineText = line => texts.get(line) || line.msg_text;
export const nameText = who => (who === '???' ? '？？？' : common.names?.[who] || who);
// a clip's subtitles: the translation's own list, with its own times ('' clears), or the Japanese commands
export const movieText = (clip, commands) => common.movies?.[clip] || commands
  .map(c => ({ timeline_ms: c.timeline_ms, text: (c.speaker ? `（${c.speaker}）\n` : '') + c.serif }));
// a picture's address: its translated copy where there is one (viewer/tools/translate_images.py)
export const imageUrl = url => (common.images?.includes(url.slice(1)) ? `/data/${code}/images${url}` : url);

// ---- the interface ----
let ui = new Map(), patterns = [], known = new Map();

function readUi(table = {}) {
  ui = new Map(Object.entries(table));
  known = new Map();
  const literal = s => s.replace(/\{\d\}/g, '').length;
  patterns = [...ui].filter(([ja]) => /\{\d\}/.test(ja)).sort((a, b) => literal(b[0]) - literal(a[0])).map(([ja, to]) => ({
    re: new RegExp(`^${ja.replace(/[.*+?^$()|[\]\\]/g, '\\$&').replace(/\{\d\}/g, '([^\\n]+?)')}$`),
    weak: literal(ja) < 3, order: [...ja.matchAll(/\{(\d)\}/g)].map(m => +m[1]), to,
  }));
}

// An interface text in the language chosen: the whole text, a speaker's name, line by line, by a pattern (what fills it is
// translated too), or the pieces between spaces when every one is known. A text not known stays as it is.
export function uiText(s) {
  if (code === 'ja' || !s) return s;
  if (!known.has(s)) {
    if (known.size > 4000) known.clear();
    known.set(s, lookUp(s)?.replace(/ *\u3000[ \u3000]*| {3,}/g, '  ') ?? s);       // one gap between a text's parts
  }
  return known.get(s);
}

function lookUp(s) {
  if (ui.has(s)) return ui.get(s);
  const plain = s.replace(/\[♪\]|\n/g, '');              // a synopsis broken into lines, a title marked as voiced
  if (plain !== s && ui.has(plain)) return ui.get(plain);
  s = s.replace(/\[♪\]/g, '');
  if (!JAPANESE.test(s)) return null;
  if (common.names?.[s]) return common.names[s];
  if (s.includes('\n')) return s.split('\n').map(uiText).join('\n');
  // the first pattern whose filling is known too; else the pieces between spaces; else the first pattern all the same, with
  // the unknown part in Japanese (not a short one: 「{0}日」 must not take a title ending in 誕生日)
  let partly = null;
  for (const p of patterns) {
    const m = p.re.exec(s);
    if (!m) continue;
    const args = [];
    p.order.forEach((n, i) => { args[n] = uiText(m[i + 1]); });
    const text = p.to.replace(/\{(\d)\}/g, (_, n) => args[n]);
    if (!args.some(x => JAPANESE.test(x))) return text;
    if (!p.weak) partly ??= text;
  }
  for (const gap of ['　', ' ']) {
    if (!s.includes(gap)) continue;
    const parts = s.split(gap).map(x => uiText(x.trim()));
    if (!parts.some(x => JAPANESE.test(x))) return parts.join(gap === ' ' ? ' ' : '  ');
  }
  return partly;
}

export const isTranslated = line => texts.has(line);

// a branch's two texts under their own names, so the callers' rules for which one is the label stay as they are
export function branchText(b) {
  const [subject, quote] = texts.get(b) || [];
  return { msg_quote_subject: subject || b.msg_quote_subject, msg_quote: quote || b.msg_quote };
}

// A text drawn by the rules of a language with words: broken at spaces and shrunk to fit its box (unityui.js TMPText)
export const hasWords = text => code !== 'ja' && /\p{L}/u.test(text) && !JAPANESE.test(text);

// how much longer a cut-off preview may be than in Japanese
export const room = n => (code === 'ja' ? n : n * LATIN);

// The characters a line counts as for its typing, the mouth and the auto wait: a translation takes the time the Japanese
// line takes, or longer when it is long even for its script. `shown` is the drawn text's length.
export const pace = (line, shown) => (isTranslated(line)
  ? Math.max(line.msg_text.replace(/\n/g, '').length, Math.ceil(shown / LATIN)) : shown);
