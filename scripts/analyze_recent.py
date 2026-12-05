"""First-video research: which titles uploaded in the last 5 days got views, on which size of channel.

Reads data/recent_videos.csv (this week's uploads found through 82 search phrases) and the channel pages
of every channel with a video over 10,000 views. Writes results/first_video_*.csv.
"""
import csv, json, math, os, re, statistics, sys
sys.path.insert(0, os.path.dirname(__file__))
from ytlib import parse_count
from collections import Counter, defaultdict
ROOT = os.path.join(os.path.dirname(__file__), "..")
f = lambda x: float(x) if x not in ("", None) else None
rows = list(csv.DictReader(open(os.path.join(ROOT, "data/recent_videos.csv"))))
for r in rows:
    r["views"] = f(r["views"]); r["age"] = f(r["age_days_max"]); r["len"] = f(r["length_s"])

MIL = r"\b(ww2|wwii|ww1|wwi|world war|war|wars|battle|tanks?|panzer|sherman|tiger|t-34|submarines?|u-boats?|navy|naval|battleships?|destroyers?|carriers?|warships?|bombers?|b-17|b-24|b-29|b-52|lancaster|fighters?|pilots?|soldiers?|army|marines?|troops|nazi|ss|wehrmacht|luftwaffe|german|germans|soviet|red army|japanese|kamikaze|vietnam|korea|korean|cold war|nuclear|atomic|missiles?|silo|sniper|paratroopers?|d-day|normandy|stalingrad|pacific|pow|pows|prisoners?|generals?|hitler|stalin|churchill|patton|rommel|infantry|artillery|guns?|crew|crews|pt boat|torpedo|raf|sas|commandos?|regiment|division|military|veterans?|medic|uss|hms|fleet|invasion|blitz|front|japan|convoy|beaufighter|flying boat)\b"
OFF = r"\b(full movie|movie|film\b|drama|episode|ep\.? ?\d+|s\d+e\d+|gameplay|game\b|gaming|hoi4|war thunder|dcs|minecraft|roblox|live\b|stream|news|ukraine|ukrainian|putin|trump|biden|iran|israel|gaza|taiwan|2026|2025|today|breaking|update|asmr|reaction|podcast|trailer|shorts?|anime|dota|league|tournament|ai videos|what if|alternate|if hitler had won|shorttv|bandits|kaan|türkiye)\b"
def on_niche(t):
    if not re.search(MIL, t, re.I) or re.search(OFF, t, re.I): return False
    return sum(ord(c) < 128 for c in t) / max(len(t), 1) > 0.9      # English-alphabet titles only
five = [r for r in rows if r["age"] is not None and r["age"] <= 5.5 and r["views"] is not None and (r["len"] or 0) >= 480 and on_niche(r["title"])]

# channel facts
ch = {}
for r in five:
    p = os.path.join(ROOT, "data/raw/channels_refresh", r["channel_id"] + ".json")
    if not os.path.exists(p): p = os.path.join(ROOT, "data/raw/channels", r["channel_id"] + ".json")
    if r["channel_id"] and os.path.exists(p) and r["channel_id"] not in ch:
        d = json.load(open(p))
        if "error" in d: continue
        vs = [v for v in d.get("videos", []) if v.get("views") is not None]
        old = [v["views"] for v in vs if (v.get("age_days_max") or 0) >= 7]
        ages = [v.get("age_days_max") for v in d.get("videos", []) if v.get("age_days_max") is not None]
        ab = d.get("about") or {}
        # some /videos pages came without the header line; the About page carries the same two numbers
        if d.get("subs") is None and ab.get("about_subs_text"): d["subs"] = parse_count(ab["about_subs_text"])
        if d.get("video_count") is None and ab.get("about_video_count") is not None: d["video_count"] = ab["about_video_count"]
        ch[r["channel_id"]] = {"subs": d.get("subs"), "video_count": d.get("video_count"), "joined": ab.get("joined", ""),
                               "median_views_older": statistics.median(old) if old else None,
                               "first_upload_days": max(ages) if ages and not d.get("has_more") else None}
def size(r):
    c = ch.get(r["channel_id"])
    if not c or c["subs"] is None: return "unknown"
    s = c["subs"]
    return "under 10k" if s < 10000 else "10k to 100k" if s < 100000 else "100k to 1m" if s < 1000000 else "over 1m"

def wr(name, out):
    w = csv.DictWriter(open(os.path.join(ROOT, "results", name), "w", newline=""), list(out[0].keys())); w.writeheader(); w.writerows(out)

