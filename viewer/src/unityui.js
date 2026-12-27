// Build PixiJS display trees from Unity UI prefabs dumped by tools/prefab_dump.py.
//
// Unity RectTransform math (y up, origin at the parent's bottom-left):
//   anchor box = parent size * [anchorMin, anchorMax]
//   size       = anchor box size + sizeDelta
//   pivot pos  = lerp(anchorMin, anchorMax, pivot) * parent size + anchoredPosition
// Each node becomes a Container whose origin is its rect's top-left (Pixi y down).
import * as PIXI from 'pixi.js';
import { skipping } from './clock.js';
import { hasWords, uiText } from './lang.js';
import { addTurkish, addWords, WORDS } from './glyphs.js';

const FONT_MAP = {
  'FOT-NewRodinProN-DB SDF': 'FOT-NewRodinProN-DB',
  'FOT-NewRodinProN-B SDF': 'FOT-NewRodinProN-B',
  'SEGA_MatisseN v2-B SDF': 'SEGA_MatisseN_v2-B',
};
const DEFAULT_FONT = 'FOT-NewRodinProN-DB';
const WORDS_MIN = 18;                // the smallest a translation shrinks to in a box without auto-size
const WORDS_PITCH = [1.2, 1.35];     // a translation's line pitch, em: the story's own at most, room for Ş and Ğ at least

let SPRITES = {};
const prefabCache = new Map();

// The fonts: BMFont XML + a 4096 x 4096 page each. Fetched and parsed here rather than through PIXI.Loader, which took
// about 5 s for the three (an XHR document parse before it even asked for the page, then the page's load); this way they
// load in parallel in about a quarter of a second each.
let decoding = Promise.resolve();
async function loadFont(name) {
  const [xml, tex] = await Promise.all([
    fetch(`/fonts/${name}.fnt`).then(r => r.text()).then(t => new DOMParser().parseFromString(t, 'text/xml')),
    (async () => {
      const img = new Image();
      const loaded = new Promise((ok, no) => { img.onload = ok; img.onerror = () => no(new Error(`font page ${name}`)); });
      img.src = `/fonts/${name}.png`;
      await loaded;
      // Decoded ahead one page at a time: a phone's WebView refuses the third of three at once (64 MB each). A page it will not
      // decode ahead is still good, decoded when it goes to the GPU.
      const turn = decoding.then(() => img.decode()).catch(() => {});
      decoding = turn;
      await turn;
      return PIXI.Texture.from(img);
    })(),
  ]);
  const font = PIXI.BitmapFont.install(xml, tex, true);
  addTurkish(font, tex.baseTexture.resource.source);
  addWords(font);
}

export async function loadUI() {
  await Promise.all([
    fetch('/ui/sprites.json').then(r => r.json()).then(s => { SPRITES = s; }),
    ...Object.values(FONT_MAP).map(loadFont),
  ]);
}

export async function loadPrefab(name) {
  if (!prefabCache.has(name)) prefabCache.set(name, fetch(`/ui/prefabs/${name}.json`).then(r => r.json()));
  return prefabCache.get(name);
}

const color = c => (c ? (Math.round(c.r * 255) << 16) | (Math.round(c.g * 255) << 8) | Math.round(c.b * 255) : 0xffffff);

function rectIn(node, pw, ph) {
  const r = node.rect;
  if (!r) return { x: 0, y: 0, w: pw, h: ph };
  const ax0 = r.anchorMin.x * pw, ax1 = r.anchorMax.x * pw;
  const ay0 = r.anchorMin.y * ph, ay1 = r.anchorMax.y * ph;
  const w = ax1 - ax0 + r.sizeDelta.x, h = ay1 - ay0 + r.sizeDelta.y;
  const px = ax0 + (ax1 - ax0) * r.pivot.x + r.anchoredPosition.x;
  const py = ay0 + (ay1 - ay0) * r.pivot.y + r.anchoredPosition.y;
  return { x: px - w * r.pivot.x, y: py - h * r.pivot.y, w, h };   // bottom-left, y up
}

