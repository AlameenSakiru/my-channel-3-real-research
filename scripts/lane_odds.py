"""Odds by niche for a brand-new channel, and odds by topic inside the leading niches.

New channel = every video listed, first upload within 92 days, 30 videos or fewer,
account not opened more than 60 days before the first video.
Writes results/odds_by_lane.csv, results/odds_by_lane_by_age.csv, results/odds_by_topic_top_lanes.csv
"""
import csv, math, os, re, statistics
from collections import defaultdict
ROOT = os.path.join(os.path.dirname(__file__), "..")
f = lambda x: float(x) if x not in ("", None) else None
lab = {r["channel_id"]: r for r in csv.DictReader(open(os.path.join(ROOT, "data/channel_labels.csv")))}
ch = list(csv.DictReader(open(os.path.join(ROOT, "data/channels.csv"))))
vids = defaultdict(list)
for v in csv.DictReader(open(os.path.join(ROOT, "data/videos.csv"))):
    v["views"] = f(v["views"]); v["age"] = f(v["age_days_est"]); v["len"] = f(v["length_s"]); vids[v["channel_id"]].append(v)

def wilson(k, n, z=1.96):
    if not n: return ("", "")
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (round(100 * max(0, c - h), 1), round(100 * (c + h), 1))
def lane(c): return lab.get(c["channel_id"], {}).get("lane", "")
def inv(c): return lab.get(c["channel_id"], {}).get("invented_stories", "")
def new(c):
    hi = f(c["first_upload_days_hi"])
    return (c["all_videos_listed"] == "1" and hi is not None and hi <= 92 and 1 <= f(c["n_listed"]) <= 30
            and not (f(c["joined_days"]) is not None and f(c["joined_days"]) > hi + 60))
subs = lambda c: f(c["subs"]) or 0
tv = lambda c: f(c["total_views"]) or f(c["visible_views"]) or 0
def hours(c, share=0.3): return sum((v["views"] or 0) * (v["len"] or 0) * share / 3600 for v in vids[c["channel_id"]])
SKIP = {"true_crime", "finance_economy", "ai_tech", "non_english", "other", "news_politics", ""}

def row(name, g):
    k1 = sum(subs(c) >= 1000 for c in g); both = sum(subs(c) >= 1000 and hours(c) >= 4000 for c in g)
    hit = sum((f(c["max_views"]) or 0) >= 30000 for c in g); dead = sum(tv(c) < 1000 for c in g)
    vv = [v["views"] for c in g for v in vids[c["channel_id"]] if v["views"] is not None and v["age"] is not None and v["age"] >= 7]
    lo, hi = wilson(k1, len(g))
    spv = [subs(c) / f(c["n_listed"]) for c in g]
    return {"lane": name, "new_channels": len(g), "at_1000_subs": k1, "pct_1000_subs": round(100 * k1 / len(g), 1), "ci95_low": lo, "ci95_high": hi,
            "both_targets_est": both, "pct_both_est": round(100 * both / len(g), 1),
            "with_30k_hit": hit, "pct_hit": round(100 * hit / len(g), 1), "under_1000_views_total": dead, "pct_under_1000_views": round(100 * dead / len(g), 1),
            "videos_7d_plus": len(vv), "pct_videos_10k": round(100 * sum(x >= 10000 for x in vv) / len(vv), 1) if vv else "",
            "pct_videos_50k": round(100 * sum(x >= 50000 for x in vv) / len(vv), 1) if vv else "",
            "median_video_views": int(statistics.median(vv)) if vv else "",
            "median_subs_per_video": round(statistics.median(spv), 1), "mean_subs_per_video": round(sum(subs(c) for c in g) / sum(f(c["n_listed"]) for c in g), 1),
            "stories_look_invented_among_1000": sum(subs(c) >= 1000 and inv(c) == "yes" for c in g),
            "small_sample": "yes" if len(g) < 15 else ""}