# A. base rate
v = [r["views"] for r in five]
base = {"videos": len(v), "median_views": statistics.median(v), "pct_1k": round(100 * sum(x >= 1000 for x in v) / len(v), 1),
        "over_10k": sum(x >= 10000 for x in v), "pct_10k": round(100 * sum(x >= 10000 for x in v) / len(v), 1),
        "over_50k": sum(x >= 50000 for x in v), "pct_50k": round(100 * sum(x >= 50000 for x in v) / len(v), 1),
        "over_100k": sum(x >= 100000 for x in v), "over_500k": sum(x >= 500000 for x in v)}
wr("first_video_base_rate_last_5_days.csv", [base]); print("BASE", base)

# B. winners with channel size
win = sorted([r for r in five if r["views"] >= 10000], key=lambda r: -r["views"])
out = []
for r in win:
    c = ch.get(r["channel_id"], {})
    out.append({"views": int(r["views"]), "age": r["age_text"], "views_per_day": int(r["views"] / max(r["age"], 0.5)), "length_min": round(r["len"] / 60),
                "title": r["title"], "channel": r["channel_name"], "channel_subs": c.get("subs", ""), "channel_size": size(r),
                "channel_videos": c.get("video_count", ""), "channel_joined": c.get("joined", ""), "channel_first_upload_days": c.get("first_upload_days", ""),
                "channel_typical_views_older_videos": int(c["median_views_older"]) if c.get("median_views_older") is not None else "",
                "times_channel_typical": round(r["views"] / c["median_views_older"], 1) if c.get("median_views_older") else "",
                "url": "https://www.youtube.com/watch?v=" + r["video_id"]})
wr("first_video_winners_last_5_days.csv", out)
print("winners", len(out), Counter(o["channel_size"] for o in out))

# C. title patterns among the last-5-days set
PAT = {
 "contains 'inside'": r"\binside\b",
 "'how N men lived / ate / slept / survived'": r"\b(how \d+ men|how .{0,30}(lived|ate|slept|survived))\b",
 "'life inside / life aboard / real life'": r"\b(life (inside|aboard|on|in)|real life|living inside|lived inside)\b",
 "'24 hours' / 'a day' / 'one night'": r"\b(24 hours|a day|one night|one day|\d+ hours|\d+ days|months inside|one year)\b",
 "starts with Why (statement)": r"^\W*why\b[^?]*$",
 "starts with Why (question)": r"^\W*why\b.*\?",
 "starts with How": r"^\W*how\b",
 "starts with What": r"^\W*what\b",
 "'ranked' / 'every ... ranked'": r"\branked\b",
 "starts with 'Every'": r"^\W*every\b",
 "'until' / 'then' twist (X did Y, until Z)": r"(\buntil\b|—\s*then\b|\bthen (came|they|he|it)\b)",
 "'laughed' / 'mocked' / 'ignored' / 'thought'": r"\b(laughed|laughing|mocked|ignored|dismissed|underestimated|thought (it|they|he)|didn't believe|couldn't believe)\b",
 "'they' as first word": r"^\W*they\b",
 "'the real reason' / 'truth' / 'really' / 'actually'": r"\b(real reason|truth|really|actually|real story)\b",
 "a number of men or a crew size": r"\b\d+ (men|man|sailors|soldiers|crew)\b",
 "named machine (tank, ship or aircraft model)": r"\b(sherman|tiger|panther|t-34|panzer|stug|kv-1|is-2|churchill|b-17|b-24|b-29|b-52|lancaster|spitfire|mustang|p-51|bf 109|zero|uss \w+|hms \w+|yamato|bismarck|iowa|u-boat|pt boat|f-\d+|mig)\b",
 "tanks": r"\b(tanks?|panzer|sherman|tiger|panther|t-34|stug|armou?r)\b",
 "ships, boats and submarines": r"\b(ships?|navy|naval|battleships?|destroyers?|carriers?|warships?|submarines?|u-boats?|pt boat|torpedo|uss|hms|fleet)\b",
 "aircraft and aircrew": r"\b(bombers?|b-17|b-24|b-29|b-52|lancaster|fighters?|pilots?|aircraft|plane|luftwaffe|raf)\b",
 "nuclear, missiles, Cold War": r"\b(nuclear|atomic|missiles?|silo|cold war|soviet union|h-bomb)\b",
 "Vietnam": r"\bvietnam\b",
 "German / Nazi / SS in title": r"\b(german|germans|nazi|ss|wehrmacht|hitler|reich)\b",
 "'documentary' in title": r"\bdocumentary\b",
 "question mark": r"\?",
 "two sentences or a dash twist": r"([.?!]\s+\S|\s[—–-]\s)",
 "ALL CAPS word (4+ letters)": None,
}
def has(k, t): return bool(re.search(r"\b[A-Z]{4,}\b", t)) if PAT[k] is None else bool(re.search(PAT[k], t, re.I))
outp = []
for k in PAT:
    g = [r for r in five if has(k, r["title"])]; o = [r for r in five if not has(k, r["title"])]
    if not g: continue
    outp.append({"pattern": k, "videos": len(g), "median_views": int(statistics.median(r["views"] for r in g)),
                 "pct_over_10k": round(100 * sum(r["views"] >= 10000 for r in g) / len(g), 1), "pct_over_10k_without": round(100 * sum(r["views"] >= 10000 for r in o) / len(o), 1),
                 "pct_over_100k": round(100 * sum(r["views"] >= 100000 for r in g) / len(g), 1), "pct_over_100k_without": round(100 * sum(r["views"] >= 100000 for r in o) / len(o), 1),
                 "over_100k": sum(r["views"] >= 100000 for r in g), "small_sample": "yes" if len(g) < 40 else ""})
