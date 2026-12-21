"""Post the dated AviQR Shorts in shorts/out/by-date/ as Instagram Reels and Facebook Page Reels.

The Instagram API cannot schedule, so this posts at the slot time: run it every 30 minutes and it publishes
each video whose date and time (IST) have passed in the last --late hours. Posts are recorded per platform
in shorts/out/meta-uploaded.json, so a run never posts twice and a failed platform is retried next run.
Videos go up straight from disk (resumable upload), so they do not need a public URL.

One-time setup:
  1. An Instagram Professional (Business or Creator) account linked to a Facebook Page.
  2. developers.facebook.com: create an app (type Business) and add the "Instagram" (API setup with
     Facebook login) and "Facebook Login for Business" products.
  3. Graph API Explorer: pick the app, get a User token with the permissions pages_show_list,
     pages_read_engagement, pages_manage_posts, instagram_basic, instagram_content_publish.
  4. ssh -t aviqr 'cd /opt/aviqr-shorts && .venv/bin/python meta-upload.py --setup --app-id ID --page-id PAGE_ID'
     It asks for the token and the app secret (hidden input), swaps them for a Page token that does not
     expire and saves ~/.config/aviqr-meta/config.json.

Every 30 minutes (cron):
  .venv/bin/python meta-upload.py

Besides the Shorts it posts the full demos (reel:false) to Facebook only, as normal Page videos, and their vertical
trailers (render-trailers.py, "full" names the demo) with the demo's YouTube link. youtube:false entries are
Instagram/Facebook-only extras.

Limits: Instagram allows 100 API posts per 24 hours; this posts about 6-8.
"""
import argparse, re, datetime, glob, json, os, sys, time
import seo  # search tags and hashtags (seo.py beside this file)

SHORTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out')
CONFIG = os.path.expanduser('~/.config/aviqr-meta')
GRAPH = 'https://graph.facebook.com/v26.0'
GRAPH_VIDEO = 'https://graph-video.facebook.com/v26.0'
YOUTUBE = 'https://www.youtube.com/@aviqros'
RUPLOAD = 'https://rupload.facebook.com'
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
PLATFORMS = ('instagram', 'facebook')
# A reply prompt per language ("DEMO" stays in Latin so replies are easy to spot) and the follow line from i18n _end.
ASK = {
    'en': "Want this for your restaurant or hotel? Comment DEMO and we'll show you \U0001F447",
    'hi': 'अपने रेस्टोरेंट या होटल के लिए चाहिए? कमेंट में DEMO लिखें, हम दिखाएँगे \U0001F447',
    'ta': 'உங்கள் உணவகம் அல்லது ஹோட்டலுக்கு வேண்டுமா? கமெண்டில் DEMO என்று எழுதுங்கள், நாங்கள் காட்டுகிறோம் \U0001F447',
    'te': 'మీ రెస్టారెంట్ లేదా హోటల్‌కు కావాలా? కామెంట్‌లో DEMO అని రాయండి, మేము చూపిస్తాము \U0001F447',
    'kn': 'ನಿಮ್ಮ ರೆಸ್ಟೋರೆಂಟ್ ಅಥವಾ ಹೋಟೆಲ್‌ಗೆ ಬೇಕೆ? ಕಾಮೆಂಟ್‌ನಲ್ಲಿ DEMO ಎಂದು ಬರೆಯಿರಿ, ನಾವು ತೋರಿಸುತ್ತೇವೆ \U0001F447',
    'ml': 'നിങ്ങളുടെ റെസ്റ്റോറന്റിനോ ഹോട്ടലിനോ വേണോ? കമന്റിൽ DEMO എന്ന് എഴുതൂ, ഞങ്ങൾ കാണിച്ചുതരാം \U0001F447',
    'bn': 'আপনার রেস্তোরাঁ বা হোটেলের জন্য চান? কমেন্টে DEMO লিখুন, আমরা দেখিয়ে দেব \U0001F447',
    'mr': 'तुमच्या रेस्टॉरंट किंवा हॉटेलसाठी हवे आहे? कमेंटमध्ये DEMO लिहा, आम्ही दाखवू \U0001F447',
    'gu': 'તમારા રેસ્ટોરન્ટ કે હોટેલ માટે જોઈએ છે? કમેન્ટમાં DEMO લખો, અમે બતાવીશું \U0001F447',
}
FOLLOW = {
    'en': 'Follow for a new feature every day', 'hi': 'हर दिन एक नया फ़ीचर देखने के लिए फ़ॉलो करें',
    'ta': 'தினமும் ஒரு புதிய அம்சத்திற்கு ஃபாலோ செய்யுங்கள்', 'te': 'రోజుకో కొత్త ఫీచర్ కోసం ఫాలో అవ్వండి',
    'kn': 'ದಿನಕ್ಕೊಂದು ಹೊಸ ವೈಶಿಷ್ಟ್ಯಕ್ಕಾಗಿ ಫಾಲೋ ಮಾಡಿ', 'ml': 'ദിവസവും ഒരു പുതിയ ഫീച്ചറിനായി ഫോളോ ചെയ്യൂ',
    'bn': 'প্রতিদিন নতুন ফিচারের জন্য ফলো করুন', 'mr': 'रोज नव्या फीचरसाठी फॉलो करा', 'gu': 'રોજ નવા ફીચર માટે ફૉલો કરો',
}
EXTRA_TAGS = '#restaurantowner #restaurantbusiness #hotelmanagement'


