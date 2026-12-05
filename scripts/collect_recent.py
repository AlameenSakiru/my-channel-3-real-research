"""First-video research: what was uploaded in the last few days in the military niche, and what got views.

For each search phrase, reads three public search pages limited to "uploaded this week":
  L = over 20 minutes (by relevance), V = over 20 minutes (sorted by view count), M = 4 to 20 minutes (by relevance).
Saves raw pages to data/raw/recent/ and a combined table to data/recent_videos.csv.
"""
import base64, csv, json, os, re, sys, time, urllib.parse
sys.path.insert(0, os.path.dirname(__file__))
from ytlib import fetch, parse_search, log, BotCheck
ROOT = os.path.join(os.path.dirname(__file__), "..")
RAW = os.path.join(ROOT, "data", "raw", "recent"); os.makedirs(RAW, exist_ok=True)
def sp(date=3, dur=2, sort=None):
    inner = bytes([0x08, date, 0x10, 0x01, 0x18, dur])
    b = (bytes([0x08, sort]) if sort is not None else b"") + bytes([0x12, len(inner)]) + inner
    return urllib.parse.quote(urllib.parse.quote(base64.b64encode(b).decode()))
PAGES = {"L": sp(), "V": sp(sort=3), "M": sp(dur=3)}
QUERIES = """life inside tank ww2|life inside submarine ww2|life aboard ww2 warship|how the crew lived inside|24 hours inside ww2|what it was like inside ww2
sherman tank crew|tiger tank crew|t-34 tank crew|u-boat crew life|b-17 crew|b-29 crew|lancaster bomber crew|ww2 bomber crew life|aircraft carrier life ww2
battleship crew life|destroyer crew ww2|pt boat ww2|submarine ww2 documentary|vietnam war soldier life|vietnam helicopter crew|vietnam river patrol boat|vietnam tunnel rats
cold war bomber crew|nuclear missile crew|missile silo life|b-52 crew|cold war submarine|ww2 documentary|ww2 history|cold war documentary|vietnam war documentary
military history documentary|korean war documentary|ww1 trench life|ww1 documentary|daily life of a soldier ww2|german soldier ww2|soviet soldier ww2|japanese soldier ww2
pacific war ww2|eastern front ww2|d-day|battle of the bulge|stalingrad|kamikaze|prisoner of war ww2|ww2 fighter pilot|paratrooper ww2|ww2 sniper
ranked from safest to deadliest ww2|what soldiers ate ww2|how soldiers slept ww2|what they really thought ww2|entire war explained|why germany lost ww2|ww2 tanks
ww2 aircraft|ww2 navy|us navy history|us marines ww2|american soldiers ww2|german generals ww2|ww2 untold stories|ww2 secret weapon|ww2 engineering
military vehicles history|warship history|submarine history|fighter jet history|nuclear weapons history|soviet union cold war|berlin wall|cuban missile crisis
special forces history|medic ww2|ww2 women|british army ww2|royal navy ww2|raf ww2|australian soldiers ww2|canadian army ww2""".replace("\n", "|").split("|")
slug = lambda s: re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")
only = sys.argv[1].split(",") if len(sys.argv) > 1 else list(PAGES)
try:
    for q in QUERIES:
        for pg in only:
            path = os.path.join(RAW, f"{slug(q)}__{pg}.json")
            if os.path.exists(path): continue
            url = "https://www.youtube.com/results?search_query=" + urllib.parse.quote_plus(q) + "&sp=" + PAGES[pg] + "&hl=en&gl=US"
            code, html = fetch(url)
            rows = parse_search(html) if html else None
            if rows is None:
                log("FAIL", code, q, pg); continue
            json.dump({"query": q, "page": pg, "url": url, "fetched": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "results": rows}, open(path, "w"), indent=0)
except BotCheck as e:
    log("BOT CHECK - stopping", e); sys.exit(2)
seen = {}
for q in QUERIES:
    for pg in PAGES:
        path = os.path.join(RAW, f"{slug(q)}__{pg}.json")
        if not os.path.exists(path): continue
        d = json.load(open(path))
        for r in d["results"]:
            v = seen.setdefault(r["video_id"], dict(r, queries=set(), fetched=d["fetched"]))
            v["queries"].add(q)
rows = sorted(seen.values(), key=lambda r: -(r.get("views") or 0))
cols = ["video_id", "title", "channel_name", "channel_id", "views", "age_text", "age_days_min", "age_days_max", "length_s", "n_queries", "queries", "fetched"]
w = csv.DictWriter(open(os.path.join(ROOT, "data", "recent_videos.csv"), "w", newline=""), cols, extrasaction="ignore")
w.writeheader()
for r in rows:
    r["n_queries"] = len(r["queries"]); r["queries"] = "; ".join(sorted(r["queries"])[:6]); w.writerow(r)
print("queries", len(QUERIES), "videos", len(rows))