outp.sort(key=lambda r: -r["pct_over_10k"])
wr("first_video_title_patterns_last_5_days.csv", outp)
for r in outp: print(f'{r["pattern"][:46]:46} n={r["videos"]:4} med {r["median_views"]:6} | 10k {r["pct_over_10k"]:5}% (vs {r["pct_over_10k_without"]}) | 100k {r["pct_over_100k"]:4}% (vs {r["pct_over_100k_without"]}) [{r["over_100k"]}] {r["small_sample"]}')

# D. views by size of channel (only channels whose page was read: every channel with a video over 10,000 views,
#    plus channels read earlier in this research). Videos on unread channels are almost all under 10,000 views.
def is_new(c):
    return bool(c) and c.get("first_upload_days") is not None and c["first_upload_days"] <= 92
outs = []
for label in ["under 10k", "10k to 100k", "100k to 1m", "over 1m", "unknown"]:
    g = [r for r in five if size(r) == label]
    if not g: continue
    v = [r["views"] for r in g]
    outs.append({"channel_subscribers": label, "videos": len(g), "median_views": int(statistics.median(v)), "over_10k": sum(x >= 10000 for x in v),
                 "over_50k": sum(x >= 50000 for x in v), "over_100k": sum(x >= 100000 for x in v), "over_500k": sum(x >= 500000 for x in v), "best": int(max(v))})
wr("first_video_views_by_channel_size_last_5_days.csv", outs)
print(); [print(o) for o in outs]

# E. winners on small or new channels
small = []
for r in win:
    c = ch.get(r["channel_id"])
    if not c or c["subs"] is None: continue
    if c["subs"] < 10000 or is_new(c):
        small.append({"views": int(r["views"]), "age": r["age_text"], "length_min": round(r["len"] / 60), "title": r["title"], "channel": r["channel_name"],
                      "channel_subs": c["subs"], "channel_videos": c["video_count"], "channel_first_upload_days": c["first_upload_days"] if c["first_upload_days"] is not None else "",
                      "channel_joined": c["joined"], "channel_typical_views_older_videos": int(c["median_views_older"]) if c["median_views_older"] is not None else "",
                      "url": "https://www.youtube.com/watch?v=" + r["video_id"]})
if small: wr("first_video_winners_small_or_new_channels.csv", small)
print("\nSMALL OR NEW CHANNEL WINNERS", len(small))
for s in small: print(f'{s["views"]:>8} {s["age"]:>10} {s["length_min"]:>3}m | {s["title"][:88]} / {s["channel"][:20]} subs={s["channel_subs"]} vids={s["channel_videos"]} first={s["channel_first_upload_days"]} typ={s["channel_typical_views_older_videos"]}')

