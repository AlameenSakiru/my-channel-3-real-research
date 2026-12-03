"""Write the channels that need a human-style read of their titles (small or new channels) to
data/labels/input_N.json, in chunks, so each can be labelled with a lane and a format."""
import csv, json, os, sys
from collections import defaultdict
ROOT = os.path.join(os.path.dirname(__file__), "..")
os.makedirs(os.path.join(ROOT, "data/labels"), exist_ok=True)
CHUNK = int(sys.argv[1]) if len(sys.argv) > 1 else 170
def f(x):
    try: return float(x)
    except (TypeError, ValueError): return None
by = defaultdict(list)
for v in csv.DictReader(open(os.path.join(ROOT, "data/videos.csv"))):
    by[v["channel_id"]].append(v)
items = []
for c in csv.DictReader(open(os.path.join(ROOT, "data/channels.csv"))):
    subs = f(c["subs"])
    if subs is None or subs >= 20000:
        continue
    vs = by.get(c["channel_id"], [])
    if not vs:
        continue
    top = sorted(vs, key=lambda v: -(f(v["views"]) or 0))[:4]
    latest = [v for v in vs if v not in top][:6]
    items.append({"id": c["channel_id"], "name": c["name"], "country": c["country"],
                  "about": c["description"][:160],
                  "titles": [v["title"][:110] for v in top + latest]})
n = 0
for i in range(0, len(items), CHUNK):
    n += 1
    json.dump(items[i:i + CHUNK], open(os.path.join(ROOT, f"data/labels/input_{n}.json"), "w"), ensure_ascii=False, indent=0)
print(len(items), "channels in", n, "files")
