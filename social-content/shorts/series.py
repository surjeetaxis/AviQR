"""Voice, encode and schedule the 2027 English Shorts series (scripts in shorts/series/*.json, frames from series.mjs).

Each beat's frame stays up until its line is spoken (Google Chirp 3 HD voice, as add-voice.py), over the
generated music. Writes out/videos/<id>.mp4, .json (upload metadata) and .thumb.jpg, then with --plan links them
into out/by-date/<date>/<HHMM>-<id>.* at --per-day slots a day, mixing formats and topics so no two neighbours match.

Usage (from social-content/):
  node shorts/series.mjs && python3 shorts/series.py --jobs 6
  python3 shorts/series.py --plan --start 2027-01-24 --per-day 4
  rsync -a out/by-date/2027-* aviqr:/opt/aviqr-shorts/out/by-date/
"""
import argparse, datetime, glob, importlib.util, json, os, subprocess, tempfile
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out')
FRAMES = os.path.join(OUT, 'series')
VIDEOS = os.path.join(OUT, 'videos')
BY_DATE = os.path.join(OUT, 'by-date')
TIMES = {3: ['09:30', '15:30', '18:30'], 4: ['09:30', '13:00', '17:30', '21:30'],
         5: ['09:00', '12:30', '15:30', '18:30', '21:30'], 6: ['08:30', '11:00', '13:30', '16:30', '19:00', '21:30']}
END_LINE = 'Start free at aviqr.com. Follow for daily restaurant and hotel tips.'

spec = importlib.util.spec_from_file_location('add_voice', os.path.join(HERE, 'add-voice.py'))
av = importlib.util.module_from_spec(spec)
spec.loader.exec_module(av)


def scripts():
    out = []
    for f in sorted(glob.glob(os.path.join(HERE, 'series', '*.json'))):
        out += json.load(open(f))
    return out


def metadata(s):
    utm = f'utm_source=shorts&utm_medium=social&utm_campaign=aviqr-2027&utm_content={s["id"]}'
    lines = [s['hook'].replace('*', '')] + [b['say'] for b in s['beats']]
    kw = list(dict.fromkeys(s.get('keywords', [])))
    description = '\n'.join([
        ' '.join(lines),
        '',
        'AviQR: one platform for restaurants, cafes, cloud kitchens, hotels and food courts. QR menu and ordering, '
        'KOT, POS and GST billing, payments, loyalty, hotel PMS, booking engine and reports.',
        f'Start free (no credit card): https://aviqr.com/?{utm}',
        '',
        ' '.join('#' + ''.join(w.capitalize() if i else w.lower() for i, w in enumerate(k.split())) for k in kw[:5]),
    ])
    return {'title': f"{s['title']} | AviQR"[:95], 'description': description, 'tags': kw, 'topic': s.get('topic', 'restaurant'),
            'fmt': s.get('fmt'), 'lang': 'en', 'made_for_kids': False, 'series': 2027, 'music': True, 'voice': True}


def build(s):
    vid, d = s['id'], os.path.join(FRAMES, s['id'])
    mp4 = os.path.join(VIDEOS, vid + '.mp4')
    if os.path.exists(mp4):
        return vid
    texts = [s['hook']] + [b['say'] for b in s['beats']] + [END_LINE]
    pngs = [os.path.join(d, '0.png')] + [os.path.join(d, f'{i}.png') for i in range(1, len(s['beats']) + 1)] + [os.path.join(d, '9.png')]
    for p in pngs:
        if not os.path.exists(p):
            raise FileNotFoundError(p)
    clips = [av.speak(av.spoken(t.replace('*', '')), 'en') for t in texts]
    mins = [2.2] + [3.0] * len(s['beats']) + [3.2]
    lens = [max(m, 0.25 + len(c) / av.SR + 0.45) for m, c in zip(mins, clips)]
    lines, start = [], 0.0
    for clip, seconds in zip(clips, lens):
        lines.append((start + 0.25, clip))
        start += seconds - av.FADE_S
    total = sum(lens) - av.FADE_S * (len(lens) - 1)
    with tempfile.TemporaryDirectory() as tmp:
        wav = os.path.join(tmp, 'a.wav')
        av.write_wav(wav, av.mix(total + 0.2, sum(map(ord, vid)), lines))
        part = os.path.join(tmp, 'v.mp4')
        av.encode_stills(list(zip(pngs, lens)), wav, part)
        os.replace(part, mp4)
    subprocess.run(['cp', os.path.join(d, 'thumb.jpg'), os.path.join(VIDEOS, vid + '.thumb.jpg')], check=True)
    subprocess.run(['cp', os.path.join(d, '0.png'), os.path.join(VIDEOS, vid + '.png')], check=True)
    with open(os.path.join(VIDEOS, vid + '.json'), 'w') as fh:
        json.dump(metadata(s), fh, indent=1, ensure_ascii=False)
    return vid