// A RectTransform rotation as seen on screen: the quaternion's xy-plane part, as a
// rotation (Pixi: clockwise, y down) and, when it mirrors (180° about X or Y, e.g. the
// left choice portrait), a vertical flip. null when it changes nothing.
function planar(q) {
  if (!q || (Math.abs(q.x) < 1e-4 && Math.abs(q.y) < 1e-4 && Math.abs(q.z) < 1e-4)) return null;
  const { x, y, z, w } = q;
  // Unity (y up) 2x2 part, then conjugated into y-down screen space
  const m00 = 1 - 2 * (y * y + z * z), m01 = 2 * (x * y - z * w);
  const m10 = 2 * (x * y + z * w), m11 = 1 - 2 * (x * x + z * z);
  const a = m00, b = -m01, c = -m10, d = m11;
  const flip = a * d - b * c < 0 ? -1 : 1;
  return { angle: Math.atan2(c, a), flip };          // = rotation · diag(1, flip)
}

// The beast bubble's two halves (535 x 400 in the prefab) were extracted without their empty margins (345 and 297 high): the
// margin above each (the second, drawn upside down, is matched to the first along the seam: rows 26-262 of both).
const TRIMMED = { img_tell_base_dark_01: 55, img_tell_base_dark_02: 56 };

// A UINode wraps one prefab node: .view (Container), .rect, .children by name.
export class UINode {
  constructor(def, pw, ph, isRoot = false) {
    this.def = def;
    this.name = def.name;
    // a Canvas root is sized by the screen, not its saved RectTransform
    this.rect = isRoot ? { x: 0, y: 0, w: pw, h: ph } : rectIn(def, pw, ph);
    this.view = new PIXI.Container();
    this.view.name = def.name;
    this.view.position.set(this.rect.x, ph - (this.rect.y + this.rect.h));
    // Canvas roots carry a runtime screen scale (saved as 0 or 0.3); it doesn't apply here
    const isCanvas = isRoot || def.components.some(c => c.type === 'Canvas');
    const s = isCanvas ? null : def.rect?.localScale;
    const rot = isCanvas ? null : planar(def.rect?.localRotation);
    if ((s && (s.x !== 1 || s.y !== 1)) || rot) {
      const pvx = this.rect.w * def.rect.pivot.x, pvy = this.rect.h * (1 - def.rect.pivot.y);
      this.view.pivot.set(pvx, pvy);
      this.view.position.x += pvx; this.view.position.y += pvy;
      this.flip = rot?.flip || 1;
      this.view.rotation = rot?.angle || 0;
      this.view.scale.set(s?.x ?? 1, (s?.y ?? 1) * this.flip);
    }
    this.view.visible = def.active;
    this.kids = [];
    for (const c of def.components) this.addComponent(c);
    for (const ch of def.children) {
      const n = new UINode(ch, this.rect.w, this.rect.h);
      this.kids.push(n);
      this.view.addChild(n.view);
    }
  }