N = [c for c in ch if new(c) and lane(c) not in SKIP]
out = [row(l, [c for c in N if lane(c) == l]) for l in sorted({lane(c) for c in N})]
out.sort(key=lambda r: -r["pct_1000_subs"])
out.append(row("ALL (usable niches)", N))
w = csv.DictWriter(open(os.path.join(ROOT, "results/odds_by_lane.csv"), "w", newline=""), list(out[0].keys())); w.writeheader(); w.writerows(out)
print("lane | new | 1k subs (%; CI) | both est | hit30k | dead | videos | %10k | %50k | med views | med subs/video | mean subs/video | invented")
for r in out:
    print(f'{r["lane"][:30]:30} {r["new_channels"]:3} | {r["at_1000_subs"]:2} ({r["pct_1000_subs"]}%; {r["ci95_low"]}-{r["ci95_high"]}) | {r["both_targets_est"]} | {r["with_30k_hit"]} ({r["pct_hit"]}%) | {r["pct_under_1000_views"]}% | {r["videos_7d_plus"]:4} | {r["pct_videos_10k"]} | {r["pct_videos_50k"]} | {r["median_video_views"]} | {r["median_subs_per_video"]} | {r["mean_subs_per_video"]} | {r["stories_look_invented_among_1000"]} {r["small_sample"]}')

# grouped lanes by age band
GROUPS = {"military": {"military_war"}, "machines (ships, railroads, aviation, vehicles)": {"ships_maritime", "railroads", "aviation", "cars_vehicles_machines", "great_lakes"},
          "places (US places, world places, cities, abandoned)": {"us_states_places", "world_places_geography", "cities_architecture", "abandoned_places"},
          "nostalgia, brands, old work": {"decades_nostalgia", "brands_business", "old_work_daily_life"},
          "engineering, industry, science": {"engineering_infrastructure", "industry_mining", "science_nature"},
          "general history, ancient, disasters, sleep": {"general_history_other", "ancient_medieval_history", "disasters", "sleep_history"}}
rows = []
for gname, ls in GROUPS.items():
    for lo, hi in [(0, 30), (30, 92)]:
        g = [c for c in N if lane(c) in ls and lo < f(c["first_upload_days_hi"]) <= hi] if lo else [c for c in N if lane(c) in ls and f(c["first_upload_days_hi"]) <= hi]
        k = sum(subs(c) >= 1000 for c in g); a, b = wilson(k, len(g))
        rows.append({"group": gname, "first_upload_days_ago": f"{lo} to {hi}", "new_channels": len(g), "at_1000_subs": k,
                     "pct": round(100 * k / len(g), 1) if g else "", "ci95_low": a, "ci95_high": b, "with_30k_hit": sum((f(c["max_views"]) or 0) >= 30000 for c in g)})
w = csv.DictWriter(open(os.path.join(ROOT, "results/odds_by_lane_by_age.csv"), "w", newline=""), list(rows[0].keys())); w.writeheader(); w.writerows(rows)
print()
for r in rows: print(r)

