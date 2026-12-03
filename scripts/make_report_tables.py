"""Build the markdown tables used in REPORT.md from the CSV results (so no number is typed by hand)."""
import csv, os, re
from collections import defaultdict

ROOT = os.path.join(os.path.dirname(__file__), "..")
OUT = os.path.join(ROOT, "results", "report_tables")
os.makedirs(OUT, exist_ok=True)


def f(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def rd(p):
    return list(csv.DictReader(open(os.path.join(ROOT, p))))


def n(x):
    v = f(x)
    return "" if v is None else f"{int(round(v)):,}"


def md(name, header, rows):
    lines = ["| " + " | ".join(header) + " |", "|" + "|".join("---" for _ in header) + "|"]
    lines += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    open(os.path.join(OUT, name + ".md"), "w").write("\n".join(lines) + "\n")
    return "\n".join(lines)


labels = {r["channel_id"]: r for r in rd("data/channel_labels.csv")}
chans = rd("data/channels.csv")
cby = {c["channel_id"]: c for c in chans}
vids = defaultdict(list)
for v in rd("data/videos.csv"):
    vids[v["channel_id"]].append(v)

NICE = {"military_war": "Military and war history", "us_states_places": "US states, towns and regions",
        "decades_nostalgia": "Life in past decades (nostalgia)", "railroads": "Railroads", "ships_maritime": "Ships and maritime",
        "great_lakes": "Great Lakes", "cars_vehicles_machines": "Cars, vehicles and machines", "aviation": "Aviation",
        "engineering_infrastructure": "Engineering and infrastructure", "brands_business": "Brands and business history",
        "old_work_daily_life": "Old work and daily life", "industry_mining": "Industry and mining",
        "abandoned_places": "Abandoned places", "world_places_geography": "World places and geography",
        "science_nature": "Science and nature", "general_history_other": "General history (other)",
        "disasters": "Disasters", "cities_architecture": "Cities and architecture", "ancient_medieval_history": "Ancient and medieval history",
        "sleep_history": "Sleep history", "survival_exploration": "Survival and exploration", "true_crime": "True crime (excluded)",
        "finance_economy": "Finance and economy (excluded)", "ai_tech": "AI and tech (excluded)", "drama_stories": "Invented drama stories",
        "space": "Space", "news_politics": "News and politics", "non_english": "Non-English", "other": "Other / unrelated"}
nice = lambda k: NICE.get(k, k.replace("_", " "))


def age(c):
    est, hi = f(c["first_upload_days_est"]), f(c["first_upload_days_hi"])
    if est is None:
        return "more than listed"
    lo = 2 * est - hi
    return f"{est:.0f} days" if hi - lo < 1.5 else f"{lo:.0f} to {hi:.0f} days"


def top_videos(cid, k=3):
    vs = sorted([v for v in vids[cid] if f(v["views"]) is not None], key=lambda v: -f(v["views"]))[:k]
    return "<br>".join(f'[{v["title"].replace("|", "/").strip()}](https://www.youtube.com/watch?v={v["video_id"]}) ({n(v["views"])})' for v in vs)


# ---- Step 3 / 5 / 6 by lane and by family
for key in ("lane", "family"):
    r3 = rd(f"results/step3_small_channel_breakouts_by_{key}.csv")
    lab = (lambda k: nice(k)) if key == "lane" else (lambda k: k.replace("_", " "))
    md(f"step3_{key}", ["Niche", "Small active channels", "With a 50k+ video", "Share", "95% range", "Typical video (median views)", "Small sample?"],
       [[lab(r[key]) if r[key] != "ALL" else "**All**", r["small_active_channels"], r["with_50k_video"], f'{r["breakout_share_pct"]}%',
         f'{r["ci95_low"]} to {r["ci95_high"]}%', n(r["median_views_typical_video"]), r["small_sample"]] for r in r3])
    r5 = rd(f"results/step5_subs_per_100_views_by_{key}.csv")
    md(f"step5_{key}", ["Niche", "Channels", "Median subscribers per 100 views", "Middle half", "Views needed for 1,000 subscribers", "Small sample?"],
       [[lab(r[key]) if r[key] != "ALL" else "**All**", r["channels"], r["median_subs_per_100_views"], f'{r["p25"]} to {r["p75"]}',
         n(r["views_for_1000_subs_at_median"]), r["small_sample"]] for r in r5])
    r6 = rd(f"results/step6_new_channel_crowding_by_{key}.csv")
    md(f"step6_{key}", ["Niche", "New channels", "With a 30k+ hit", "Hit share", "Struggling", "Struggling share", "Already at 1,000 subs", "Small sample?"],
       [[lab(r[key]) if r[key] != "ALL" else "**All**", r["new_channels"], r["with_hit_30k"], f'{r["hit_share_pct"]}%', r["struggling"],
         f'{r["struggling_share_pct"]}%', r["already_1000_subs"], r["small_sample"]] for r in r6])

# ---- Step 4: young channels
EXCL = {"true_crime", "finance_economy", "ai_tech", "drama_stories", "non_english", "other", "news_politics"}
y = rd("results/step4_young_channels_hitting_target.csv")
rows = []
for r in y:
    cid = r["url"].rsplit("/", 1)[1]
    c = cby[cid]
    best = max(f(v["views"]) or 0 for v in vids[cid])
    if best < 100000 or r["lane"] in EXCL:
        continue
    note = []
    if r["account_older_than_videos"]:
        note.append("account older than its videos")
    if r["invented_stories"] == "yes":
        note.append("stories look invented")
    rows.append([f'[{r["name"].strip()}]({r["url"]})', nice(r["lane"]) if r["lane"] else r["family"].replace("_", " "), age(c),
                 r["videos"], n(r["subs"]), n(r["lifetime_views"]), top_videos(cid), "; ".join(note)])
md("step4_young_100k", ["Channel", "Topic", "First upload", "Videos", "Subscribers", "Lifetime views", "Best three videos (views)", "Note"], rows)
print("step4 rows:", len(rows))

# ---- proof tables for the options
def proof(name, names):
    rows = []
    for nm in names:
        c = next((c for c in chans if c["name"].strip() == nm), None)
        if not c:
            print("missing", nm); continue
        first = age(c) if c["first_upload_days_est"] else f'account opened {c["joined"]}'
        rows.append([f'[{nm}]({c["url"]})', first, n(c["video_count"]), n(c["subs"]), n(c["total_views"]), top_videos(c["channel_id"])])
    md(name, ["Channel", "First upload", "Videos", "Subscribers", "Lifetime views", "Best three listed videos (views)"], rows)

proof("proof_military", ["Lived Inside", "AWM Cold War", "The Entire War", "VECT0R", "War X-Ray", "Battle Rewind WW2", "Final Berth"])
proof("proof_places", ["Unseen Washington", "Colorado Back Roads", "Michigan Revealed", "Faded Texas", "Beyond Atlanta", "Wisconsin Memory Mile", "Unseen Planet TV"])
proof("proof_transport", ["Shaft Alley", "Final Berth", "The Keeper's Logbook", "Right of Way Files.", "Age of Rails", "The American Sidefile", "Rail Mechanics"])
proof("proof_nostalgia", ["The America We Knew", "Then Nobody Did", "Bygone America", "The British Time Capsule"])

# ---- Step 7
t = rd("results/step7_title_features_promising.csv")
md("step7_features", ["Title feature", "Titles", "Channels", "Breakout rate", "Rate without it", "Lift", "p-value", "Reached 50k+ views", "Without it", "Small sample?"],
   [[r["feature"].replace("|", "/"), n(r["titles_with"]), r["channels_with"], f'{r["breakout_rate_pct"]}%', f'{r["rate_without_pct"]}%', r["lift_vs_baseline"],
     r["p_value"], f'{r["share_with_50k_views_pct"]}%', f'{r["share_50k_without_pct"]}%', r["small_sample"]] for r in t])
for tag, k in (("military", 25), ("transport", 20), ("america", 15)):
    tr = [r for r in rd(f"results/step7_titles_{tag}.csv") if r["breakout"] == "1"]
    tr.sort(key=lambda r: -int(r["views"]))
    md(f"step7_breakouts_{tag}", ["Views", "Times its channel's median", "Channel", "Title"],
       [[n(r["views"]), f'{float(r["ratio"]):.0f}x', r["channel"].strip(), f'[{r["title"].replace("|", "/").strip()}](https://www.youtube.com/watch?v={r["video_id"]})'] for r in tr[:k]])
print("done")

# ---- extra tables added for the final report
import statistics
def wcsv(path, rows):
    w = csv.DictWriter(open(os.path.join(ROOT, path), "w", newline=""), list(rows[0].keys())); w.writeheader(); w.writerows(rows)

# search page summary (Step 2)
sr = rd("data/search_results.csv")
PG = {"A": "Default search (any age)", "B": "Uploaded this month, over 20 min", "C": "Uploaded this month, 3 to 20 min"}
rows = []
for pg in "ABC":
    v = [f(r["views"]) for r in sr if r["page"] == pg and f(r["views"]) is not None]
    rows.append({"page": PG[pg], "search_pages": len({r["keyword"] for r in sr if r["page"] == pg}), "videos": len(v),
                 "median_views": int(statistics.median(v)), "pct_with_50k_views": round(100 * sum(x >= 50000 for x in v) / len(v), 1),
                 "pct_under_1000_views": round(100 * sum(x < 1000 for x in v) / len(v), 1)})
wcsv("results/step2_search_page_summary.csv", rows)
md("step2_search_pages", ["Search page", "Pages read", "Videos listed", "Median views", "With 50k+ views", "Under 1,000 views"],
   [[r["page"], r["search_pages"], n(r["videos"]), n(r["median_views"]), f'{r["pct_with_50k_views"]}%', f'{r["pct_under_1000_views"]}%'] for r in rows])
print("search rows", len(sr), "distinct channels", len({r["channel_id"] for r in sr}), "keywords", len({r["keyword"] for r in sr}), "families", len({r["family"] for r in sr}))
subs = [f(c["subs"]) or 0 for c in chans]
print("channels", len(chans), "videos", sum(len(v) for v in vids.values()), "subs<1k", sum(s < 1000 for s in subs), "1k-20k", sum(1000 <= s < 20000 for s in subs),
      "20k-100k", sum(20000 <= s < 100000 for s in subs), "100k+", sum(s >= 100000 for s in subs))

def lane(c): return labels.get(c["channel_id"], {}).get("lane", "")
def fmt(c): return labels.get(c["channel_id"], {}).get("format", "")
def inv(c): return labels.get(c["channel_id"], {}).get("invented_stories", "")
def young(c, d=92): return c["all_videos_listed"] == "1" and f(c["first_upload_days_hi"]) is not None and f(c["first_upload_days_hi"]) <= d
def old_acct(c): return f(c["joined_days"]) is not None and f(c["first_upload_days_hi"]) is not None and f(c["joined_days"]) > f(c["first_upload_days_hi"]) + 60
def small_active(c): return f(c["subs"]) is not None and f(c["subs"]) < 20000 and (f(c["n_long8_last6mo"]) or 0) >= 3

# Step 6b: new channels by lane with re-used accounts removed
LANES = ["military_war", "science_nature", "cars_vehicles_machines", "aviation", "us_states_places", "engineering_infrastructure",
         "railroads", "ships_maritime", "great_lakes", "decades_nostalgia", "brands_business", "world_places_geography",
         "abandoned_places", "industry_mining", "old_work_daily_life", "disasters", "general_history_other"]
rows = []
for ln in LANES:
    g = [c for c in chans if lane(c) == ln and young(c) and 1 <= f(c["n_listed"]) <= 30 and not old_acct(c)]
    if not g: continue
    hit = sum((f(c["max_views"]) or 0) >= 30000 for c in g); k1 = sum((f(c["subs"]) or 0) >= 1000 for c in g)
    rows.append({"lane": ln, "new_channels": len(g), "with_hit_30k": hit, "hit_share_pct": round(100 * hit / len(g), 1),
                 "with_1000_subs": k1, "pct_1000_subs": round(100 * k1 / len(g), 1),
                 "of_those_stories_look_invented": sum(1 for c in g if (f(c["subs"]) or 0) >= 1000 and inv(c) == "yes"),
                 "small_sample": "yes" if len(g) < 15 else ""})
rows.sort(key=lambda r: -r["pct_1000_subs"])
wcsv("results/step6b_new_channels_clean_accounts_by_lane.csv", rows)
md("step6b_lane", ["Niche", "New channels", "With a 30k+ hit", "Hit share", "At 1,000 subs", "Share at 1,000 subs", "Small sample?"],
   [[nice(r["lane"]), r["new_channels"], r["with_hit_30k"], f'{r["hit_share_pct"]}%', r["with_1000_subs"], f'{r["pct_1000_subs"]}%', r["small_sample"]] for r in rows])

# format of the small channels that broke out, by lane (labels are a model's reading of titles)
FM = ["documentary", "template_series", "listicle", "story_narration", "real_footage", "compilation_reupload", "other"]
rows = []
for ln in LANES:
    g = [c for c in chans if lane(c) == ln and small_active(c)]
    b = [c for c in g if (f(c["n_50k_last6mo"]) or 0) >= 1]
    if not b: continue
    r = {"lane": ln, "breakout_channels": len(b)}
    for k in FM: r[k] = f"{sum(fmt(c) == k for c in b)} of {sum(fmt(c) == k for c in g)}"
    r["breakouts_with_invented_stories"] = sum(inv(c) == "yes" for c in b)
    r["breakouts_list_or_template"] = sum(fmt(c) in ("listicle", "template_series") for c in b)
    rows.append(r)
wcsv("results/extra_format_of_breakout_channels_by_lane.csv", rows)
md("format_lane", ["Niche", "Breakout channels", "Documentary", "Same-formula series", "List videos", "Story narration", "Real footage", "List or formula share", "Stories look invented"],
   [[nice(r["lane"]), r["breakout_channels"], r["documentary"], r["template_series"], r["listicle"], r["story_narration"], r["real_footage"],
     f'{r["breakouts_list_or_template"]} of {r["breakout_channels"]}', r["breakouts_with_invented_stories"]] for r in rows])

# Step 4b, pace, length, benchmarks, extra title tests, idea check
r = rd("results/step4b_new_channels_vs_target_by_age.csv")
md("step4b", ["First upload (days ago)", "New channels", "At 1,000 subs", "Share", "With 100k+ lifetime views", "Est. 4,000+ hours (20% watched)", "Est. 4,000+ hours (30% watched)", "Both targets (30% watched)", "Median subs", "Median lifetime views"],
   [[x["first_upload_days_ago"].replace("0 to 92", "**All (0 to 92)**"), x["new_channels"], x["with_1000_subs"], f'{x["pct_1000_subs"]}%', x["with_100k_views"], x["est_4000h_if_20pct_watched"],
     x["est_4000h_if_30pct_watched"], x["both_1000_subs_and_4000h_at_30pct"], n(x["median_subs"]), n(x["median_lifetime_views"])] for x in r])
r = rd("results/extra_new_channel_benchmarks_by_age.csv")
md("benchmarks", ["First upload (days ago)", "New channels", "Median lifetime views", "Top quarter starts at", "Top tenth starts at", "Median subs", "Top quarter starts at", "Top tenth starts at"],
   [[x["first_upload_days_ago"], x["new_channels"], n(x["views_median"]), n(x["views_top_quarter_starts_at"]), n(x["views_top_tenth_starts_at"]),
     n(x["subs_median"]), n(x["subs_top_quarter_starts_at"]), n(x["subs_top_tenth_starts_at"])] for x in r])
r = rd("results/extra_new_channels_by_upload_pace.csv")
md("pace", ["Uploads per week", "New channels", "With a 30k+ hit", "Hit share", "At 1,000 subs"],
   [[x["uploads_per_week"], x["new_channels"], x["with_hit_30k"], f'{x["hit_pct"]}%', x["with_1000_subs"]] for x in r])
r = rd("results/extra_new_channels_by_video_length.csv")
md("length", ["Typical video length (min)", "New channels", "With a 30k+ hit", "Hit share", "At 1,000 subs"],
   [[x["typical_length_min"], x["new_channels"], x["with_hit_30k"], f'{x["hit_pct"]}%', x["with_1000_subs"]] for x in r])
r = rd("results/step7_more_title_patterns.csv")
md("step7_extra", ["Title pattern", "Titles", "Channels", "Breakout rate", "Rate without it", "p-value", "Reached 50k+ views", "Without it", "Small sample?"],
   [[x["feature"], n(x["titles_with"]), x["channels_with"], f'{x["breakout_rate_pct"]}%', f'{x["rate_without_pct"]}%', x["p_value"],
     f'{x["share_with_50k_views_pct"]}%', f'{x["share_50k_without_pct"]}%', x["small_sample"]] for x in r])
r = rd("results/extra_video_idea_demand_check.csv")
def vlink(t, i): return f'[{t.replace("|", "/").strip()}](https://www.youtube.com/watch?v={i})' if i else ""
md("ideas_all", ["Subject", "Existing videos with 100k+ views", "Biggest existing video (views)", "Long videos uploaded this month", "Their median views", "Best of them (views)"],
   [[x["idea"], x["alltime_with_100k_views"], f'{vlink(x["biggest_video"], x["biggest_video_id"])} ({n(x["biggest_video_views"])})' if x["biggest_video"] else "",
     x["this_month_long_on_topic"], n(x["this_month_median_views"]),
     f'{vlink(x["this_month_biggest"], x["this_month_biggest_id"])} ({n(x["this_month_biggest_views"])})' if x["this_month_biggest"] else ""] for x in r])
print("extra tables done")

# ---- update: odds by niche, odds by topic type, second demand check
r = rd("results/odds_by_lane.csv")
md("odds_lane", ["Niche", "New channels", "At 1,000 subs", "Share", "95% range", "Both targets (est.)", "With a 30k+ hit", "Videos counted", "Videos over 10k", "Videos over 50k", "Small sample?"],
   [[nice(x["lane"]) if not x["lane"].startswith("ALL") else "**All usable niches**", x["new_channels"], x["at_1000_subs"], f'{x["pct_1000_subs"]}%', f'{x["ci95_low"]} to {x["ci95_high"]}%',
     x["both_targets_est"], f'{x["with_30k_hit"]} ({x["pct_hit"]}%)', n(x["videos_7d_plus"]), f'{x["pct_videos_10k"]}%', f'{x["pct_videos_50k"]}%', x["small_sample"]]
    for x in r if int(x["new_channels"]) >= 6 or x["lane"].startswith("ALL")])
r = rd("results/odds_by_topic_top_lanes.csv")
md("odds_topic", ["Topic type (matched on title words)", "Videos", "Channels", "Over 10k views", "Over 50k views", "95% range for 50k", "Median views", "Small sample?"],
   [[x["topic"] if not x["topic"].startswith("ALL") else "**All videos in these niches**", n(x["videos"]), x["channels"], f'{x["pct_10k"]}%', f'{x["pct_50k"]}%',
     f'{x["ci95_low_50k"]} to {x["ci95_high_50k"]}%' if x["ci95_low_50k"] != "" else "", n(x["median_views"]), x["small_sample"]] for x in r])
r = rd("results/extra_video_idea_demand_check_life_inside.csv")
md("ideas_life", ["Subject", "Existing videos with 100k+ views", "Biggest existing video (views)", "Long videos uploaded this month", "Of those, over 10k", "Their median views", "Best of them (views)"],
   [[x["idea"], x["alltime_with_100k_views"], f'{vlink(x["biggest_video"], x["biggest_video_id"])} ({n(x["biggest_video_views"])})' if x["biggest_video"] else "",
     x["this_month_long_on_topic"], x["this_month_with_10k_views"], n(x["this_month_median_views"]),
     f'{vlink(x["this_month_biggest"], x["this_month_biggest_id"])} ({n(x["this_month_biggest_views"])})' if x["this_month_biggest"] else ""] for x in r])
print("update tables done")
