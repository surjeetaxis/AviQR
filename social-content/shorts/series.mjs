// Frames for the 2027 English Shorts series (scripts in shorts/series/*.json), drawn with Chrome.
//
// A script is { id, fmt, hook, beats: [{ say, text, screen? }], cta?, title, keywords, topic }.
// Each Short becomes: a hook frame (thumbnail style), one frame per beat (big on-screen text, plus the app
// screen when the beat names one), and an end frame. series.py then voices and encodes them.
// Screens are the English captures in out/shots2 (<flow>-en-<n>.png, named "<flow>-<n>") and the website
// captures in out/shots (<NN>-<slug>-<n>.png, named "w<NN>-<n>"). Their burned-in caption bar sits near the
// bottom, so only the top of each screen is shown.
//
// Usage (from social-content/):
//   node shorts/series.mjs                 # every script without frames yet
//   node shorts/series.mjs --only y0001 y0002 --force
// Writes out/series/<id>/{0,1..n,9}.png and out/series/<id>/thumb.jpg.
import { chromium } from '../node_modules/playwright-core/index.mjs';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const OUT = path.join(HERE, 'out');
const FRAMES = path.join(OUT, 'series');
const SCRIPTS = path.join(HERE, 'series');

const argv = process.argv.slice(2);
const onlyAt = argv.indexOf('--only');
const only = onlyAt >= 0 ? argv.slice(onlyAt + 1).filter(a => !a.startsWith('--')) : [];
const force = argv.includes('--force');

const web = fs.readdirSync(path.join(OUT, 'shots'));
export function screenFile(name) {
  const w = /^w(\d\d)-(\d)$/.exec(name);
  if (w) {
    const f = web.find(x => x.startsWith(w[1] + '-') && x.endsWith(`-${w[2]}.png`));
    return f ? path.join(OUT, 'shots', f) : null;
  }
  const m = /^(.+)-(\d)$/.exec(name);
  const p = m && path.join(OUT, 'shots2', `${m[1]}-en-${m[2]}.png`);
  return p && fs.existsSync(p) ? p : null;
}

export function loadScripts() {
  const all = [];
  for (const f of fs.readdirSync(SCRIPTS).filter(f => f.endsWith('.json')).sort())
    for (const s of JSON.parse(fs.readFileSync(path.join(SCRIPTS, f)))) all.push({ ...s, file: f });
  return all;
}

const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
// *words* in a script go yellow; without any, the last one or two words do.
function hi(text) {
  if (/\*[^*]+\*/.test(text)) return esc(text).replace(/\*([^*]+)\*/g, '<span class="hi">$1</span>');
  const words = text.replace(/[.。]$/, '').split(/\s+/);
  const n = words.length <= 3 ? 1 : 2;
  return esc(words.slice(0, -n).join(' ')) + ' <span class="hi">' + esc(words.slice(-n).join(' ')) + '</span>';
}
const plain = t => String(t).replace(/\*/g, '');

const LABEL = {
  mistake: 'MISTAKE', tip: 'TIP', myth: 'MYTH vs FACT', math: 'DO THE MATH', pov: 'POV', vs: 'OLD WAY vs NEW WAY',
  checklist: 'CHECKLIST', story: 'TRUE TO LIFE', season: 'THIS SEASON', hotel: 'HOTEL TIP', howto: 'HOW TO', quiz: 'QUICK QUIZ',
  feature: 'FEATURE', stat: 'DID YOU KNOW',
};

const BASE_CSS = `*{margin:0;box-sizing:border-box}
body{width:1080px;height:1920px;overflow:hidden;color:#fff;position:relative;
 font-family:"Inter",-apple-system,"Helvetica Neue",system-ui,sans-serif;
 background:radial-gradient(900px 800px at 50% 40%,#1a9c76 0%,#0F6E56 40%,#06261e 78%,#020c09 100%)}
.rays{position:absolute;inset:0;background:repeating-conic-gradient(from 0deg at 50% 40%,rgba(255,255,255,.06) 0 6deg,transparent 6deg 18deg);mask:radial-gradient(circle at 50% 40%,#000 0,transparent 70%)}
.hi{color:#FFD400}
.top{position:absolute;top:80px;left:0;right:0;display:flex;justify-content:center;gap:20px}
.pill{font-size:38px;font-weight:800;padding:12px 30px;border-radius:999px;letter-spacing:1px}
.brand{background:#fff;color:#0F6E56}.lab{background:#FFD400;color:#111}.new{background:#ff2d2d;color:#fff;box-shadow:0 0 40px rgba(255,45,45,.7)}
.big{font-weight:900;line-height:1.08;letter-spacing:-1px;text-align:center;text-shadow:0 8px 0 rgba(0,0,0,.5),0 0 40px rgba(0,0,0,.55)}
.bar{position:absolute;left:0;bottom:0;height:16px;background:#FFD400}
.url{position:absolute;bottom:60px;left:0;right:0;text-align:center;font-size:44px;font-weight:800;letter-spacing:1px;text-shadow:0 4px 0 rgba(0,0,0,.6)}`;

