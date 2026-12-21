"""Search tags and hashtags for every AviQR Short, added at upload time by youtube-upload.py and meta-upload.py.

The Short's own tags/keywords come first (most specific), then the searches its audience types for its topic
(restaurant, hotel, food court, multi-outlet), then the brand. YouTube gets up to ~480 characters of tags and
3 hashtags in the title area (#shorts plus two topic ones); the description ends with a hashtag line.
Instagram/Facebook captions get the description's hashtags plus topic hashtags, at most 15.
No competitor names: YouTube treats them as misleading metadata.
"""
import re

TOPIC_TAGS = {
    'restaurant': ['restaurant business', 'restaurant owner', 'restaurant management', 'restaurant tips', 'restaurant POS',
                   'restaurant billing software', 'QR code menu', 'digital menu', 'restaurant marketing', 'cafe business',
                   'food business India', 'restaurant software India', 'KOT system', 'GST billing', 'cloud kitchen',
                   'how to run a restaurant', 'restaurant profit', 'small business India'],
    'hotel': ['hotel management', 'hotel management software', 'hotel PMS', 'hotel booking engine', 'channel manager',
              'hotel business', 'homestay business', 'resort management', 'OTA bookings', 'direct bookings',
              'hotel front desk', 'hotel revenue management', 'hospitality business', 'hotel software India'],
    'foodcourt': ['food court', 'mall food court', 'food court business', 'multi vendor ordering', 'food court management',
                  'QR code ordering', 'mall business', 'restaurant business'],
    'chain': ['restaurant chain', 'franchise business', 'multi outlet restaurant', 'cloud kitchen brand', 'restaurant franchise',
              'restaurant management', 'restaurant business', 'restaurant software India'],
}
TOPIC_HASH = {
    'restaurant': ['#restaurantbusiness', '#restaurantowner', '#restauranttips', '#cafeowner', '#foodbusiness', '#cloudkitchen'],
    'hotel': ['#hotelmanagement', '#hotelier', '#hospitality', '#hotelbusiness', '#homestay', '#resort'],
    'foodcourt': ['#foodcourt', '#mallfoodcourt', '#restaurantbusiness', '#foodbusiness'],
    'chain': ['#restaurantchain', '#franchise', '#restaurantbusiness', '#multioutlet'],
}
BRAND = ['AviQR', 'restaurant software', 'India']
BRAND_HASH = ['#smallbusiness', '#businesstips', '#India', '#AviQR']

HOTEL = re.compile(r'^(h-|l-|b-|10-|41-|42-)|hotel|room|guest|ota|booking|homestay|resort', re.I)
FOOD = re.compile(r'^(m-|11-|43-|44-)|food.?court|mall', re.I)
CHAIN = re.compile(r'^(s-|23-)|outlet|chain|franchise', re.I)


def topic(vid, m):
    if m.get('topic') in TOPIC_TAGS:
        return m['topic']
    text = f"{vid} {m.get('title', '')}"
    for name, rx in (('foodcourt', FOOD), ('hotel', HOTEL), ('chain', CHAIN)):
        if rx.search(vid) or rx.search(m.get('title', '')):
            return name
    return 'restaurant'


def vid_of(meta_path):
    stem = re.sub(r'\.json$', '', meta_path.rsplit('/', 1)[-1])
    return stem.split('-', 1)[1] if stem[:4].isdigit() else stem


def tags(vid, m, limit=480):
    out, seen, size = [], set(), 0
    for t in [*m.get('tags', []), *TOPIC_TAGS[topic(vid, m)], *BRAND]:
        k = t.lower().strip()
        if not k or k in seen:
            continue
        cost = len(t) + (2 if ' ' in t else 0) + 1  # YouTube counts quotes around multi-word tags and a comma
        if size + cost > limit:
            break
        out.append(t)
        seen.add(k)
        size += cost
    return out


def hashtags(vid, m, n=15, platform='youtube'):
    found = re.findall(r'#\w+', m.get('description', ''))
    out, seen = [], set()
    first = ['#shorts'] if platform == 'youtube' else ['#reels']
    for h in [*first, *TOPIC_HASH[topic(vid, m)], *found, *BRAND_HASH]:
        if h.lower() not in seen:
            out.append(h)
            seen.add(h.lower())
    return out[:n]


def description(vid, m, platform='youtube'):
    """The description with a fuller hashtag line in place of its own (YouTube shows the first 3 above the title)."""
    body = re.sub(r'\n*(#\w+\s*)+$', '', m.get('description', '').rstrip())
    return f"{body}\n\n{' '.join(hashtags(vid, m, platform=platform))}"[:5000]
