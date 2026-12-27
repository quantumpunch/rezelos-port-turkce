// A phone's side of play mode: what a touch screen has no key for, and what a phone's browser does on its own.
//   first tap      full screen, upright (again after the phone's back button left it; not once the setting turned it off)
//   back button    what Esc does: closes the log or a dialog, goes a screen back, opens the menu in the story
//   long press     in the story what holding Ctrl does: past a clip, then line after line until the finger is lifted
//   page hidden    the sounds and the story stand still (another app, the screen off) and go on afterwards
//   in the app     (android/) the window is full screen already, and its back button asks window.rezelosBack
import { H, K, isTouch } from './screen.js';
export { isTouch };

const LONG_PRESS_MS = 550, MOVED = 14;      // CSS px a finger may wander and still press
const MENU_ROW = 260 * K / H;                // the story's buttons, from the bottom of the frame (Player.onTap)

// Hidden, every sound and clip that plays is held, and the ticker with it (main.js leaves it alone meanwhile). Installed before
// the first sound can start. A sound stays known until it is let go of (releaseMedia takes its src): the music ends and is begun
// again at each loop.
export function holdWhenHidden() {
  const known = new Set(), held = new Set();
  const play = HTMLMediaElement.prototype.play;
  HTMLMediaElement.prototype.play = function () {
    if (document.hidden) { held.add(this); return Promise.resolve(); }
    for (const a of known) if (a.paused && !a.getAttribute('src')) known.delete(a);
    known.add(this);
    return play.call(this);
  };
  document.addEventListener('visibilitychange', () => {
    if (document.hidden) {
      for (const a of known) if (!a.paused) { held.add(a); a.pause(); }
      return;
    }
    const back = [...held];
    held.clear();
    for (const a of back) if (a.getAttribute('src')) a.play().catch(() => {});
  });
}

export function setupTouch({ app, player, shell, inStory }) {
  document.body.classList.add('touch');

  // ---- the back button ----
  if (window.RezelosApp) {
    // 'exit' where back has nothing left to close: the app then leaves on a second press
    window.rezelosBack = () => {
      if (shell.screen === 'home' && !shell.dialogs.length && !shell.current?.zoomed) return 'exit';
      window.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' }));
      return '';
    };
  } else browserKeys(shell);

  // ---- long press ----
  let press = null;
  const lift = () => {
    if (!press) return;
    clearTimeout(press.timer);
    if (press.held) {
      player.setHoldSkip(false);
      player.swallowTap = true;                         // the tap that ends the press is not one
      setTimeout(() => { player.swallowTap = false; }, 300);
    }
    press = null;
  };
  app.view.addEventListener('pointerdown', e => {
    if (press) { lift(); return; }                      // a second finger
    const r = app.view.getBoundingClientRect();
    if (!inStory() || player.pendingChoice || e.clientY > r.bottom - r.height * MENU_ROW) return;
    press = { x: e.clientX, y: e.clientY, held: false };
    press.timer = setTimeout(() => {
      if (!inStory() || player.pendingChoice) { press = null; return; }
      press.held = true;
      navigator.vibrate?.(15);
      player.setHoldSkip(true);
    }, LONG_PRESS_MS);
  });
  window.addEventListener('pointermove', e => {
    if (press && !press.held && Math.hypot(e.clientX - press.x, e.clientY - press.y) > MOVED) lift();
  });
  window.addEventListener('pointerup', lift, true);
  window.addEventListener('pointercancel', lift, true);

  // the screen stays on while the game shows (browsers offer this to https pages and apps only)
  let awake = null;
  const stayAwake = () => navigator.wakeLock?.request('screen').then(l => { awake = l; }).catch(() => {});
  window.addEventListener('pointerup', () => { if (!awake || awake.released) stayAwake(); });
  document.addEventListener('visibilitychange', () => { if (document.hidden) lift(); else stayAwake(); });
}

// full screen and the back button in a browser, which allows both only after a tap
function browserKeys(shell) {
  let wanted = true, guarded = false;
  const toggle = shell.toggleFullscreen.bind(shell);
  shell.toggleFullscreen = () => { wanted = !document.fullscreenElement; toggle(); };
  window.addEventListener('pointerup', () => {
    if (wanted && !document.fullscreenElement) {
      document.documentElement.requestFullscreen?.({ navigationUI: 'hide' })
        .then(() => screen.orientation?.lock?.('portrait')).catch(() => {});
    }
    if (!guarded) { guarded = true; history.pushState({ game: true }, ''); }
  }, true);
  window.addEventListener('popstate', () => {
    guarded = false;
    window.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' }));
  });
}
