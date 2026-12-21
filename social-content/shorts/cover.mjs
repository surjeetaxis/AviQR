// Click-worthy 9:16 thumbnails for the Shorts, replacing the plain first-screenshot covers.
//
// Each thumbnail: the Short's hook in huge type with its last words in yellow, the app screen in a
// tilted phone with a pointing arrow and a "FREE" sticker, and the AviQR badge. The hook comes from
// render.mjs (SHORTS/CLIPS) or, for the other series, the first line of the video's description, so
// it is always in the Short's own language.
//
// Usage (from social-content/):
//   node shorts/cover.mjs                 # every video in out/videos that has a .png cover
//   node shorts/cover.mjs --lang en       # English Shorts only
//   node shorts/cover.mjs --only 05-kot b-hero-en
// Writes out/videos/<id>.thumb.jpg (1080x1920, under 2 MB as YouTube requires).
import { chromium } from '../node_modules/playwright-core/index.mjs';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { SHORTS, CLIPS } from './render.mjs';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const VIDEOS = path.join(HERE, 'out', 'videos');
const HOOKS = new Map([...SHORTS, ...CLIPS].map(s => [s.id, s.hook]));

const arg = (name) => { const i = process.argv.indexOf(name); return i < 0 ? null : process.argv.slice(i + 1).filter(a => !a.startsWith('--')); };
const only = arg('--only'), lang = arg('--lang')?.[0];

export function hookFor(id, meta) {
  if (HOOKS.has(id)) return HOOKS.get(id);
  const line = (meta.description || meta.title || '').split('\n')[0].trim();
  return line || meta.title.split(' | ')[0];
}

const esc = s => s.replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

// Last one or two words go yellow: the payoff of the hook.
function hookHtml(hook) {
  const words = hook.replace(/[.。]$/, '').split(/\s+/);
  const n = words.length <= 3 ? 1 : 2;
  return esc(words.slice(0, -n).join(' ')) + ' <span class="hi">' + esc(words.slice(-n).join(' ')) + '</span>';
}

const page_html = (hook, shot) => `<!doctype html><meta charset="utf-8"><style>
*{margin:0;box-sizing:border-box}
body{width:1080px;height:1920px;overflow:hidden;font-family:"Inter","Noto Sans","Noto Sans Devanagari","Noto Sans Tamil","Noto Sans Telugu","Noto Sans Kannada","Noto Sans Malayalam","Noto Sans Bengali","Noto Sans Gujarati","Kohinoor Devanagari","Tamil Sangam MN","Telugu Sangam MN","Kannada Sangam MN","Malayalam Sangam MN","Bangla Sangam MN","Gujarati Sangam MN",system-ui,sans-serif;
 background:radial-gradient(900px 700px at 50% 62%,#1fae84 0%,#0F6E56 38%,#06261e 75%,#020c09 100%);color:#fff;position:relative}
.rays{position:absolute;inset:0;background:repeating-conic-gradient(from 0deg at 50% 64%,rgba(255,255,255,.07) 0 6deg,transparent 6deg 18deg);mask:radial-gradient(circle at 50% 64%,#000 0,transparent 70%)}
.top{position:absolute;top:70px;left:0;right:0;display:flex;justify-content:center;gap:22px}
.pill{font-size:40px;font-weight:800;padding:14px 34px;border-radius:999px;letter-spacing:.5px}
.brand{background:#fff;color:#0F6E56}
.new{background:#ff2d2d;color:#fff;box-shadow:0 0 40px rgba(255,45,45,.7)}
.hook{position:absolute;top:190px;left:60px;right:60px;height:600px;display:flex;align-items:center;justify-content:center}
#t{width:100%;text-align:center;
 font-weight:900;line-height:1.08;letter-spacing:-1px;text-shadow:0 8px 0 rgba(0,0,0,.55),0 0 40px rgba(0,0,0,.6)}
.hi{color:#FFD400}
.phone{position:absolute;left:50%;top:840px;width:560px;height:996px;transform:translateX(-50%) rotate(-5deg);border-radius:64px;
 background:#111;padding:18px;box-shadow:0 40px 90px rgba(0,0,0,.75),0 0 0 6px rgba(255,255,255,.9)}
.phone img{width:100%;height:100%;object-fit:cover;object-position:top;border-radius:48px;display:block}
.arrow{position:absolute;left:28px;top:900px;width:230px;transform:rotate(18deg);filter:drop-shadow(0 8px 0 rgba(0,0,0,.5))}
.sticker{position:absolute;right:46px;top:930px;width:250px;height:250px;border-radius:50%;background:#FFD400;color:#111;display:flex;flex-direction:column;
 align-items:center;justify-content:center;transform:rotate(12deg);font-weight:900;box-shadow:0 14px 0 rgba(0,0,0,.45);border:8px solid #fff}
.sticker b{font-size:74px;line-height:1}.sticker i{font-style:normal;font-size:34px}
.url{position:absolute;bottom:40px;left:0;right:0;text-align:center;font-size:46px;font-weight:800;letter-spacing:1px;text-shadow:0 4px 0 rgba(0,0,0,.6)}
</style><body><div class="rays"></div>
<div class="top"><span class="pill brand">AviQR</span><span class="pill new">NEW</span></div>
<div class="hook"><div id="t">${hookHtml(hook)}</div></div>
<svg class="arrow" viewBox="0 0 200 120"><path d="M10 30 Q 110 0 160 80" stroke="#FFD400" stroke-width="18" fill="none" stroke-linecap="round"/><path d="M120 78 L168 96 L172 44" stroke="#FFD400" stroke-width="18" fill="none" stroke-linecap="round" stroke-linejoin="round"/></svg>
<div class="phone"><img src="${shot}"></div>
<div class="sticker"><b>FREE</b><i>to start</i></div>
<div class="url">aviqr.com</div>
<script>
// Largest font size at which the hook fits its box.
{ // block scope: setContent reuses the page's globals between thumbnails
  const t = document.getElementById('t');
  for (let s = 160; s >= 60; s -= 4) { t.style.fontSize = s + 'px'; if (t.scrollHeight <= 600 && t.scrollWidth <= 960) break; }
}
</script>`;

async function main() {
  let ids = fs.readdirSync(VIDEOS).filter(f => f.endsWith('.json') && !f.endsWith('.upload.json')).map(f => f.slice(0, -5));
  if (only?.length) ids = ids.filter(id => only.includes(id));
  ids = ids.filter(id => fs.existsSync(path.join(VIDEOS, id + '.png')));
  if (lang) ids = ids.filter(id => (JSON.parse(fs.readFileSync(path.join(VIDEOS, id + '.json'))).lang || 'en') === lang);
  const browser = await chromium.launch({ channel: 'chrome', headless: true });
  const page = await browser.newPage({ viewport: { width: 1080, height: 1920 } });
  for (const id of ids) {
    const meta = JSON.parse(fs.readFileSync(path.join(VIDEOS, id + '.json')));
    const shot = 'data:image/png;base64,' + fs.readFileSync(path.join(VIDEOS, id + '.png')).toString('base64');
    await page.setContent(page_html(hookFor(id, meta), shot), { waitUntil: 'load' });
    await page.screenshot({ path: path.join(VIDEOS, id + '.thumb.jpg'), type: 'jpeg', quality: 88 });
    console.log('cover', id);
  }
  await browser.close();
  console.log(`${ids.length} thumbnails written`);
}

await main();