def api(method, path, **params):
    import requests
    r = requests.request(method, path if path.startswith('http') else f'{GRAPH}/{path}', data=params if method == 'POST' else None,
                         params=params if method == 'GET' else None, timeout=120)
    body = r.json()
    if 'error' in body:
        raise RuntimeError(f"{path}: {body['error'].get('message')}")
    return body


def push(url, token, video):
    """Send the whole file to a rupload.facebook.com upload URL."""
    import requests
    with open(video, 'rb') as fh:
        r = requests.post(url, data=fh, timeout=600, headers={
            'Authorization': f'OAuth {token}', 'offset': '0', 'file_size': str(os.path.getsize(video))})
    if not r.ok:
        raise RuntimeError(f'upload failed: {r.status_code} {r.text[:300]}')


def instagram(cfg, video, caption):
    token, ig = cfg['page_token'], cfg['ig_user_id']
    box = api('POST', f'{ig}/media', media_type='REELS', upload_type='resumable', caption=caption,
              share_to_feed='true', access_token=token)['id']
    push(f'{RUPLOAD}/ig-api-upload/v26.0/{box}', token, video)
    for _ in range(60):  # Instagram transcodes before it will publish
        status = api('GET', box, fields='status_code,status', access_token=token)
        if status['status_code'] == 'FINISHED':
            break
        if status['status_code'] == 'ERROR':
            raise RuntimeError(f"Instagram processing failed: {status.get('status')}")
        time.sleep(10)
    else:
        raise RuntimeError('Instagram processing timed out')
    try:
        return api('POST', f'{ig}/media_publish', creation_id=box, access_token=token)['id']
    except RuntimeError:
        # media_publish sometimes errors after the Reel went live; retrying then posts it twice.
        time.sleep(20)
        if api('GET', box, fields='status_code', access_token=token)['status_code'] == 'PUBLISHED':
            return box
        raise


def instagram_with_copy(cfg, video, caption, name):
    """Instagram sometimes rejects a file with ProcessingFailedError on every try, while an identical-looking file passes.
    A re-encoded copy in out/alt/<name>.mp4 (made by firstwords' scripts/alt-encode.py: constant frame rate, 48 kHz
    stereo) is then tried straight away."""
    try:
        return instagram(cfg, video, caption)
    except RuntimeError as e:
        alt = os.path.join(SHORTS, 'alt', f'{name}.mp4')
        if 'ProcessingFailed' not in str(e) or not os.path.exists(alt):
            raise
        print(f'instagram rejected {name}, trying the re-encoded copy')
        return instagram(cfg, alt, caption)


