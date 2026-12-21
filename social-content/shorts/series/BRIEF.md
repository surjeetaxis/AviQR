# Writing AviQR 2027 English Shorts scripts

AviQR (aviqr.com) is an Indian SaaS for restaurants, cafes, cloud kitchens, food courts, multi-outlet chains and hotels:
QR menu and ordering, KOT kitchen display, POS and GST billing, payments, loyalty, SMS campaigns, inventory, staff roles,
hotel PMS, booking engine and channel manager. Audience: Indian restaurant/cafe/hotel OWNERS and managers, scrolling
YouTube Shorts and Instagram Reels. Goal: useful, scroll-stopping 25-40 second Shorts that make owners follow and try AviQR.

## Output
A JSON array in your assigned file. Each Short:
{"id":"y0123","fmt":"mistake","topic":"restaurant","hook":"3 mistakes that *kill* a new cafe",
 "beats":[{"say":"…spoken line…","text":"…on-screen words…","screen":"o-kot-1"}, …],
 "cta":"optional one line for the end card","title":"…","keywords":["…"],"date":"2027-10-25 (only for dated seasonal Shorts)"}

- id: your assigned range only, consecutive, "y" + 4 digits.
- fmt: one of mistake, tip, myth, math, pov, vs, checklist, story, season, hotel, howto, quiz, feature, stat.
- topic: restaurant | hotel | foodcourt | chain.
- hook (≤ 60 chars): the first 2 seconds. Must create curiosity or name a pain. Wrap the 1-2 payoff words in *stars* (shown yellow).
  Good patterns: "Stop doing this at your billing counter", "Your menu is losing you money", "POV: Saturday 9 pm rush",
  "Why your regulars stopped coming", "This costs restaurants ₹1000s every month", "Hotel owners, check this today".
- beats: 3-5. `say` = what the narrator says (≤ 210 chars, natural spoken Indian English, short sentences, no emojis, no symbols
  like → or /). `text` = big on-screen words for that beat (≤ 60 chars, 3-9 words, *stars* on payoff words).
  `screen` (optional) = an AviQR app screen that SHOWS what the beat talks about, from SCREENS.txt (first column, e.g. "o-kot-1",
  "h-03-2", "w05-1"). Use a screen in at least 1 beat of every Short that mentions an AviQR feature; text-only beats are fine for
  pure tips. Only use a screen if its description matches the beat.
- The LAST beat must tie back to AviQR (how AviQR solves it) unless the Short is pure value (then cta can say "Follow for more").
- title (≤ 70 chars): what an owner would SEARCH, keyword first, no clickbait caps, no "| AviQR" (added automatically).
  e.g. "How to reduce food cost in a restaurant", "Restaurant billing mistakes to avoid".
- keywords: 5-8 real search phrases (lowercase), most specific first, e.g. "restaurant food cost", "how to reduce food wastage".

## Rules (hard)
- Every claim about AviQR must match a feature in SCREENS.txt. Never invent features, integrations, numbers of users, awards or prices.
  No AviQR prices in rupees. "Start free" is true.
- No fake statistics or "studies show". For money math use clearly hypothetical numbers ("Say you sell 200 plates a day…").
- No competitor names. No "guaranteed", no "#1".
- Every Short must be genuinely different: different situation, angle, numbers or advice. Never the same hook twice; never
  near-duplicates with swapped words. Mix fmts and topics within your file.
- Valid JSON (double quotes, no comments, no trailing commas).

## Check
Run: node shorts/series-check.mjs shorts/series/<your file>.json   (from ~/workspace/surjeet/AviQR/social-content)
Fix every problem until it prints "0 with problems".
