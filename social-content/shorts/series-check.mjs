// Check series script files: node shorts/series-check.mjs [files…]  (default: every shorts/series/*.json)
import fs from 'node:fs';
import path from 'node:path';
import { screenFile } from './series.mjs';
const dir = path.join(path.dirname(new URL(import.meta.url).pathname), 'series');
const files = process.argv.slice(2).length ? process.argv.slice(2) : fs.readdirSync(dir).filter(f => f.endsWith('.json')).map(f => path.join(dir, f));
const FMTS = ['mistake', 'tip', 'myth', 'math', 'pov', 'vs', 'checklist', 'story', 'season', 'hotel', 'howto', 'quiz', 'feature', 'stat'];
const TOPICS = ['restaurant', 'hotel', 'foodcourt', 'chain'];
const BANNED = /petpooja|posist|zomato pos|dotpe|rista|eazydiner|ezee|stayflexi|djubo|hotelogix|guarantee|₹\s*\d+\s*\/\s*month|per month plan|#1 |number one/i;
const seen = new Map(); let total = 0, bad = 0;
for (const f of files) {
  let list;
  try { list = JSON.parse(fs.readFileSync(f)); } catch (e) { console.log(`${f}: not valid JSON: ${e.message}`); bad++; continue; }
  for (const s of list) {
    total++;
    const e = [];
    if (!/^y\d{4}$/.test(s.id || '')) e.push('id must be y + 4 digits');
    if (seen.has(s.id)) e.push('duplicate id (also in ' + seen.get(s.id) + ')');
    seen.set(s.id, path.basename(f));
    if (!FMTS.includes(s.fmt)) e.push('fmt');
    if (!TOPICS.includes(s.topic)) e.push('topic');
    if (!s.hook || s.hook.replace(/\*/g, '').length > 60) e.push('hook missing or > 60 chars');
    if (!s.title || s.title.length > 70) e.push('title missing or > 70 chars');
    if (!Array.isArray(s.keywords) || s.keywords.length < 4) e.push('keywords < 4');
    if (s.date && !/^2027-\d\d-\d\d$/.test(s.date)) e.push('date');
    if (!Array.isArray(s.beats) || s.beats.length < 3 || s.beats.length > 5) e.push('beats must be 3-5');
    for (const b of s.beats || []) {
      if (!b.say || b.say.length > 210) e.push('say missing or > 210 chars');
      if (!b.text || b.text.replace(/\*/g, '').length > 60) e.push('text missing or > 60 chars');
      if (b.screen && !screenFile(b.screen)) e.push('unknown screen ' + b.screen);
    }
    const all = JSON.stringify(s);
    if (BANNED.test(all)) e.push('banned word: ' + all.match(BANNED)[0]);
    if (e.length) { bad++; console.log(`${s.id}: ${[...new Set(e)].join('; ')}`); }
  }
}
console.log(`${total} scripts, ${bad} with problems`);
process.exit(bad ? 1 : 0);
