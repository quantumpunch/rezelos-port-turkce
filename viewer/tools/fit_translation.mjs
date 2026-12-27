// How large the translated texts come out in the game's own boxes, for many sections in one go (a few seconds).
// Needs the dev server (npm run dev) and Chrome; run translation.py build first.
//   node viewer/tools/fit_translation.mjs 1003 1004 ... [--lang tr] [--url http://localhost:5180]
// Lists the lines under 32 px (36 is full size) and the choice labels under 34, which want a shorter text.
import { chromium } from 'playwright-core';
const args = process.argv.slice(2), opt = (n, d) => { const i = args.indexOf(n); return i < 0 ? d : args.splice(i, 2)[1]; };
const lang = opt('--lang', 'tr'), url = opt('--url', 'http://localhost:5180');
const b = await chromium.launch({ channel: 'chrome', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--mute-audio'] });
try {
  const p = await (await b.newContext({ viewport: { width: 1024, height: 768 } })).newPage();
  await p.goto(`${url}/?lang=${lang}`);
  await p.waitForFunction(() => window.viewer?.shell?.current, null, { timeout: 40000 });
  await p.evaluate(() => { const s = window.viewer.shell; s.startStory(s.story[0]); });        // the panels exist from the first story on
  await p.waitForFunction(() => window.viewer.player?.panels?.chara && window.viewer.player.choose && window.viewer.player.gui, null, { timeout: 40000 });
  await p.waitForTimeout(3000);
  let bad = 0;
  for (const s of args) {
    const r = await p.evaluate(async ([s, lang]) => {
      const index = await (await fetch('/data/index.json')).json();
      const file = index.flatMap(c => c.sections).find(x => String(x.id) === s)?.file; if (!file) return null;
      const o = await (await fetch(`/data/${lang}/${file}`)).json(), ja = await (await fetch(`/data/scenario/${file}`)).json();
      const by = new Map(ja.map(x => [x.scenario_id, x])), pl = window.viewer.player, box = (x, ...at) => at.reduce((q, n) => q.find(n), x).text;
      const C = box(pl.panels.chara, 'txt_tell'), Y = box(pl.panels.system, 'txt_tell'), L = box(pl.choose, 'root_subaru_r', 'txt_tell'), G = box(pl.gui, 'adv_tell_large_r', 'txt_tell');
      const { TMPText } = await import('/src/unityui.js'), label = new TMPText(L.c, 350, 50), reply = new TMPText(G.c, 810, 207);
      const lines = Object.entries(o.lines).map(([id, t]) => [id, (by.get(+id).msg_character ? C : Y).layout(t).size, t]);
      const choices = Object.entries(o.choices).flatMap(([id, bs]) => bs.flatMap(([l, q], i) => [[`${id}.${i}l`, label.layout(l).size, l, 34], ...(q ? [[`${id}.${i}r`, reply.layout(q).size, q, 34]] : [])]));
      return { lines: lines.length, full: lines.filter(x => x[1] >= 36).length, choices: choices.length, small: [...lines.filter(x => x[1] < 32), ...choices.filter(x => x[1] < x[3])] };
    }, [s, lang]);
    if (!r) { console.log(`${s}: no such section`); bad++; continue; }
    console.log(`${s}: ${r.full} of ${r.lines} lines at full size, ${r.choices} choice texts, ${r.small.length} too small`);
    for (const [k, size, t] of r.small) console.log(`   ${k} (${size}) ${t}`);
    bad += r.small.length;
  }
  process.exitCode = bad ? 1 : 0;
} finally { await b.close(); }
