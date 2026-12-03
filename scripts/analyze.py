"""Steps 3 to 6: every table in the report is produced here from data/channels.csv and data/videos.csv.

Tables are made twice: grouped by "family" (the niche keyword that found the channel) and, when
data/channel_labels.csv exists, by "lane" (what the channel's own titles are about).
Writes CSV files to results/ and prints them.
"""
import csv, math, os, statistics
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
NUMS = ("subs", "video_count", "total_views", "joined_days", "first_upload_days_est", "first_upload_days_hi",
        "median_views", "median_views_mature", "max_views", "n_long8_last6mo", "n_50k_last6mo",
        "max_views_last6mo", "n_30k", "visible_views", "n_listed", "median_len_min", "oldest_listed_days_est")
for c in chans:
    for k in NUMS:
        c[k] = num(c[k])
    c["all_videos_listed"] = c["all_videos_listed"] == "1"
    c["lane"] = ""; c["format"] = ""; c["invented"] = ""
labels_path = os.path.join(ROOT, "data/channel_labels.csv")
HAVE_LANES = os.path.exists(labels_path)
if HAVE_LANES:
    lab = {r["channel_id"]: r for r in csv.DictReader(open(labels_path))}
    for c in chans:
        r = lab.get(c["channel_id"])
        if r:
            c["lane"] = r["lane"]; c["format"] = r.get("format", ""); c["invented"] = r.get("invented_stories", "")
by_ch = defaultdict(list)
for v in vids:
    for k in ("views", "age_days_est", "age_days_lo", "age_days_hi", "length_s"):
        v[k] = num(v[k])
    by_ch[v["channel_id"]].append(v)


def write(name, rows):
    if rows:
        w = csv.DictWriter(open(os.path.join(OUT, name), "w", newline=""), list(rows[0].keys()), extrasaction="ignore")
        w.writeheader(); w.writerows(rows)


def show(title, rows, cols=None):
    print("\n## " + title)
    if not rows:
        print("(none)"); return
    cols = cols or list(rows[0].keys())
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


def small_active(c):
    return c["subs"] is not None and c["subs"] < 20000 and (c["n_long8_last6mo"] or 0) >= 3


def young(c, days=92):
    """first listed upload within `days`, and the page lists every video of the channel"""
    return c["all_videos_listed"] and c["first_upload_days_hi"] is not None and c["first_upload_days_hi"] <= days


def rebrand(c):
    """channel account is much older than its first visible video (re-used, bought or wiped account)"""
    return (c["joined_days"] is not None and c["first_upload_days_hi"] is not None
            and c["joined_days"] > c["first_upload_days_hi"] + 60)


def est_watch_hours(c, share_watched):
    return sum((v["views"] or 0) * (v["length_s"] or 0) * share_watched / 3600 for v in by_ch[c["channel_id"]])


# ---------- Step 2 overview ----------
def overview(key):
    rows = []
    for g in sorted({c[key] for c in chans if c[key]}):
        cs = [c for c in chans if c[key] == g]
        subs = [c["subs"] for c in cs if c["subs"] is not None]
        rows.append({key: g, "channels": len(cs),
                     "under_20k": sum(1 for s in subs if s < 20000),
                     "20k_to_100k": sum(1 for s in subs if 20000 <= s < 100000),
                     "over_100k": sum(1 for s in subs if s >= 100000),
                     "median_subs": int(statistics.median(subs)) if subs else ""})
    return rows


# ---------- Step 3 ----------
def step3(key, pool):
    rows = []
    groups = sorted({c[key] for c in pool if c[key]})
    for g in groups + ["ALL"]:
        cs = [c for c in pool if (g == "ALL" or c[key] == g)]
        sm = [c for c in cs if small_active(c)]
        hit = [c for c in sm if (c["n_50k_last6mo"] or 0) >= 1]
        lo, hi = wilson(len(hit), len(sm))
        rows.append({key: g, "small_active_channels": len(sm), "with_50k_video": len(hit),
                     "breakout_share_pct": pct(len(hit), len(sm)), "ci95_low": lo, "ci95_high": hi,
                     "median_views_typical_video": int(statistics.median([c["median_views"] or 0 for c in sm])) if sm else "",
                     "small_sample": "yes" if len(sm) < 15 else ""})
    rows.sort(key=lambda r: (r[key] == "ALL", -(r["breakout_share_pct"] or 0)))
    return rows