def facebook(cfg, video, caption):
    token, page = cfg['page_token'], cfg['page_id']
    start = api('POST', f'{page}/video_reels', upload_phase='start', access_token=token)
    push(start['upload_url'], token, video)
    api('POST', f'{page}/video_reels', upload_phase='finish', video_id=start['video_id'], video_state='PUBLISHED',
        description=caption, access_token=token)
    return start['video_id']


def facebook_video(cfg, video, m):
    """A full demo as a normal Facebook Page video (Reels are capped at 90 seconds there), sent in chunks."""
    import requests
    token, size = cfg['page_token'], os.path.getsize(video)
    url = f"{GRAPH_VIDEO}/{cfg['page_id']}/videos"
    start = api('POST', url, upload_phase='start', file_size=size, access_token=token)
    session, offset, end = start['upload_session_id'], int(start['start_offset']), int(start['end_offset'])
    with open(video, 'rb') as fh:
        while offset < end:
            fh.seek(offset)
            r = requests.post(url, data={'upload_phase': 'transfer', 'upload_session_id': session, 'start_offset': offset,
                                         'access_token': token}, files={'video_file_chunk': ('chunk', fh.read(end - offset))},
                              timeout=600)
            body = r.json()
            if 'error' in body:
                raise RuntimeError(f"transfer: {body['error'].get('message')}")
            offset, end = int(body['start_offset']), int(body['end_offset'])
    api('POST', url, upload_phase='finish', upload_session_id=session, title=m['title'][:255],
        description=m['description'][:5000], access_token=token)
    return start['video_id']


def youtube_link(m):
    """https://youtu.be/<id> of the demo a trailer points to, once the YouTube uploader has sent it."""
    path = os.path.join(SHORTS, 'uploaded.json')
    entry = json.load(open(path)).get(m.get('full', '')) if os.path.exists(path) and m.get('full') else None
    return f"https://youtu.be/{entry['id']}" if entry else YOUTUBE


def make_caption(m):
    """Title, a DEMO reply prompt and the description in the Short's language, plus a follow line."""
    lang = m.get('lang') if m.get('lang') in ASK else 'en'
    description = seo.description(seo.vid_of(m.get('video', 'x.mp4')[:-4]), m, platform='instagram')
    watch = f"\u25B6 {youtube_link(m)}" if m.get('full') else None
    return '\n\n'.join(p for p in (m['title'], watch, ASK[lang], description, f"{FOLLOW[lang]} \u00B7 aviqr.com") if p)[:2200]


def due(late, ledger, start=None):
    """(metadata path, platforms still to post) for slots on or after `start` that passed within the last `late` hours, oldest first."""
    now = datetime.datetime.now(IST)
    out = []
    for meta in sorted(glob.glob(os.path.join(SHORTS, 'by-date', '*', '*.json'))):
        date = os.path.basename(os.path.dirname(meta))
        if start and date < start:
            continue
        hhmm = os.path.basename(meta)[:4]
        when = datetime.datetime.fromisoformat(f'{date}T{hhmm[:2]}:{hhmm[2:]}:00').replace(tzinfo=IST)
        # Full demos (reel:false) are not Reels: they go to Facebook as normal Page videos.
        m = json.load(open(meta))
        found = re.search(r'-(en|hi|ta|te|kn|ml|bn|mr|gu)\.json$', meta)
        if (m.get('lang') or (found.group(1) if found else 'en')) != 'en':
            continue  # English only since 2026-12-16
        platforms = PLATFORMS if m.get('reel', True) else ('facebook',)
        todo = [p for p in platforms if p not in ledger.get(os.path.relpath(meta, SHORTS), {})]
        if now - datetime.timedelta(hours=late) <= when <= now and todo:
            out.append((meta, todo))
    return out