const FIT = (id, w, h, max, min) => `<script>{const t=document.getElementById('${id}');for(let s=${max};s>=${min};s-=4){t.style.fontSize=s+'px';if(t.scrollHeight<=${h}&&t.scrollWidth<=${w})break;}}</script>`;
const img = p => 'data:image/png;base64,' + fs.readFileSync(p).toString('base64');

// The first frame doubles as the thumbnail: hook in huge type, a tilted phone, a FREE sticker.
function hookPage(s, shot) {
  const phone = shot ? `<div class="phone"><img src="${img(shot)}"></div>
<svg class="arrow" viewBox="0 0 200 120"><path d="M10 30 Q 110 0 160 80" stroke="#FFD400" stroke-width="18" fill="none" stroke-linecap="round"/><path d="M120 78 L168 96 L172 44" stroke="#FFD400" stroke-width="18" fill="none" stroke-linecap="round" stroke-linejoin="round"/></svg>
<div class="sticker"><b>FREE</b><i>to start</i></div>` : '';
  const box = shot ? 'top:190px;height:620px' : 'top:330px;height:1180px';
  return `<!doctype html><meta charset="utf-8"><style>${BASE_CSS}
.hook{position:absolute;${box};left:60px;right:60px;display:flex;align-items:center;justify-content:center}
#t{width:100%}
.phone{position:absolute;left:50%;top:850px;width:560px;height:996px;transform:translateX(-50%) rotate(-5deg);border-radius:64px;background:#111;padding:18px;box-shadow:0 40px 90px rgba(0,0,0,.75),0 0 0 6px rgba(255,255,255,.9)}
.phone img{width:100%;height:100%;object-fit:cover;object-position:top;border-radius:48px;display:block}
.arrow{position:absolute;left:28px;top:910px;width:230px;transform:rotate(18deg);filter:drop-shadow(0 8px 0 rgba(0,0,0,.5))}
.sticker{position:absolute;right:46px;top:940px;width:250px;height:250px;border-radius:50%;background:#FFD400;color:#111;display:flex;flex-direction:column;align-items:center;justify-content:center;transform:rotate(12deg);font-weight:900;box-shadow:0 14px 0 rgba(0,0,0,.45);border:8px solid #fff}
.sticker b{font-size:74px;line-height:1}.sticker i{font-style:normal;font-size:34px}
</style><body><div class="rays"></div>
<div class="top"><span class="pill brand">AviQR</span><span class="pill ${s.fmt === 'feature' ? 'new' : 'lab'}">${esc(LABEL[s.fmt] || 'NEW')}</span></div>
<div class="hook"><div id="t" class="big">${hi(s.hook)}</div></div>${phone}
${shot ? '' : '<div class="url">aviqr.com</div>'}
${FIT('t', 960, shot ? 620 : 1180, shot ? 160 : 190, 64)}`;
}

function beatPage(s, b, i, n, shot) {
  const label = s.fmt === 'mistake' ? `MISTAKE #${i + 1}` : s.fmt === 'tip' || s.fmt === 'checklist' ? `${LABEL[s.fmt]} ${i + 1}/${n}` : (LABEL[s.fmt] || '');
  const head = `<div class="top"><span class="pill brand">AviQR</span>${label ? `<span class="pill lab">${esc(label)}</span>` : ''}</div>`;
  const prog = `<div class="bar" style="width:${Math.round(1080 * (i + 1) / (n + 1))}px"></div>`;
  if (!shot) return `<!doctype html><meta charset="utf-8"><style>${BASE_CSS}
.box{position:absolute;top:260px;bottom:220px;left:70px;right:70px;display:flex;align-items:center;justify-content:center}#t{width:100%}
</style><body><div class="rays"></div>${head}<div class="box"><div id="t" class="big">${hi(b.text)}</div></div>${prog}<div class="url">aviqr.com</div>
${FIT('t', 940, 1440, 170, 64)}`;
  return `<!doctype html><meta charset="utf-8"><style>${BASE_CSS}
.box{position:absolute;top:190px;height:440px;left:60px;right:60px;display:flex;align-items:center;justify-content:center}#t{width:100%}
.shot{position:absolute;top:680px;left:90px;right:90px;height:1180px;border-radius:44px;overflow:hidden;background:#fff;box-shadow:0 30px 80px rgba(0,0,0,.7),0 0 0 6px rgba(255,255,255,.9)}
.shot img{width:100%;display:block}
</style><body><div class="rays"></div>${head}<div class="box"><div id="t" class="big">${hi(b.text)}</div></div>
<div class="shot"><img src="${img(shot)}"></div>${prog}
${FIT('t', 960, 440, 130, 56)}`;
}