# ---------- Step 5 ----------
def step5(key, pool):
    rows = []
    for g in sorted({c[key] for c in pool if c[key]}) + ["ALL"]:
        cs = [c for c in pool if (g == "ALL" or c[key] == g) and c["subs"] is not None and 100 <= c["subs"] < 100000
              and (c["total_views"] or 0) >= 10000 and not rebrand(c)]
        ratios = sorted(100 * c["subs"] / c["total_views"] for c in cs)
        if not ratios:
            continue
        med = statistics.median(ratios)
        rows.append({key: g, "channels": len(ratios), "median_subs_per_100_views": round(med, 2),
                     "p25": round(ratios[len(ratios) // 4], 2), "p75": round(ratios[(3 * len(ratios)) // 4], 2),
                     "views_for_1000_subs_at_median": int(100000 / med),
                     "small_sample": "yes" if len(ratios) < 10 else ""})
    rows.sort(key=lambda r: (r[key] == "ALL", -r["median_subs_per_100_views"]))
    return rows


# ---------- Step 6 ----------
def step6(key, pool):
    rows = []
    for g in sorted({c[key] for c in pool if c[key]}) + ["ALL"]:
        cs = [c for c in pool if (g == "ALL" or c[key] == g) and young(c) and 1 <= c["n_listed"] <= 30]
        hit = [c for c in cs if (c["max_views"] or 0) >= 30000]
        strug = [c for c in cs if (c["max_views"] or 0) < 30000 and (c["median_views"] or 0) < 1000]
        k1 = [c for c in cs if (c["subs"] or 0) >= 1000]
        rows.append({key: g, "new_channels": len(cs), "with_hit_30k": len(hit), "hit_share_pct": pct(len(hit), len(cs)),
                     "struggling": len(strug), "struggling_share_pct": pct(len(strug), len(cs)),
                     "in_between": len(cs) - len(hit) - len(strug),
                     "already_1000_subs": len(k1),
                     "small_sample": "yes" if len(cs) < 10 else ""})
    rows.sort(key=lambda r: (r[key] == "ALL", -(r["hit_share_pct"] or 0)))
    return rows


keys = ["family"] + (["lane"] if HAVE_LANES else [])
for key in keys:
    pool = chans if key == "family" else [c for c in chans if c["lane"]]
    r = overview(key); write(f"step2_sample_by_{key}.csv", r); show(f"Step 2 sample by {key}", r)
    r = step3(key, pool); write(f"step3_small_channel_breakouts_by_{key}.csv", r)
    show(f"Step 3 by {key}: small channels (<20k subs, 3+ videos over 8 min in 6 months) with a 50k+ video", r)
    r = step5(key, pool); write(f"step5_subs_per_100_views_by_{key}.csv", r)
    show(f"Step 5 by {key}: subscribers per 100 lifetime views (channels with 100 to 100k subs, 10k+ views)", r)
    r = step6(key, pool); write(f"step6_new_channel_crowding_by_{key}.csv", r)
    show(f"Step 6 by {key}: new channels (first upload within 3 months, 30 videos or fewer)", r)

# ---------- Step 4: young channels with big videos ----------
rows = []
for c in chans:
    if young(c, 105) and (c["max_views"] or 0) >= 50000:
        rows.append({"name": c["name"], "url": c["url"], "family": c["family"], "lane": c["lane"], "format": c["format"],
                     "invented_stories": c["invented"],
                     "first_upload_days_est": c["first_upload_days_est"], "first_upload_days_latest_possible": c["first_upload_days_hi"],
                     "account_joined": c["joined"], "account_older_than_videos": "yes" if rebrand(c) else "",
                     "country": c["country"], "videos": int(c["n_listed"]), "subs": int(c["subs"] or 0),
                     "lifetime_views": int(c["total_views"] or c["visible_views"] or 0),
                     "median_len_min": c["median_len_min"],
                     "est_watch_hours_if_30pct_watched": int(est_watch_hours(c, 0.30)),
                     "top1": c["top1"], "top2": c["top2"], "top3": c["top3"]})
rows.sort(key=lambda r: -r["lifetime_views"])
write("step4_young_channels_hitting_target.csv", rows)
show("Step 4 young channels with a 50k+ video", rows,
     ["name", "family", "lane", "first_upload_days_est", "account_joined", "videos", "subs", "lifetime_views", "top1"])

# ---------- Step 4b: how new channels of each age stand against the target ----------
rows = []
new = [c for c in chans if young(c) and 1 <= c["n_listed"] <= 30 and not rebrand(c)]
for lo, hi in [(0, 14), (14, 30), (30, 60), (60, 92), (0, 92)]:
    g = [c for c in new if lo < c["first_upload_days_hi"] <= hi] if lo else [c for c in new if c["first_upload_days_hi"] <= hi]
    tv = lambda c: c["total_views"] or c["visible_views"] or 0
    rows.append({"first_upload_days_ago": f"{lo} to {hi}", "new_channels": len(g),
                 "with_1000_subs": sum(1 for c in g if (c["subs"] or 0) >= 1000),
                 "pct_1000_subs": pct(sum(1 for c in g if (c["subs"] or 0) >= 1000), len(g)),
                 "with_500_subs": sum(1 for c in g if (c["subs"] or 0) >= 500),
                 "with_100k_views": sum(1 for c in g if tv(c) >= 100000),
                 "est_4000h_if_20pct_watched": sum(1 for c in g if est_watch_hours(c, 0.20) >= 4000),
                 "est_4000h_if_30pct_watched": sum(1 for c in g if est_watch_hours(c, 0.30) >= 4000),
                 "both_1000_subs_and_4000h_at_30pct": sum(1 for c in g if (c["subs"] or 0) >= 1000 and est_watch_hours(c, 0.30) >= 4000),
                 "median_subs": int(statistics.median([c["subs"] or 0 for c in g])) if g else "",
                 "median_lifetime_views": int(statistics.median([tv(c) for c in g])) if g else ""})
write("step4b_new_channels_vs_target_by_age.csv", rows)
show("Step 4b new channels against the target, by age (accounts older than their videos excluded)", rows)

print("\nchannels:", len(chans), "videos:", len(vids))
