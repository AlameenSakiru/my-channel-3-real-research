"""Combine all search pages into data/search_results.csv and choose channels to read.

Selection (kept simple and mechanical so it is not hand-picked):
for every keyword, in page order, the first PER_B channels on page B (this month, over 20 min),
the first PER_C on page C (this month, 3 to 20 min) and the first PER_A on page A (default search),
skipping channels already chosen by an earlier keyword.
"""
import csv, glob, json, os, sys
from collections import defaultdict, Counter
ROOT = os.path.join(os.path.dirname(__file__), "..")
PER = {"B": int(sys.argv[1]) if len(sys.argv) > 1 else 3,
       "C": int(sys.argv[2]) if len(sys.argv) > 2 else 2,
       "A": int(sys.argv[3]) if len(sys.argv) > 3 else 2}
kws = list(csv.DictReader(open(os.path.join(ROOT, "data/keywords.csv"))))
slug = lambda s: __import__("re").sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")
rows = []
pages = {}
for f in sorted(glob.glob(os.path.join(ROOT, "data/raw/search/*.json"))):
    d = json.load(open(f))
    pages[(d["keyword"], d["page"])] = d
    for r in d["results"]:
        rows.append({"family": d["family"], "keyword": d["keyword"], "page": d["page"], **r})
cols = ["family", "keyword", "page", "pos", "video_id", "title", "channel_name", "channel_id",
        "channel_handle", "views", "age_text", "age_days_min", "age_days_max", "length_s", "verified"]
w = csv.DictWriter(open(os.path.join(ROOT, "data/search_results.csv"), "w", newline=""), cols)
w.writeheader(); w.writerows(rows)

fam_count = defaultdict(Counter); kw_of = defaultdict(set); pg_of = defaultdict(set); name = {}
for r in rows:
    if not r["channel_id"]:
        continue
    fam_count[r["channel_id"]][r["family"]] += 1
    kw_of[r["channel_id"]].add(r["keyword"]); pg_of[r["channel_id"]].add(r["page"])
    name[r["channel_id"]] = r["channel_name"]

chosen = {}
for k in kws:
    for pg in ("B", "C", "A"):
        d = pages.get((k["keyword"], pg))
        if not d:
            continue
        n = 0
        for r in d["results"]:
            cid = r["channel_id"]
            if not cid or cid in chosen:
                continue
            chosen[cid] = {"channel_id": cid, "channel_name": r["channel_name"],
                           "picked_family": k["family"], "picked_keyword": k["keyword"], "picked_page": pg}
            n += 1
            if n >= PER[pg]:
                break
out = []
for cid, c in chosen.items():
    fam = fam_count[cid].most_common(1)[0][0]
    c["family"] = fam
    c["n_families"] = len(fam_count[cid])
    c["keywords_found"] = "|".join(sorted(kw_of[cid]))
    c["pages_found"] = "".join(sorted(pg_of[cid]))
    out.append(c)
w = csv.DictWriter(open(os.path.join(ROOT, "data/channel_queue.csv"), "w", newline=""), list(out[0].keys()))
w.writeheader(); w.writerows(out)
print("search pages:", len(pages), "| video rows:", len(rows), "| unique channels seen:", len(name),
      "| channels chosen:", len(out))
print(Counter(c["picked_page"] for c in out))
