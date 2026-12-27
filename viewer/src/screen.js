// The game's picture: 1080 wide, and as tall as the screen it is shown on.
// The viewer was built for 3:4 (1080 x 1440, the recordings'). On a phone held upright the client keeps the GUI's 1080 design
// units as wide as the screen and lays the rest out for the height, measured on the story channel's 9:20 captures
// (docs/notes/x5-story-channel.md): the text, buttons and cards 4/3 as large as at 3:4, the points bar and the bubble at the
// top, the buttons at the bottom, cards, choices and clips about the middle, and the background 1.0645 times more than the cards.
//   ?tall=<height / width>   tries a screen shape on a computer; ?tall=0 the 3:4 picture on a phone
const Q = new URLSearchParams(globalThis.location?.search || '');
// (the app, android/, is a phone whatever is plugged into it)
export const isTouch = !!globalThis.RezelosApp || (!!globalThis.matchMedia?.('(pointer: coarse)').matches && navigator.maxTouchPoints > 0);

export const W = 1080, PANEL_H = 1440;
const forced = Q.has('tall') ? +Q.get('tall') : null;
const long = Math.max(globalThis.screen?.width || 3, globalThis.screen?.height || 4);
const short = Math.min(globalThis.screen?.width || 3, globalThis.screen?.height || 4);
const dev = ['dev', 'compare', 'detect', 'framing'].some(k => Q.has(k));
// the whole screen's shape, not the window's: full screen comes with the first tap (mobile.js)
const shape = dev ? 0 : forced ?? (isTouch ? long / short : 0);
export const H = Math.round(W * Math.min(2.3, Math.max(PANEL_H / W, shape)) / 2) * 2;
export const TALL = H > PANEL_H;

export const FW = 1080;                                      // the GUI's design frame: 1080 x 1920 or taller
export const K = Math.min(W / FW, H / 1920);                 // stage units per GUI unit: 0.75 at 3:4, 1 on a phone
// a phone longer than 2:1 has its camera in the picture's top edge: the GUI starts under it (the capture: 78 of 2400)
export const SAFE_TOP = H / W > 2 ? Math.round(H * 0.034) : 0;
export const FH = Math.max(1920, Math.round((H - SAFE_TOP) / K));

export const PANEL_Z = K / 0.75;                             // the 3:4 panel's units (cards, choices) on this screen
export const PANEL_Y = (H - PANEL_H) / 2;                    // its middle is the screen's
export const BG_Z = PANEL_Z * (1 + 0.0645 * Math.min(1, Math.max(0, (H / W - 4 / 3) / (20 / 9 - 4 / 3))));
export const FX_Z = H / PANEL_H;                             // effects are laid out in the screen's height