  addComponent(c) {
    if (c.type === 'CanvasGroup') this.view.alpha = c.alpha;
    if (c.type === 'Image' && c.m_Enabled && c.sprite && !SPRITES[c.sprite]?.error) {
      const tex = PIXI.Texture.from(`/ui/${c.sprite}.png`);
      const info = SPRITES[c.sprite] || {};
      const [l, b, r, t] = info.border || [0, 0, 0, 0];
      let g;
      if (c.m_Type === 1 && (l || b || r || t)) {
        g = new PIXI.NineSlicePlane(tex, l, t, r, b);
        g.width = this.rect.w; g.height = this.rect.h;
      } else {
        g = new PIXI.Sprite(tex);
        g.width = this.rect.w; g.height = this.rect.h;
        const cut = TRIMMED[c.sprite];
        if (cut) { g.height = info.h * this.rect.h / 400; g.y = cut * this.rect.h / 400; }
      }
      g.tint = color(c.m_Color);
      g.alpha = c.m_Color?.a ?? 1;
      this.image = g;
      this.view.addChild(g);
    }
    if (c.type === 'RawImage' && c.m_Enabled && c.m_Texture?.ref) {
      const g = new PIXI.Sprite(PIXI.Texture.from(`/ui/${c.m_Texture.ref.toLowerCase()}.png`));
      g.width = this.rect.w; g.height = this.rect.h;
      g.tint = color(c.m_Color);
      g.alpha = c.m_Color?.a ?? 1;
      this.image = g;
      this.view.addChild(g);
    }
    if (c.type === 'TextMeshProUGUI' && c.m_Enabled) {
      this.tmp = c;
      this.text = new TMPText(c, this.rect.w, this.rect.h);
      this.view.addChild(this.text.view);
      this.text.set(c.m_text || '');
    }
  }

  find(name) {
    if (this.name === name) return this;
    for (const k of this.kids) {
      const f = k.find(name);
      if (f) return f;
    }
    return null;
  }

  // resolve an Animator-relative path ("a/b/c"; "" = this node)
  at(path) {
    if (!path) return this;
    let n = this;
    for (const part of path.split('/')) {
      n = n.kids.find(k => k.name === part);
      if (!n) return null;
    }
    return n;
  }

  show(on = true) { this.view.visible = on; return this; }
}

// TextMeshPro-like text: bitmap font, size, colour, alignment, wrapping by
// character (Japanese has no spaces), explicit newlines, auto-size shrinking.
// A translation (lang.js hasWords) wraps at its spaces and shrinks in every box, also where the prefab has auto-size off:
// those boxes (narration, choices, replies) were sized for Japanese. It is spaced as words (glyphs.js addWords), its lines
// no further apart than the story's (a Rodin label with no line spacing of its own has lines two em apart), and it can have
// a largest size of its own (c.m_wordsMax: evenly in shell/ui.js).
export class TMPText {
  constructor(c, w, h) {
    this.c = c; this.w = w; this.h = h;
    this.font = FONT_MAP[c.m_fontAsset?.ref] || DEFAULT_FONT;
    this.view = new PIXI.Container();
    this.view.tmp = this;    // relabel finds it
    this.tint = color(c.m_fontColor);
    this.rows = [];          // one BitmapText per line, placed at TMP's line pitch
    this.full = '';
  }

  // a line is a container of BitmapText runs (one per <color> span)
  row(i) {
    while (this.rows.length <= i) {
      const r = new PIXI.Container();
      this.rows.push(r);
      this.view.addChild(r);
    }
    return this.rows[i];
  }

  run(row, k) {
    while (row.children.length <= k) row.addChild(new PIXI.BitmapText('', { fontName: this.font, fontSize: 36 }));
    return row.children[k];
  }

  // The box a translation gets where the one drawn for Japanese does not hold it: { x, y: shifted by, w, h, c: TMP fields };
  // null: none. Japanese keeps its own, also after a change of language (set).
  setWordsBox(b) {
    this.fitBox(false);
    this.wordsBox = b;
    this.set(this.source ?? '');
  }

  fitBox(words) {
    const on = !!this.wordsBox && words;
    if (on === !!this.ownBox) return;
    const { x = 0, y = 0, w, h, c } = this.wordsBox;
    if (on) {
      this.ownBox = { w: this.w, h: this.h, c: this.c };
      this.w = w ?? this.w; this.h = h ?? this.h; this.c = { ...this.c, ...c };
    } else { Object.assign(this, this.ownBox); this.ownBox = null; }
    this.view.x += on ? x : -x;
    this.view.y += on ? y : -y;
  }

  setColor(c) {
    this.tint = c;
    if (this.lay) this.reveal(this.shown ?? Infinity);
  }

