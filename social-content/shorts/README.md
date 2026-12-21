# AviQR Shorts

Vertical (1080×1920) feature Shorts for YouTube Shorts, Instagram Reels and Facebook Reels, one a day.

- **Website Shorts (01–30):** phone-size screenshots of public aviqr.com pages and the public Spice Route demo menu, with a hook card, captions quoted from the site, and a "Start free" end card. No login, nothing written to production, no rupee pricing.
- **Product clips (31–47):** cut from the logged-in demo recordings in `../youtube/out/final` (owner dashboard, kitchen, POS codes, hotel, food court, multi-outlet, staff roles, customer ordering), shown on a blurred backdrop with the hook above.

## Render

```sh
cd social-content
npm install
node shorts/render.mjs --start 2026-10-19            # everything, then the posting plan
node shorts/render.mjs --only 05 31                  # re-render some
node shorts/render.mjs --plan-only --start 2026-11-01  # re-plan without rendering
```

Needs Chrome and ffmpeg. Output (git-ignored): `shorts/out/videos/` and `shorts/out/by-date/<date>/1200-<id>.{mp4,png,json}`, alternating website Shorts and product clips. Default posting time is 12:00 IST (`--time`).

**Sound:** the Shorts and demos are rendered with a silent track. After planning, `python3 shorts/add-music.py --from <first date>` replaces it with generated background music (needs numpy; the video is copied, not re-encoded) and marks each JSON `"music": true`. Then rsync `by-date/` to the server again.

**Voice:** `add-voice.py --from <date> --skip-uploaded <server uploaded.json>` gives every planned Short a narrator in its own language (Google Cloud Text-to-Speech, Chirp 3 HD voice `Kore`, `<lang>-IN`): the hook, each caption and the end line ("Start free at aviqr.com. Follow for a new feature every day", from `i18n/<lang>.json` `_end`), over the generated music, which ducks under the voice. Screen Shorts are re-encoded from their screenshots so each screen stays up until its line ends; product clips keep their footage. Lines are cached in `~/.cache/aviqr-voice/`. It uses Application Default Credentials on the `aviqr-uploader-512005` project (which has billing): `gcloud auth application-default login` as surjeetcse, then `gcloud auth application-default set-quota-project aviqr-uploader-512005`. Each JSON gets `"voice": true`.

**Trailers:** `render-trailers.py --from <date>` makes a vertical trailer (first 55 s plus the spoken end card) of each planned full demo and links it into `by-date/` as `1700-trailer-<demo>` with `youtube: false`, so it only goes to Instagram and Facebook, with the demo's YouTube link in the caption. `--plan-only` relinks after a replan.

**English only (since 2026-12-16):** both uploaders skip any Short whose `lang` (or `-hi`, `-ta`… file suffix) is not English, and `plan.mjs --langs en` plans English Shorts only, so there is one every slot instead of a gap.

**Thumbnails:** `node shorts/cover.mjs [--lang en] [--only <id>…]` draws a click-worthy 9:16 thumbnail for each Short (the hook in huge type with the payoff words in yellow, the app screen in a tilted phone, a FREE sticker) as `out/videos/<id>.thumb.jpg`. `plan.mjs` links it into `by-date/` as the cover; the uploader also looks in `out/thumbs/<id>.thumb.jpg`. For Shorts already on YouTube, rsync `out/videos/*.thumb.jpg` to the server's `out/thumbs/` and run `set-thumbnails.py` (150 a day, the API quota).

## Publish (AviQR server)

`youtube-upload.py` and `meta-upload.py` are the FirstWords uploaders, pointed at `shorts/out/` and their own config folders (`~/.config/aviqr-youtube`, `~/.config/aviqr-meta`). On the server they live in `/opt/aviqr-shorts/` with a `.venv` (`google-api-python-client google-auth-oauthlib requests`) and the rendered `out/by-date/` copied up with rsync.

- YouTube: channel on aviqradmin@gmail.com. Its own Google Cloud project (the FirstWords project's quota is used up by FirstWords). `--auth` once on a machine with a browser, then copy `token.json` up. Cron daily, `--ahead 2`.
- Full demos (`reel: false`) go to Facebook only, as normal Page videos sent in chunks; `youtube: false` entries (the trailers) are skipped by the YouTube uploader.
- Instagram @aviqr and the Aviqr Facebook Page (ID 1306724499192298): `meta-upload.py --setup --app-id <id> --page-id 1306724499192298` on the server. Cron every 30 minutes. Instagram downloads each Reel from `https://aviqr.com/ig-media/<random>.mp4`: the uploader hard-links the file into `out/ig-media/` only while Instagram fetches it (the direct upload route started rejecting most Reels over ~20 s in November 2026).

The server's `uploaded.json` and `meta-uploaded.json` are the source of truth; never copy them back over.

## 2027 series (from 2027-01-24, 4 a day)

1,380 scripted English Shorts in `series/*.json` (ids y0001–y1380, rules in `series/BRIEF.md`, screens in `series/SCREENS.txt`,
`node shorts/series-check.mjs` validates). Formats: mistakes, money math, myths, POV stories, tips, feature how-tos, hotel,
business types, psychology, and 143 dated seasonal Shorts (festivals, IPL, wedding season…) that post on their date.

```sh
node shorts/series.mjs                                   # frames: out/series/<id>/{0..n,9}.png + thumb.jpg
shorts/.venv/bin/python shorts/series.py --jobs 6        # voice (Chirp 3 HD, needs billing on aviqr-uploader-512005) + encode
shorts/.venv/bin/python shorts/series.py --plan --start 2027-01-24 --per-day 4   # link into by-date at 09:30 13:00 17:30 21:30
shorts/.venv/bin/python shorts/series.py --plan --per-day 4 --preview series/SCHEDULE-2027.csv   # schedule only
```

**Tags:** `seo.py` (used by both uploaders) adds topic search tags (up to ~480 chars) and 15 hashtags (#shorts on YouTube,
#reels on Instagram) to every Short at upload. 4 uploads a day is ~6,600 of the 10,000 daily YouTube API units.