# topics inside the leading niches: every small channel (<20k subs), videos 7+ days old
TOP = {"military_war", "ships_maritime", "railroads", "aviation", "cars_vehicles_machines", "great_lakes"}
T = {
 "life inside / daily life of a crew": r"\b(inside|life (aboard|inside|on|in)|lived|how .{0,30}(ate|slept|survived)|24 hours|a day in)\b",
 "whole war or history 'explained' / 'entire'": r"\b(entire|explained|full story|complete history|in \d+ minutes)\b",
 "why it is still there / what happened to it": r"\b(still|what happened to|abandoned|left behind|never (left|removed|scrapped)|last (surviving|one)|museum|preserved|mothball|scrapped|graveyard|boneyard)\b",
 "what the enemy thought / 'they asked'": r"\b(thought of|they asked|what .{0,25}(said|thought|realized)|reaction|shocked when|pows?)\b",
 "engineering: why it worked or failed": r"\b(engineering|engine|design|why .{0,40}(failed|worked|couldn't|could not|never worked)|flaw|mistake|problem|disaster)\b",
 "tanks and armour": r"\b(tanks?|panzer|tiger|sherman|t-34|armou?r)\b",
 "warships and submarines": r"\b(battleships?|carriers?|destroyers?|submarines?|u-boats?|uss|hms|navy|cruisers?|ironclad)\b",
 "military aircraft": r"\b(bombers?|fighters?|b-\d+|p-\d+|f-\d+|mig|luftwaffe|air force|pilots?|jets?)\b",
 "Cold War, nuclear, missiles, bunkers": r"\b(cold war|nuclear|atomic|missiles?|bunkers?|soviet|silo|h-bomb|radar)\b",
 "World War II": r"\b(ww2|wwii|world war (ii|2|two)|194\d|nazi|german|japan|d-day|pacific|reich|hitler)\b",
 "Vietnam / Korea / modern wars": r"\b(vietnam|korea|korean|afghanistan|iraq|gulf war|falklands)\b",
 "atrocity / execution / camps": r"\b(executed|execution|tortured?|concentration camp|camp guards?|brutal|massacre|hanged)\b",
 "locomotives and railroads": r"\b(locomotives?|railroads?|railway|trains?|steam|diesel|union pacific|rails?)\b",
 "merchant and lake ships, wrecks": r"\b(freighter|steamship|ss |edmund fitzgerald|shipwrecks?|great lakes|lake (superior|michigan|erie|huron)|liner|titanic)\b",
}
rowsV = []
for c in ch:
    if lane(c) not in TOP or subs(c) >= 20000 or inv(c) == "yes": continue
    m = [v for v in vids[c["channel_id"]] if v["views"] is not None and v["age"] is not None and v["age"] >= 7]
    if len(m) < 5: continue
    med = statistics.median(v["views"] for v in m)
    for v in m: rowsV.append((c["channel_id"], v["title"], v["views"], v["views"] >= 3 * med and med >= 20))
n = len(rowsV); b10 = sum(v >= 10000 for _, _, v, _ in rowsV) / n; b50 = sum(v >= 50000 for _, _, v, _ in rowsV) / n; bb = sum(x for *_, x in rowsV) / n
print(f"\ntopic test: {len({r[0] for r in rowsV})} channels, {n} videos | baseline 10k {100*b10:.1f}% | 50k {100*b50:.1f}% | breakout {100*bb:.1f}%")
outT = []
for name, rx in T.items():
    g = [r for r in rowsV if re.search(rx, r[1], re.I)]
    if not g: continue
    k50 = sum(v >= 50000 for _, _, v, _ in g); a, b = wilson(k50, len(g))
    outT.append({"topic": name, "videos": len(g), "channels": len({r[0] for r in g}), "pct_10k": round(100 * sum(v >= 10000 for _, _, v, _ in g) / len(g), 1),
                 "pct_50k": round(100 * k50 / len(g), 1), "ci95_low_50k": a, "ci95_high_50k": b, "median_views": int(statistics.median(v for _, _, v, _ in g)),
                 "breakout_rate_pct": round(100 * sum(x for *_, x in g) / len(g), 1), "small_sample": "yes" if len(g) < 40 or len({r[0] for r in g}) < 8 else ""})
outT.sort(key=lambda r: -r["pct_50k"])
outT.append({"topic": "ALL videos in these niches", "videos": n, "channels": len({r[0] for r in rowsV}), "pct_10k": round(100 * b10, 1), "pct_50k": round(100 * b50, 1),
             "ci95_low_50k": "", "ci95_high_50k": "", "median_views": int(statistics.median(v for _, _, v, _ in rowsV)), "breakout_rate_pct": round(100 * bb, 1), "small_sample": ""})
w = csv.DictWriter(open(os.path.join(ROOT, "results/odds_by_topic_top_lanes.csv"), "w", newline=""), list(outT[0].keys())); w.writeheader(); w.writerows(outT)
for r in outT: print(f'{r["topic"][:45]:45} videos {r["videos"]:4} ch {r["channels"]:3} | 10k {r["pct_10k"]}% | 50k {r["pct_50k"]}% ({r["ci95_low_50k"]}-{r["ci95_high_50k"]}) | median {r["median_views"]} | breakout {r["breakout_rate_pct"]}% {r["small_sample"]}')