# F. subject areas among the last-5-days set
SUBJ = {
 "nuclear submarines": r"\b(nuclear|ballistic|attack|missile) submarines?\b|\bnuclear subs?\b",
 "submarines, any": r"\bsubmarines?\b|\bu-boats?\b",
 "battleships": r"\bbattleships?\b|\biowa\b|\byamato\b|\bbismarck\b",
 "aircraft carriers": r"\b(aircraft )?carriers?\b",
 "destroyers, PT boats, small warships": r"\bdestroyers?\b|\bpt boats?\b|\btorpedo boats?\b|\bcorvettes?\b",
 "tanks": PAT["tanks"], "bombers and bomber crews": r"\bbombers?\b|\bb-17\b|\bb-24\b|\bb-29\b|\bb-52\b|\blancaster\b",
 "nuclear weapons, missiles, silos": r"\bnuclear (bomb|missile|weapon|war)s?\b|\bmissile silo\b|\bicbm\b|\batomic\b|\bh-bomb\b|\bminuteman\b|\btitan ii\b",
 "special forces (SAS and similar)": r"\bsas\b|\bspecial forces\b|\bcommandos?\b|\bdelta force\b|\bseals?\b",
 "German soldiers / what Germans thought": r"\bgermans?\b.*\b(thought|believe|reacted|shocked|feared|found strange|expected)\b|\bgerman (soldiers?|pows?|women|generals?)\b",
 "Vietnam": r"\bvietnam\b", "Australia / Britain / Canada named": r"\b(australia'?s?|australian|britain'?s?|british|canada'?s?|canadian)\b",
}
outs = []
for k, pat in SUBJ.items():
    g = [r for r in five if re.search(pat, r["title"], re.I)]
    if not g: continue
    sm = [r for r in g if size(r) == "under 10k"]
    outs.append({"subject": k, "videos": len(g), "median_views": int(statistics.median(r["views"] for r in g)), "over_10k": sum(r["views"] >= 10000 for r in g),
                 "pct_over_10k": round(100 * sum(r["views"] >= 10000 for r in g) / len(g), 1), "over_100k": sum(r["views"] >= 100000 for r in g),
                 "pct_over_100k": round(100 * sum(r["views"] >= 100000 for r in g) / len(g), 1),
                 "over_10k_on_channels_under_10k_subs": sum(r["views"] >= 10000 for r in sm), "small_sample": "yes" if len(g) < 40 else ""})
outs.sort(key=lambda r: -r["pct_over_100k"]); wr("first_video_subjects_last_5_days.csv", outs)
print(); [print(f'{o["subject"][:40]:40} n={o["videos"]:4} med {o["median_views"]:6} 10k {o["over_10k"]:3} ({o["pct_over_10k"]}%) 100k {o["over_100k"]:2} ({o["pct_over_100k"]}%) small-ch 10k+ {o["over_10k_on_channels_under_10k_subs"]} {o["small_sample"]}') for o in outs]

# G. title form among winners on channels under 10k subscribers, against all videos
smallwin = [r for r in win if size(r) == "under 10k"]
for lab, fn in [("ends with a question mark", lambda t: t.strip().endswith("?")), ("starts with Why/How/What/Where", lambda t: bool(re.match(r"^\W*(why|how|what|where)\b", t, re.I))),
                ("contains 'still'", lambda t: bool(re.search(r"\bstill\b", t, re.I)))]:
    a = sum(fn(r["title"]) for r in smallwin); b = sum(fn(r["title"]) for r in five)
    big = [r for r in smallwin if r["views"] >= 50000]
    print(f"{lab}: {a} of {len(smallwin)} small-channel winners ({100*a/len(smallwin):.0f}%), {sum(fn(r['title']) for r in big)} of {len(big)} over 50k, against {b} of {len(five)} of all videos ({100*b/len(five):.0f}%)")

# H. brand-new channels (first upload 14 days ago or less) among the winners
new14 = defaultdict(list)
for r in five:
    c = ch.get(r["channel_id"])
    if c and c.get("first_upload_days") is not None and c["first_upload_days"] <= 14: new14[r["channel_name"]].append(r)
print("\nNEW CHANNELS (first upload <= 14 days) with a video over 10k:")
outn = []
for name, vs in sorted(new14.items(), key=lambda kv: -max(v["views"] for v in kv[1])):
    c = ch[vs[0]["channel_id"]]
    for v in sorted(vs, key=lambda v: -v["views"]):
        outn.append({"channel": name, "channel_subs": c["subs"], "channel_videos": c["video_count"], "channel_first_upload_days": c["first_upload_days"], "views": int(v["views"]), "age": v["age_text"], "length_min": round(v["len"] / 60), "title": v["title"]})
        print(f'  {name[:22]:22} subs={c["subs"]} vids={c["video_count"]} first={c["first_upload_days"]}d | {int(v["views"]):>7} {v["age_text"]:>9} | {v["title"][:90]}')
if outn: wr("first_video_new_channels_last_5_days.csv", outn)
