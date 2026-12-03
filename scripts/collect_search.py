"""Step 2a. Read YouTube search pages for every keyword in data/keywords.csv.

Three public search pages per keyword:
  A = default search (all time, by relevance)
  B = uploaded this month, videos over 20 minutes
  C = uploaded this month, videos 3 to 20 minutes
Saves the parsed rows of each page to data/raw/search/ and one combined CSV.
"""
import csv, json, os, re, sys, urllib.parse
sys.path.insert(0, os.path.dirname(__file__))
from ytlib import fetch, parse_search, log, BotCheck

ROOT = os.path.join(os.path.dirname(__file__), "..")
RAW = os.path.join(ROOT, "data", "raw", "search")
os.makedirs(RAW, exist_ok=True)
PAGES = {"A": "", "B": "&sp=EgYIBBABGAI%253D", "C": "&sp=EgYIBBABGAM%253D"}

def slug(s):
    return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")

kws = list(csv.DictReader(open(os.path.join(ROOT, "data", "keywords.csv"))))
only = sys.argv[1].split(",") if len(sys.argv) > 1 else list(PAGES)
done = 0
try:
    for i, row in enumerate(kws):
        for pg in only:
            path = os.path.join(RAW, f"{slug(row['keyword'])}__{pg}.json")
            if os.path.exists(path):
                continue
            url = ("https://www.youtube.com/results?search_query="
                   + urllib.parse.quote_plus(row["keyword"]) + PAGES[pg] + "&hl=en&gl=US")
            code, html = fetch(url)
            rows = parse_search(html) if html else None
            if rows is None:
                log("FAIL", code, row["keyword"], pg)
                continue
            json.dump({"keyword": row["keyword"], "family": row["family"], "page": pg,
                       "url": url, "fetched": __import__("time").strftime("%Y-%m-%dT%H:%M:%SZ", __import__("time").gmtime()),
                       "results": rows}, open(path, "w"), indent=0)
            done += 1
            if done % 20 == 0:
                log(f"{done} pages, at keyword {i+1}/{len(kws)}")
except BotCheck as e:
    log("STOPPED:", e)
    sys.exit(2)
log("search done, new pages:", done)
