"""Steps 3 to 7: every table in the report is produced here from data/channels.csv and data/videos.csv.

Writes the tables as CSV files to results/ and prints them.
"""
import csv, math, os, re, statistics, sys
from collections import defaultdict

ROOT = os.path.join(os.path.dirname(__file__), "..")
OUT = os.path.join(ROOT, "results")
os.makedirs(OUT, exist_ok=True)


def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


chans = list(csv.DictReader(open(os.path.join(ROOT, "data/channels.csv"))))
vids = list(csv.DictReader(open(os.path.join(ROOT, "data/videos.csv"))))
for c in chans:
    for k in ("subs", "video_count", "total_views", "joined_days", "first_upload_days_est", "first_upload_days_hi",
              "median_views", "median_views_mature", "max_views", "n_long8_last6mo", "n_50k_last6mo",
              "max_views_last6mo", "n_30k", "visible_views", "n_listed", "median_len_min", "oldest_listed_days_est"):
        c[k] = num(c[k])
    c["all_videos_listed"] = c["all_videos_listed"] == "1"
by_ch = defaultdict(list)
for v in vids:
    for k in ("views", "age_days_est", "age_days_lo", "age_days_hi", "length_s", "subs"):
        v[k] = num(v[k])
    by_ch[v["channel_id"]].append(v)
cmap = {c["channel_id"]: c for c in chans}


def write(name, rows, cols=None):
    if not rows:
        return
    cols = cols or list(rows[0].keys())
    w = csv.DictWriter(open(os.path.join(OUT, name), "w", newline=""), cols, extrasaction="ignore")
    w.writeheader(); w.writerows(rows)


def show(title, rows, cols):
    print("\n## " + title)
    print(" | ".join(cols))
    for r in rows:
        print(" | ".join(str(r.get(c, "")) for c in cols))


def pct(a, b):
    return round(100 * a / b, 1) if b else ""


def wilson(k, n, z=1.96):
    if n == 0:
        return ("", "")
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (round(100 * (c - h), 1), round(100 * (c + h), 1))


fams = sorted({c["family"] for c in chans})

# ---------- sample overview ----------
rows = []
for f in fams:
    cs = [c for c in chans if c["family"] == f]
    subs = [c["subs"] for c in cs if c["subs"] is not None]
    rows.append({"family": f, "channels": len(cs),
                 "under_20k": sum(1 for s in subs if s < 20000),
                 "20k_to_100k": sum(1 for s in subs if 20000 <= s < 100000),
                 "over_100k": sum(1 for s in subs if s >= 100000),
                 "subs_hidden": len(cs) - len(subs),
                 "median_subs": int(statistics.median(subs)) if subs else ""})
write("step2_sample_by_family.csv", rows)
show("Step 2 sample", rows, list(rows[0].keys()))

# ---------- Step 3: small-channel breakout share ----------
def small_active(c):
    return c["subs"] is not None and c["subs"] < 20000 and (c["n_long8_last6mo"] or 0) >= 3

rows = []
for f in fams + ["ALL"]:
    cs = [c for c in chans if (f == "ALL" or c["family"] == f)]
    sm = [c for c in cs if small_active(c)]
    hit = [c for c in sm if (c["n_50k_last6mo"] or 0) >= 1]
    lo, hi = wilson(len(hit), len(sm))
    rows.append({"family": f, "channels_measured": len(cs), "small_active": len(sm),
                 "with_50k_video": len(hit), "breakout_share_pct": pct(len(hit), len(sm)),
                 "ci95_low": lo, "ci95_high": hi,
                 "small_share_of_sample_pct": pct(len(sm), len(cs))})
rows.sort(key=lambda r: (-(r["breakout_share_pct"] or 0)) if r["family"] != "ALL" else 1e9)
write("step3_small_channel_breakouts.csv", rows)
show("Step 3 small channels (<20k subs, 3+ videos over 8 min in 6 months) with a 50k+ video", rows, list(rows[0].keys()))