  get fontName() { return this.words ? this.font + WORDS : this.font; }

  data() { return PIXI.BitmapFont.available[this.fontName]; }

  wrap(text, size) {
    if (this.words && this.c.m_enableWordWrapping) {
      return text.split('\n').flatMap(para => {
        const lines = [''];
        for (const word of para.split(/(?<= )/)) {       // a word keeps its space, so the lines still add up to the text
          if (lines.at(-1) && this.measure(this.inked(lines.at(-1) + word), size) > this.w) lines.push('');
          lines[lines.length - 1] += word;
        }
        return lines;
      });
    }
    const f = this.data();
    const scale = size / f.size;
    const lines = [];
    for (const para of text.split('\n')) {
      let line = '', w = 0;
      for (const ch of para) {
        const adv = (f.chars[ch.codePointAt(0)]?.xAdvance ?? f.size) * scale;
        if (this.c.m_enableWordWrapping && w + adv > this.w && line) {
          // kinsoku: don't start a line with closing punctuation
          if ('、。」』）！？…ー'.includes(ch)) { line += ch; w += adv; continue; }
          lines.push(line); line = ''; w = 0;
        }
        line += ch; w += adv;
      }
      lines.push(line);
    }
    return lines;
  }

  // what a line's width is measured by: the space a wrapped line ends in is not seen
  inked(line) { return this.words ? line.replace(/ +$/, '') : line; }

  // TMP metrics, checked against the recordings (1009 line 4: 3 lines at size ~36, pitch
  // 27.5px of 814): the line advance is (face lineHeight + m_lineSpacing) in font units,
  // i.e. (74 - 24) / 37 = 1.35 em for dialogue, and auto-size shrinks from
  // m_fontSizeMax until the block, (lines - 1) advances + 1 em, fits the box.
  layout(text) {
    this.words = hasWords(text);
    const fit = this.words && !this.c.m_enableAutoSizing && this.w > 0 && this.h > 0;
    const auto = this.c.m_enableAutoSizing || fit;
    let size = (this.c.m_enableAutoSizing ? this.c.m_fontSizeMax : this.c.m_fontSize) || this.c.m_fontSizeBase || 36;
    if (this.words && this.c.m_wordsMax) size = Math.min(size, this.c.m_wordsMax);
    const min = fit ? Math.min(size, WORDS_MIN) : auto ? Math.min(size, this.c.m_fontSizeMin) : size;
    const f = this.data();
    const ls = this.c.m_characterSpacing || 0;
    const lineW = (l, sz) => this.measure(this.inked(l), sz) + ls * Math.max(0, [...l].length - 1);
    const fitW = (this.c.m_ellipsis || auto) && this.w > 0;
    let lines;
    for (;;) {
      lines = this.wrap(text, size);
      let lh = (f.lineHeight + (this.c.m_lineSpacing || 0)) * (size / f.size);
      if (this.words) lh = Math.max(WORDS_PITCH[0] * size, Math.min(WORDS_PITCH[1] * size, lh));
      const hOk = (lines.length - 1) * lh + size <= this.h + 0.5;
      const wOk = !fitW || lines.every(l => lineW(l, size) <= this.w + 0.5);
      if ((hOk && wOk) || size <= min) {
        if (this.c.m_ellipsis && !wOk) {
          lines = lines.map(l => {
            if (lineW(l, size) <= this.w + 0.5) return l;
            const chars = [...l];
            const more = this.words ? '...' : '…';
            while (chars.length > 1 && lineW(chars.join('') + more, size) > this.w + 0.5) chars.pop();
            return chars.join('').replace(/ +$/, '') + more;
          });
        }
        return { size, lines, lh };
      }
      size -= 0.25;
    }
  }