function endPage(s) {
  return `<!doctype html><meta charset="utf-8"><style>${BASE_CSS}
body{display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;padding:0 80px}
.logo{font-size:76px;font-weight:900;background:#fff;color:#0F6E56;padding:12px 44px;border-radius:26px;margin-bottom:80px}
h1{font-size:104px;line-height:1.12;font-weight:900}
p{font-size:48px;margin-top:44px;opacity:.95;line-height:1.35}
.f{position:absolute;bottom:170px;left:60px;right:60px;font-size:44px;font-weight:800;color:#111;background:#FFD400;padding:22px;border-radius:24px}
</style><body><div class="rays"></div><div class="logo">AviQR</div><h1>Start <span class="hi">free</span> at aviqr.com</h1>
<p>${esc(plain(s.cta || 'No credit card. Live in under 10 minutes.'))}</p><div class="f">Follow for daily restaurant &amp; hotel tips</div>`;
}

export function validate(s) {
  const errs = [];
  if (!/^y\d{4}$/.test(s.id || '')) errs.push('id');
  if (!s.hook || s.hook.length > 70) errs.push('hook');
  if (!Array.isArray(s.beats) || s.beats.length < 2 || s.beats.length > 6) errs.push('beats');
  for (const b of s.beats || []) {
    if (!b.say || !b.text) errs.push('beat text');
    if (b.screen && !screenFile(b.screen)) errs.push('screen ' + b.screen);
  }
  if (!s.title || s.title.length > 80) errs.push('title');
  return errs;
}

async function main() {
  let scripts = loadScripts();
  if (only.length) scripts = scripts.filter(s => only.includes(s.id));
  const bad = scripts.map(s => [s.id, validate(s)]).filter(([, e]) => e.length);
  if (bad.length) console.log('skipping invalid:', bad.slice(0, 20).map(([id, e]) => `${id} (${e.join(', ')})`).join('; '));
  const okIds = new Set(scripts.map(s => s.id).filter(id => !bad.some(([b]) => b === id)));
  scripts = scripts.filter(s => okIds.has(s.id) && (force || !fs.existsSync(path.join(FRAMES, s.id, '9.png'))));
  console.log(`${scripts.length} Shorts to draw`);
  const browser = await chromium.launch({ channel: 'chrome', headless: true });
  const page = await browser.newPage({ viewport: { width: 1080, height: 1920 } });
  const shoot = async (html, file, opts = {}) => {
    await page.setContent(html, { waitUntil: 'load' });
    await page.screenshot({ path: file, ...opts });
  };
  let n = 0;
  for (const s of scripts) {
    const dir = path.join(FRAMES, s.id);
    fs.mkdirSync(dir, { recursive: true });
    const firstShot = s.beats.map(b => b.screen && screenFile(b.screen)).find(Boolean);
    await shoot(hookPage(s, firstShot), path.join(dir, '0.png'));
    await shoot(hookPage(s, firstShot), path.join(dir, 'thumb.jpg'), { type: 'jpeg', quality: 88 });
    for (const [i, b] of s.beats.entries())
      await shoot(beatPage(s, b, i, s.beats.length, b.screen && screenFile(b.screen)), path.join(dir, `${i + 1}.png`));
    await shoot(endPage(s), path.join(dir, '9.png'));
    if (++n % 25 === 0) console.log(`${n} drawn (${s.id})`);
  }
  await browser.close();
  console.log(`${n} Shorts drawn`);
}

if (process.argv[1] && fileURLToPath(import.meta.url) === path.resolve(process.argv[1])) await main();