# ---------- Step 4: young channels with big videos ----------
def young(c, days=92):
    return c["all_videos_listed"] and c["first_upload_days_hi"] is not None and c["first_upload_days_hi"] <= days

rows = []
for c in chans:
    if young(c, 105) and (c["max_views"] or 0) >= 50000:
        rows.append({"name": c["name"], "url": c["url"], "family": c["family"], "keyword": c["picked_keyword"],
                     "first_upload_days_est": c["first_upload_days_est"], "first_upload_days_hi": c["first_upload_days_hi"],
                     "joined": c["joined"], "joined_days": c["joined_days"], "country": c["country"],
                     "videos_listed": int(c["n_listed"]), "subs": c["subs"], "total_views": c["total_views"],
                     "median_len_min": c["median_len_min"],
                     "top1": c["top1"], "top2": c["top2"], "top3": c["top3"]})
rows.sort(key=lambda r: -(r["total_views"] or 0))
write("step4_young_channels_hitting_target.csv", rows)
show("Step 4 young channels (first listed upload within ~3 months) with a 50k+ video", rows,
     ["name", "family", "first_upload_days_est", "joined", "videos_listed", "subs", "total_views", "top1"])

# ---------- Step 5: subscribers per 100 views ----------
rows = []
for f in fams + ["ALL"]:
    for label, cond in (("under_100k_subs", lambda c: c["subs"] is not None and 500 <= c["subs"] < 100000),
                        ("young_channels", lambda c: young(c, 183) and c["subs"] is not None and c["subs"] >= 100)):
        cs = [c for c in chans if (f == "ALL" or c["family"] == f) and cond(c) and (c["total_views"] or 0) >= 10000]
        ratios = [100 * c["subs"] / c["total_views"] for c in cs]
        if not ratios:
            continue
        ratios.sort()
        rows.append({"family": f, "group": label, "channels": len(ratios),
                     "median_subs_per_100_views": round(statistics.median(ratios), 2),
                     "p25": round(ratios[len(ratios) // 4], 2), "p75": round(ratios[(3 * len(ratios)) // 4], 2),
                     "pooled_subs_per_100_views": round(100 * sum(c["subs"] for c in cs) / sum(c["total_views"] for c in cs), 2),
                     "views_needed_for_1000_subs_at_median": int(100000 / statistics.median(ratios))})
write("step5_subs_per_100_views.csv", rows)
show("Step 5 subscribers per 100 views (exact lifetime views from the About page)",
     [r for r in rows if r["group"] == "under_100k_subs"], list(rows[0].keys()))
show("Step 5b same, channels whose first listed upload is under 6 months old",
     [r for r in rows if r["group"] == "young_channels"], list(rows[0].keys()))

# ---------- Step 6: crowding among new channels ----------
rows = []
for f in fams + ["ALL"]:
    cs = [c for c in chans if (f == "ALL" or c["family"] == f) and young(c) and c["n_listed"] <= 30 and c["n_listed"] >= 1]
    hit = [c for c in cs if (c["max_views"] or 0) >= 30000]
    strug = [c for c in cs if (c["max_views"] or 0) < 30000 and (c["median_views"] or 0) < 1000]
    mid = len(cs) - len(hit) - len(strug)
    rows.append({"family": f, "new_channels": len(cs), "with_hit_30k": len(hit), "hit_share_pct": pct(len(hit), len(cs)),
                 "struggling": len(strug), "struggling_share_pct": pct(len(strug), len(cs)), "in_between": mid,
                 "median_subs_of_new": int(statistics.median([c["subs"] or 0 for c in cs])) if cs else ""})
rows.sort(key=lambda r: (-(r["hit_share_pct"] or 0)) if r["family"] != "ALL" else 1e9)
write("step6_new_channel_crowding.csv", rows)
show("Step 6 new channels (first upload within 3 months, 30 videos or fewer)", rows, list(rows[0].keys()))

print("\nchannels:", len(chans), "videos:", len(vids))