  // set the whole text (layout is computed from the full line so typing doesn't reflow)
  // supports TMP's <color=#rrggbb>...</color>; layout runs on the plain text
  set(text) {
    this.source = text;
    text = uiText(text);
    this.fitBox(hasWords(text));
    if (hasWords(text)) text = text.replace(/…/g, '...');      // the fonts' … is the Japanese one, at mid height
    this.colors = [];
    let plain = '', stack = [];
    for (const m of text.matchAll(/<color=#?([0-9a-fA-F]{6})[0-9a-fA-F]{0,2}>|<\/color>|([^<]+|<)/g)) {
      if (m[1]) stack.push(parseInt(m[1], 16));
      else if (m[0] === '</color>') stack.pop();
      else for (const ch of m[2]) { plain += ch; if (ch !== '\n') this.colors.push(stack.at(-1) ?? null); }
    }
    text = plain;
    this.full = text;
    this.lay = this.layout(text);
    this.reveal(Infinity);
  }

  // show the first n characters (typewriter); returns how many are visible
  reveal(n) {
    const { size, lines, lh } = this.lay;
    const al = this.c.m_textAlignment || 257;
    const v = al & 0xff00, hz = al & 0xff;
    const totalH = (lines.length - 1) * lh + size;
    const top = v === 512 ? (this.h - totalH) / 2 : v === 1024 ? this.h - totalH : 0;
    this.shown = n;
    let left = n, ci = 0;
    lines.forEach((l, i) => {
      const row = this.row(i);
      const vis = left > 0 ? [...l].slice(0, left) : [];
      left -= [...l].length;
      // split the visible part into runs of one colour
      const runs = [];
      vis.forEach((ch, j) => {
        const c = this.colors[ci + j] ?? this.tint;
        if (runs.length && runs.at(-1).c === c) runs.at(-1).t += ch; else runs.push({ c, t: ch });
      });
      ci += [...l].length;
      const ls = this.c.m_characterSpacing || 0;
      const w = this.measure(this.inked(l), size) + ls * Math.max(0, [...l].length - 1);   // align by the full line so typing doesn't slide
      let x = hz === 2 ? (this.w - w) / 2 : hz === 4 ? this.w - w : 0;
      runs.forEach((r, k) => {
        const bt = this.run(row, k);
        bt.fontName = this.fontName;
        bt.fontSize = size;
        bt.letterSpacing = this.c.m_characterSpacing || 0;
        bt.text = r.t;
        bt.tint = r.c;
        bt.x = x;
        bt.visible = true;
        x += this.measure(r.t, size) + bt.letterSpacing * [...r.t].length;
      });
      for (let k = runs.length; k < row.children.length; k++) row.children[k].visible = false;
      row.y = top + i * lh;
      row.visible = true;
    });
    for (let i = lines.length; i < this.rows.length; i++) this.rows[i].visible = false;
    return Math.min(n, this.length);
  }

  measure(s, size) {
    const f = this.data();
    let w = 0;
    for (const ch of s) w += f.chars[ch.codePointAt(0)]?.xAdvance ?? f.size;
    return w * (size / f.size);
  }

  get length() { return this.full.replace(/\n/g, '').length; }
}

// ---- UI animation clips (tools/extract_ui_anims.py) --------------------------
const clipCache = new Map();
export function loadClip(name) {
  if (!clipCache.has(name)) clipCache.set(name, fetch(`/ui/anims/${name}.json`).then(r => (r.ok ? r.json() : null)));
  return clipCache.get(name);
}

function applyCurve(node, attr, v) {
  const view = node.view;
  if (!node.base && attr.startsWith('m_LocalScale') && !view.pivot.x && !view.pivot.y && node.def.rect) {
    // Unity scales about the rect's pivot (the pressed choice labels mirror their base this way)
    const pvx = node.rect.w * node.def.rect.pivot.x, pvy = node.rect.h * (1 - node.def.rect.pivot.y);
    view.pivot.set(pvx, pvy);
    view.position.x += pvx; view.position.y += pvy;
  }
  const base = node.base ||= { x: view.x, y: view.y, sx: view.scale.x, sy: view.scale.y };
  switch (attr) {
    case 'm_Alpha': view.alpha = v; break;
    case 'm_IsActive': view.visible = v >= 0.5; break;
    case 'm_AnchoredPosition.x': case 'm_SizeDelta.x': case 'm_Pivot.x': {
      // the rect's left edge = anchor point + anchoredPosition - width * pivot (the decide
      // effect of adv_tell_large grows lines along the bubble's edges this way)
      const r = node.def.rect;
      if (!r) break;
      const d = node.dyn ||= { ax: r.anchoredPosition.x, w: node.rect.w, px: r.pivot.x };
      if (attr === 'm_AnchoredPosition.x') d.ax = v;
      else if (attr === 'm_SizeDelta.x') d.w = node.rect.w + (v - r.sizeDelta.x);
      else d.px = v;
      view.x = base.x + (d.ax - r.anchoredPosition.x) + node.rect.w * r.pivot.x - d.w * d.px;
      if (attr !== 'm_AnchoredPosition.x' && node.image) node.image.width = Math.max(0, d.w);
      break;
    }
    case 'm_AnchoredPosition.y': view.y = base.y - (v - (node.def.rect?.anchoredPosition.y || 0)); break;   // Unity y up
    case 'm_LocalScale.x': view.scale.x = v; break;
    case 'm_LocalScale.y': view.scale.y = v * (node.flip || 1); break;
    case 'm_Color.a': if (node.image) node.image.alpha = v; else if (node.text) node.text.view.alpha = v; break;
    case 'm_fontColor.a': if (node.text) node.text.view.alpha = v; break;
    case 'm_characterSpacing':
      if (node.text) { node.text.c = { ...node.text.c, m_characterSpacing: v }; node.text.reveal(Infinity); }
      break;
    default: break;
  }
}

// Play a clip on a node; resolves when it ends. The shared ticker's dt already
// carries the speed-mode scale (Stage.setTimeScale sets Ticker.shared.speed).
// `cancel` ({ stop: true }) ends a looping clip at the next tick.
// `opts.realtime` runs at 1x wall-clock speed regardless of speed mode; `opts.noSkip` ignores fast-forward.
export async function animate(node, clipName, cancel = null, opts = null) {
  const clip = await loadClip(clipName);
  if (!clip || !node) return;
  const targets = clip.curves.map(c => ({ c, n: node.at(c.path) })).filter(x => x.n);
  const frames = Math.max(1, ...clip.curves.map(c => c.values.length));
  return new Promise(resolve => {
    let t = 0;
    const step = (dt, first = false) => {
      const scale = opts?.realtime ? Math.max(1, PIXI.Ticker.shared.speed || 1) : 1;
      t += dt / (60 * scale);
      if (!first && !opts?.noSkip && skipping()) t = clip.duration;          // fast-forward: the clip's last frame, ending at this tick
      const f = Math.min(frames - 1, Math.floor(t * clip.fps));
      for (const { c, n } of targets) applyCurve(n, c.attr, c.values[Math.min(f, c.values.length - 1)]);
      if (t >= clip.duration || cancel?.stop) { PIXI.Ticker.shared.remove(step); resolve(); }
    };
    PIXI.Ticker.shared.add(step);
    step(0, true);
  });
}

// after a change of language: every text on the stage again, from what it was set to
export function relabel(view) {
  view.tmp?.set(view.tmp.source ?? '');
  view.children?.forEach(relabel);
}

// Instantiate a prefab (or a named subtree of it) into a parent rect.
export async function instantiate(prefab, w, h, subtree = null, isRoot = false) {
  const def = await loadPrefab(prefab);
  let d = def;
  if (subtree) {
    const find = n => (n.name === subtree ? n : n.children.map(find).find(Boolean));
    d = find(def);
  }
  return new UINode(d, w, h, isRoot);
}