def order(items):
    """Spread formats and topics: greedily pick the next script least like the last few posted."""
    left, out = list(items), []
    while left:
        recent = out[-4:]
        def score(s):
            return sum((s.get('fmt') == r.get('fmt')) * 2 + (s.get('topic') == r.get('topic')) for r in recent)
        best = min(range(len(left)), key=lambda i: (score(left[i]), i))
        out.append(left.pop(best))
    return out


def plan(start, per_day, end=None, preview=None):
    ready = [s for s in scripts() if preview or os.path.exists(os.path.join(VIDEOS, s['id'] + '.mp4'))]
    rows = []
    seasonal = [s for s in ready if s.get('date')]
    rest = order([s for s in ready if not s.get('date')])
    day = datetime.date.fromisoformat(start)
    last = datetime.date.fromisoformat(end) if end else None
    times, placed = TIMES[per_day], 0
    by_day = {}
    for s in seasonal:  # dated Shorts (festivals, events) go on their day, first slot
        by_day.setdefault(s['date'], []).append(s)
    while rest or any(d >= day.isoformat() for d in by_day):
        if last and day > last:
            break
        slots = by_day.get(day.isoformat(), [])[:per_day]
        while len(slots) < per_day and rest:
            slots.append(rest.pop(0))
        if not slots:
            day += datetime.timedelta(days=1)
            continue
        if preview:
            rows += [(day.isoformat(), t, s) for t, s in zip(times, slots)]
            placed += len(slots)
            day += datetime.timedelta(days=1)
            continue
        folder = os.path.join(BY_DATE, day.isoformat())
        os.makedirs(folder, exist_ok=True)
        for t, s in zip(times, slots):
            stem = t.replace(':', '') + '-' + s['id']
            for ext in ('.mp4', '.png', '.thumb.jpg'):
                dst = os.path.join(folder, stem + ext)
                if not os.path.exists(dst):
                    os.link(os.path.join(VIDEOS, s['id'] + ext), dst)
            m = json.load(open(os.path.join(VIDEOS, s['id'] + '.json')))
            m.update(date=day.isoformat(), time_ist=t, video=stem + '.mp4', cover=stem + '.png')
            with open(os.path.join(folder, stem + '.json'), 'w') as fh:
                json.dump(m, fh, indent=1, ensure_ascii=False)
            placed += 1
        day += datetime.timedelta(days=1)
    if preview:
        import csv
        with open(preview, 'w', newline='') as fh:
            w = csv.writer(fh)
            w.writerow(['date', 'time_ist', 'id', 'format', 'topic', 'title', 'hook'])
            for d, t, s in rows:
                w.writerow([d, t, s['id'], s.get('fmt'), s.get('topic'), s['title'], s['hook'].replace('*', '')])
    print(f'{placed} Shorts planned from {start} to {(day - datetime.timedelta(days=1)).isoformat()}, {per_day} a day')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--only', nargs='*', default=[])
    ap.add_argument('--limit', type=int)
    ap.add_argument('--jobs', type=int, default=max(1, (os.cpu_count() or 2) // 2))
    ap.add_argument('--plan', action='store_true')
    ap.add_argument('--start', default='2027-01-24')
    ap.add_argument('--end')
    ap.add_argument('--preview', metavar='CSV', help='with --plan: write the schedule to a CSV without linking anything')
    ap.add_argument('--per-day', type=int, default=4, choices=sorted(TIMES))
    a = ap.parse_args()
    if a.plan:
        return plan(a.start, a.per_day, a.end, a.preview)
    todo = [s for s in scripts() if (not a.only or s['id'] in a.only)
            and os.path.exists(os.path.join(FRAMES, s['id'], '9.png'))
            and not os.path.exists(os.path.join(VIDEOS, s['id'] + '.mp4'))]
    todo = todo[:a.limit] if a.limit else todo
    print(f'{len(todo)} Shorts to build', flush=True)
    failed = []
    with ThreadPoolExecutor(a.jobs) as ex:
        futures = {ex.submit(build, s): s['id'] for s in todo}
        for n, f in enumerate(futures, 1):
            try:
                f.result()
            except Exception as e:
                failed.append(futures[f])
                print('FAILED', futures[f], str(e)[:200], flush=True)
            if n % 25 == 0 or n == len(todo):
                print(f'{n} done', flush=True)
    if failed:
        print(f'{len(failed)} failed: {" ".join(failed[:20])}')


if __name__ == '__main__':
    main()
