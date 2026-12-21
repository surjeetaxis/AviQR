"""Put the designed thumbnails (cover.mjs) on Shorts that are already on YouTube.

Reads the server's ledger out/uploaded.json, finds out/thumbs/<id>.thumb.jpg for each uploaded Short and
calls thumbnails.set with the uploader's own token (~/.config/aviqr-youtube). Done videos are marked
"thumb": "v2" in the ledger, so a run never sets one twice and the next run carries on.

Quota: thumbnails.set costs 50 of the 10,000 daily units, so --max defaults to 150 a run (7,500 units),
leaving room for the daily uploads. Run it once a day until it reports none left.

  .venv/bin/python youtube-upload.py --dry-run     # (unchanged) check the token still works
  .venv/bin/python set-thumbnails.py --dry-run
  .venv/bin/python set-thumbnails.py [--max 150] [--newest-first]
"""
import argparse, importlib.util, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('yt', os.path.join(HERE, 'youtube-upload.py'))
yt = importlib.util.module_from_spec(spec)
spec.loader.exec_module(yt)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--max', type=int, default=150, help='thumbnails per run (API quota)')
    ap.add_argument('--newest-first', action='store_true', help='start with the latest uploads (they get the most views)')
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()
    ledger_path = os.path.join(yt.SHORTS, 'uploaded.json')
    ledger = json.load(open(ledger_path))
    todo = []
    for key, entry in ledger.items():
        if entry.get('thumb') == 'v2' or 'id' not in entry:
            continue
        stem = os.path.basename(key)[:-5]
        vid = stem.split('-', 1)[1] if stem[:4].isdigit() else stem
        thumb = os.path.join(yt.SHORTS, 'thumbs', vid + '.thumb.jpg')
        if os.path.exists(thumb):
            todo.append((key, entry, thumb))
    todo.sort(key=lambda t: t[1].get('uploaded', ''), reverse=a.newest_first)
    left = len(todo)
    todo = todo[:a.max]
    if a.dry_run:
        for key, entry, thumb in todo:
            print(f"{entry['id']}  {os.path.basename(thumb)}")
        print(f'{len(todo)} would be set now, {left} without the new thumbnail in all')
        return
    from googleapiclient.discovery import build
    from googleapiclient.errors import HttpError
    from googleapiclient.http import MediaFileUpload
    youtube = build('youtube', 'v3', credentials=yt.credentials(False), cache_discovery=False)
    done = 0
    for key, entry, thumb in todo:
        try:
            youtube.thumbnails().set(videoId=entry['id'], media_body=MediaFileUpload(thumb, mimetype='image/jpeg')).execute()
        except HttpError as e:
            if e.resp.status == 403 and 'quota' in str(e).lower():
                print('daily quota used up: run again tomorrow')
                break
            print(f"  {entry['id']}: skipped ({e.reason})")
            continue
        entry['thumb'] = 'v2'
        done += 1
        with open(ledger_path, 'w') as fh:
            json.dump(ledger, fh, indent=1)
        print(f"thumbnail set https://youtu.be/{entry['id']}")
    print(f'{done} set, {left - done} left')


if __name__ == '__main__':
    sys.exit(main())
