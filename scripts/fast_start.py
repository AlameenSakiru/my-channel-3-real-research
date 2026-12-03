"""What the fastest new channels did, and how quickly views arrive (for the 14-day plan)."""
import csv, os, statistics
from collections import defaultdict
ROOT = os.path.join(os.path.dirname(__file__), "..")
f = lambda x: float(x) if x not in ("", None) else None
lab = {r["channel_id"]: r for r in csv.DictReader(open(os.path.join(ROOT, "data/channel_labels.csv")))}
ch = list(csv.DictReader(open(os.path.join(ROOT, "data/channels.csv"))))
vids = defaultdict(list)
for v in csv.DictReader(open(os.path.join(ROOT, "data/videos.csv"))): vids[v["channel_id"]].append(v)
lane = lambda c: lab.get(c["channel_id"], {}).get("lane", "")
def new(c):
    hi = f(c["first_upload_days_hi"])
    return (c["all_videos_listed"] == "1" and hi is not None and hi <= 92 and 1 <= f(c["n_listed"]) <= 30
            and not (f(c["joined_days"]) is not None and f(c["joined_days"]) > hi + 60))
SKIP = {"true_crime", "finance_economy", "ai_tech", "non_english", "other", "news_politics", ""}
N = [c for c in ch if new(c) and lane(c) not in SKIP]
def wr(name, rows):
    w = csv.DictWriter(open(os.path.join(ROOT, "results", name), "w", newline=""), list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    for r in rows: print(r)
    print()
rows = []
for c in sorted(N, key=lambda c: f(c["first_upload_days_hi"])):
    d = f(c["first_upload_days_hi"])
    if d <= 30 and (f(c["subs"]) or 0) >= 1000:
        ages = [f(v["age_days_est"]) for v in vids[c["channel_id"]] if f(v["age_days_est"]) is not None]
        rows.append({"channel": c["name"].strip(), "url": c["url"], "niche": lane(c), "days_since_first_upload": round(d, 1), "videos": int(f(c["n_listed"])),
                     "videos_per_week": round(7 * f(c["n_listed"]) / max(d, 1), 1), "videos_in_first_3_days": sum(a >= d - 3 for a in ages),
                     "typical_length_min": c["median_len_min"], "subs": c["subs"], "lifetime_views": c["total_views"]})
wr("extra_fast_start_channels.csv", rows)
rows = []
for lo, hi, nm in [(0, 2, "up to 2 per week"), (2, 4, "2 to 4 per week"), (4, 7, "4 to 7 per week"), (7, 99, "more than 7 per week")]:
    g = [c for c in N if 7 <= f(c["first_upload_days_hi"]) <= 30 and lo < 7 * f(c["n_listed"]) / f(c["first_upload_days_hi"]) <= hi]
    rows.append({"uploads_per_week": nm, "channels_7_to_30_days_old": len(g), "at_1000_subs": sum((f(c["subs"]) or 0) >= 1000 for c in g),
                 "with_30k_hit": sum((f(c["max_views"]) or 0) >= 30000 for c in g), "with_10k_total_views": sum((f(c["total_views"]) or 0) >= 10000 for c in g)})
wr("extra_fast_start_pace_first_30_days.csv", rows)
TOP = {"military_war", "ships_maritime", "railroads", "aviation", "cars_vehicles_machines"}
vv = [(f(v["age_days_est"]), f(v["views"])) for c in ch if lane(c) in TOP and (f(c["subs"]) or 0) < 20000 for v in vids[c["channel_id"]]
      if f(v["views"]) is not None and f(v["age_days_est"]) is not None]
rows = []
for lo, hi in [(0, 2), (2, 4), (4, 7), (7, 14), (14, 30), (30, 60)]:
    g = [x for a, x in vv if lo <= a < hi]
    rows.append({"video_age_days": f"{lo} to {hi}", "videos": len(g), "median_views": int(statistics.median(g)),
                 "pct_over_10k": round(100 * sum(x >= 10000 for x in g) / len(g), 1), "pct_over_50k": round(100 * sum(x >= 50000 for x in g) / len(g), 1)})
wr("extra_fast_start_views_by_video_age.csv", rows)
pos = []
for c in N:
    vs = sorted([v for v in vids[c["channel_id"]] if f(v["age_days_est"]) is not None and f(v["views"]) is not None], key=lambda v: -f(v["age_days_est"]))
    if len(vs) >= 4 and max(f(v["views"]) for v in vs) >= 30000:
        pos.append(next(i for i, v in enumerate(vs) if f(v["views"]) >= 30000) + 1)
wr("extra_fast_start_first_hit_position.csv", [{"channels_with_a_30k_hit": len(pos), "median_position_of_first_hit": statistics.median(pos),
    "first_hit_in_videos_1_to_3": sum(p <= 3 for p in pos), "first_hit_in_videos_1_to_6": sum(p <= 6 for p in pos), "first_hit_after_video_10": sum(p > 10 for p in pos)}])
