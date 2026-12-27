// The Turkish letters the game's fonts lack (ğ Ğ ı İ ş Ş; ç ö ü are there), put together from the fonts' own glyphs when
// they load, so the extracted font files stay as they are:
//   ı  i without its dot           İ  I under that dot
//   ş Ş  the letter over the font's cedilla (¸)
//   ğ Ğ  the letter under a breve, the one part no glyph has: an arc drawn as heavy as the font's hyphen
import * as PIXI from 'pixi.js';

// The fonts' spacing for a text with words. They are Japanese fonts: Matisse's space is half a character wide, its point,
// comma and apostrophe sit in the middle of a half-width cell and its quotation marks fill a full one, so a translation
// came out with holes in it. A copy of each font, sharing its glyphs, with a space of 0.3 em and those marks (and the
// digit 1, centred in its cell) closer to their neighbours; TMPText draws a translation with it. Japanese keeps the
// fonts' own.
export const WORDS = ' words';
const SPACE = 11;                    // font units, of 37
const SIDES = { '.': [1, 2], ',': [1, 2], ':': [2, 2], ';': [1, 2], '!': [2, 2], '?': [1, 2], "'": [1, 1], '"': [1, 1],
  '“': [1, 1], '”': [1, 1], '‘': [1, 1], '’': [1, 1], '1': [3, 3] };       // the most room left and right of the ink
const EDGE = 3;                      // px around a glyph's ink in its texture (the .fnt's padding)

export function addWords(font) {
  const chars = Object.create(font.chars);                                 // the font's own but for these
  chars[32] = { ...font.chars[32], xAdvance: Math.min(SPACE, font.chars[32].xAdvance) };
  for (const [ch, [l, r]] of Object.entries(SIDES)) {
    const id = ch.codePointAt(0), g = font.chars[id];
    if (!g) continue;
    const ink = g.texture.width - 2 * EDGE, left = g.xOffset + EDGE, right = g.xAdvance - left - ink;
    const l1 = Math.min(left, l), r1 = Math.min(right, r);
    chars[id] = { ...g, xOffset: l1 - EDGE, xAdvance: l1 + ink + r1 };
  }
  const words = Object.assign(Object.create(PIXI.BitmapFont.prototype), font, { font: font.font + WORDS, chars });
  PIXI.BitmapFont.available[words.font] = words;
}

const PAD = 14, CELL = 72;           // px around a letter for its mark (the fonts are 37 px, an atlas px = a font unit)

export function addTurkish(font, atlas) {
  const code = c => c.codePointAt(0);
  if (['ğ', 'ı', 'ş'].every(c => font.chars[code(c)])) return;

  // a glyph alone on a canvas, and the box of its ink
  const cut = ch => {
    const g = font.chars[code(ch)], r = g.texture.frame;
    const c = document.createElement('canvas');
    c.width = r.width; c.height = r.height;
    const x = c.getContext('2d', { willReadFrequently: true });
    x.drawImage(atlas, r.x, r.y, r.width, r.height, 0, 0, r.width, r.height);
    const px = x.getImageData(0, 0, c.width, c.height).data;
    const inked = (i, j) => px[(j * c.width + i) * 4 + 3] > 96;
    const rows = [], cols = [];
    for (let j = 0; j < c.height; j++) for (let i = 0; i < c.width; i++) if (inked(i, j)) { rows[j] = cols[i] = true; }
    const first = a => a.findIndex(Boolean);
    return { g, c, rows, top: first(rows), bottom: rows.length, mid: (first(cols) + cols.length) / 2 };
  };

  const i = cut('i'), cedilla = cut('¸'), hyphen = cut('-');
  const dotEnd = i.rows.findIndex((ink, j) => j > i.top && !ink);        // the gap between the dot and the stem
  const gap = i.rows.findIndex((ink, j) => j > dotEnd && ink) - dotEnd;
  const cutAt = dotEnd + Math.floor(gap / 2);
  const heavy = (hyphen.bottom - hyphen.top) * 0.85;

  const sheet = document.createElement('canvas');
  sheet.width = CELL * 6; sheet.height = CELL;
  const x = sheet.getContext('2d');
  x.strokeStyle = '#fff';
  x.lineWidth = heavy;
  x.lineCap = 'round';
  const base = PIXI.BaseTexture.from(sheet);

  let n = 0;
  // draw(letter, ox, oy): the letter's glyph sits at (ox, oy) in the cell
  const add = (ch, from, draw) => {
    const l = cut(from), ox = CELL * n + PAD, oy = PAD;
    draw(l, ox, oy);
    font.chars[code(ch)] = {
      xOffset: l.g.xOffset - PAD, yOffset: l.g.yOffset - PAD, xAdvance: l.g.xAdvance, kerning: {}, page: l.g.page,
      texture: new PIXI.Texture(base, new PIXI.Rectangle(CELL * n, 0, CELL, CELL)),
    };
    n++;
  };
  const whole = (l, ox, oy) => x.drawImage(l.c, ox, oy);
  const breve = (l, ox, oy) => {
    whole(l, ox, oy);
    const r = 5.5 + heavy / 4, low = oy + l.top - 2.2 - heavy / 2;       // the arc's lowest point, clear of the letter
    x.beginPath();
    x.ellipse(ox + l.mid, low - r * 0.85, r, r * 0.85, 0, 0.1 * Math.PI, 0.9 * Math.PI);
    x.stroke();
  };
  const under = (l, ox, oy) => {                                          // at the font's own height for the mark
    whole(l, ox, oy);
    x.drawImage(cedilla.c, ox + l.mid - cedilla.mid, oy + cedilla.g.yOffset - l.g.yOffset);
  };
  add('ğ', 'g', breve);
  add('Ğ', 'G', breve);
  add('ş', 's', under);
  add('Ş', 'S', under);
  add('ı', 'i', (l, ox, oy) => x.drawImage(l.c, 0, cutAt, l.c.width, l.c.height - cutAt, ox, oy + cutAt, l.c.width, l.c.height - cutAt));
  add('İ', 'I', (l, ox, oy) => {
    whole(l, ox, oy);
    x.drawImage(i.c, 0, 0, i.c.width, cutAt, ox + l.mid - i.mid, oy + l.top - gap - dotEnd, i.c.width, cutAt);
  });
  base.update();
}