def setup(a):
    import getpass
    token = getpass.getpass('Graph API Explorer user token: ').strip()
    secret = a.app_secret or getpass.getpass('App secret: ').strip()
    user = api('GET', 'oauth/access_token', grant_type='fb_exchange_token', client_id=a.app_id,
               client_secret=secret, fb_exchange_token=token)['access_token']
    # A Page token fetched with a long-lived user token does not expire.
    fields = 'id,name,access_token,instagram_business_account'
    if a.page_id:  # me/accounts can leave out Pages that are tied to a business, so ask for the Page itself
        pages = [api('GET', a.page_id, fields=fields, access_token=user)]
    else:
        pages = api('GET', 'me/accounts', fields=fields, access_token=user)['data']
        pages = [p for p in pages if not a.page or p['name'].lower() == a.page.lower()]
    if len(pages) != 1:
        sys.exit('Pick one Page with --page: ' + ', '.join(p['name'] for p in pages) if pages
                 else 'No matching Facebook Page; pass its ID with --page-id.')
    page = pages[0]
    if 'access_token' not in page:
        sys.exit(f"No Page token for {page['name']}: the token's user needs full control of the Page.")
    if 'instagram_business_account' not in page:
        sys.exit(f"Page {page['name']} has no linked Instagram Professional account.")
    cfg = {'page_id': page['id'], 'page_name': page['name'], 'page_token': page['access_token'],
           'ig_user_id': page['instagram_business_account']['id']}
    ig = api('GET', cfg['ig_user_id'], fields='username', access_token=cfg['page_token'])['username']
    os.makedirs(CONFIG, exist_ok=True)
    path = os.path.join(CONFIG, 'config.json')
    with open(path, 'w') as fh:
        json.dump(cfg, fh, indent=1)
    os.chmod(path, 0o600)
    print(f"Saved {path}: Facebook Page {page['name']}, Instagram @{ig}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--setup', action='store_true', help='save a non-expiring Page token; asks for a Graph API Explorer user token')
    ap.add_argument('--app-id')
    ap.add_argument('--app-secret', help='asked for when left out')
    ap.add_argument('--page', help='Facebook Page name, if the account manages several')
    ap.add_argument('--page-id', help='Facebook Page ID, for a Page that me/accounts does not list')
    ap.add_argument('--late', type=float, default=6, help='still post a slot missed by up to this many hours')
    ap.add_argument('--from', dest='start', metavar='YYYY-MM-DD', help='never post slots dated before this')
    ap.add_argument('--only', choices=PLATFORMS, help='post to one platform only')
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()
    if a.setup:
        if not a.app_id:
            sys.exit('--setup needs --app-id')
        return setup(a)
    # One run at a time: an overlapping run would post the same slot again before the ledger is written.
    import fcntl
    lock = open(os.path.join(SHORTS, '.meta-upload.lock'), 'w')
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        sys.exit('Another meta-upload run is in progress.')
    ledger_path = os.path.join(SHORTS, 'meta-uploaded.json')
    ledger = json.load(open(ledger_path)) if os.path.exists(ledger_path) else {}
    todo = due(a.late, ledger, a.start)
    if a.dry_run:
        for meta, platforms in todo:
            print(f"{os.path.relpath(meta, SHORTS)} -> {', '.join(platforms)}")
        return
    path = os.path.join(CONFIG, 'config.json')
    if not os.path.exists(path):
        sys.exit(f'Missing {path}: run meta-upload.py --setup first.')
    cfg = json.load(open(path))
    failed = 0
    for meta, platforms in todo:
        m = json.load(open(meta))
        video = os.path.join(os.path.dirname(meta), m['video'])
        caption = make_caption(m)
        for platform in platforms:
            if a.only and platform != a.only:
                continue
            try:
                if not m.get('reel', True):
                    post_id = facebook_video(cfg, video, m)
                elif platform == 'instagram':
                    post_id = instagram_with_copy(cfg, video, caption, os.path.basename(meta)[5:-5])
                else:
                    post_id = facebook(cfg, video, caption)
            except Exception as e:
                failed += 1
                print(f'{platform} failed for {os.path.basename(meta)[:-5]}: {e}')
                continue
            ledger.setdefault(os.path.relpath(meta, SHORTS), {})[platform] = {
                'id': post_id, 'posted': datetime.datetime.now(IST).isoformat(timespec='seconds')}
            with open(ledger_path, 'w') as fh:
                json.dump(ledger, fh, indent=1)
            print(f'{platform}: posted {os.path.basename(meta)[:-5]} -> {post_id}')
    sys.exit(1 if failed else 0)


if __name__ == '__main__':
    main()
