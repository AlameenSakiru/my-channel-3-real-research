"""Step 7: which title features go with breakouts on small channels.

A video is a breakout when it has at least 3 times its own channel's median views.
Only videos at least 7 days old are used (newer ones have not finished collecting views),
and only channels under 20,000 subscribers with at least 8 such videos.

usage: analyze_titles.py [family,family,...]   (no argument = all families except the controls)
"""
import csv, math, os, re, statistics, sys
from collections import defaultdict

ROOT = os.path.join(os.path.dirname(__file__), "..")
OUT = os.path.join(ROOT, "results")
os.makedirs(OUT, exist_ok=True)
CONTROLS = {"true_crime_control", "finance_control", "ai_tools_control"}
want = set(sys.argv[1].split(",")) if len(sys.argv) > 1 and sys.argv[1] != "all" and not sys.argv[1].startswith("lane:") else None
tag = sys.argv[2] if len(sys.argv) > 2 else ("selected" if want else "all")
MAXSUBS = 20000


def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


chans = {c["channel_id"]: c for c in csv.DictReader(open(os.path.join(ROOT, "data/channels.csv")))}
# "lane:a,b" as first argument selects by lane label (data/channel_labels.csv) instead of family
LANE_MODE = len(sys.argv) > 1 and sys.argv[1].startswith("lane:")
if LANE_MODE:
    want = set(sys.argv[1][5:].split(","))
    lab = {r["channel_id"]: r["lane"] for r in csv.DictReader(open(os.path.join(ROOT, "data/channel_labels.csv")))}
    for cid, c in chans.items():
        c["family"] = lab.get(cid, "")
by_ch = defaultdict(list)
for v in csv.DictReader(open(os.path.join(ROOT, "data/videos.csv"))):
    v["views"] = num(v["views"]); v["age"] = num(v["age_days_est"]); v["len"] = num(v["length_s"])
    by_ch[v["channel_id"]].append(v)

DANGER = r"\b(dead|deadly|deadliest|death|deaths|died|die|dies|kill|killed|killer|kills|killing|disaster|disasters|tragedy|tragic|doomed|fatal|sank|sinking|sunk|wreck|wrecked|collapse|collapsed|destroyed|destroy|explosion|exploded|danger|dangerous|catastrophe|catastrophic|nightmare|horror|lethal|toxic|swallowed|vanished|lost)\b"
FEATURES = {
    "hiding / hidden / secret": r"\b(hiding|hidden|hides|hid|secret|secrets)\b",
    "nobody talks about / no one talks about": r"\b(nobody|no one|no-one)\s+(talks?|told|tells?|knows?|remembers?|mentions?|noticed|explains?)\b",
    "still": r"\bstill\b",
    "danger words": DANGER,
    "most": r"\bmost\b",
    "biggest / largest": r"\b(biggest|largest|longest|tallest|deepest|greatest)\b",
    "last": r"\blast\b",
    "first": r"\bfirst\b",
    "only": r"\bonly\b",
    "any of most/biggest/last/first/only": r"\b(most|biggest|largest|longest|tallest|deepest|greatest|last|first|only)\b",
    "never / nobody / no one": r"\b(never|nobody|no one|no-one)\b",
    "starts with Why": r"^\W*why\b",
    "starts with How": r"^\W*how\b",
    "starts with What": r"^\W*what\b",
    "contains 'why' anywhere": r"\bwhy\b",
    "a year (e.g. 1913)": r"\b(1[0-9]\d\d|20[0-2]\d)\b(?!s)",
    "a decade (e.g. 1970s)": r"\b(1[0-9]\d0|20[0-2]0)'?s\b",
    "hype words": r"\b(terrifying|shocking|shocked|insane|horrifying|unbelievable|incredible|mysterious|bizarre|chilling|scary|creepy|mind[- ]blowing|stunned|stunning|crazy|nightmare|disturbing|haunting|eerie)\b",
    "two sentences (. ? ! mid-title)": r"[.?!]\s+\S",
    "separator ( : | - or dash )": r"(\s[-–—|]\s|:\s|\s—|—\s)",
    "question mark": r"\?",
    "a number (not a year)": r"(?<![\d$])\b(?!1[0-9]\d\d\b|20[0-2]\d\b)\d{1,3}(,\d{3})*\b",
    "abandoned / forgotten / lost": r"\b(abandoned|forgotten|lost|vanished|disappeared|erased|ghost)\b",
    "america / american / us": r"\b(america|american|america's|u\.s\.|usa|us)\b",
    "ALL CAPS word (4+ letters)": None,
    "for sleep / to fall asleep": r"\b(sleep|asleep|bedtime|relaxing)\b",
    "full documentary / documentary": r"\bdocumentary\b",
    "what happened / what they found": r"\bwhat (really )?(happened|they found|went wrong|lies|is)\b",
    "truth / real reason / actually / really": r"\b(truth|real reason|actually|really|real story)\b",
}


def has(feat, title):
    if feat == "ALL CAPS word (4+ letters)":
        return bool(re.search(r"\b[A-Z]{4,}\b", title))
    return bool(re.search(FEATURES[feat], title, re.I))


rows = []
n_channels = 0
for cid, vs in by_ch.items():
    c = chans.get(cid)
    if not c:
        continue
    fam = c["family"]
    if want is not None and fam not in want:
        continue
    if want is None and fam in CONTROLS:
        continue
    subs = num(c["subs"])
    if subs is None or subs >= MAXSUBS:
        continue
    mature = [v for v in vs if v["views"] is not None and v["age"] is not None and v["age"] >= 7]
    if len(mature) < 8:
        continue
    med = statistics.median(v["views"] for v in mature)
    if med < 20:      # channels with almost no views make "3 times the median" meaningless
        continue
    n_channels += 1
    for v in mature:
        rows.append({"channel_id": cid, "channel": c["name"], "family": fam, "subs": int(subs),
                     "title": v["title"], "views": int(v["views"]), "channel_median": med,
                     "ratio": round(v["views"] / med, 2), "breakout": int(v["views"] >= 3 * med),
                     "hit50k": int(v["views"] >= 50000),
                     "length_min": round(v["len"] / 60, 1) if v["len"] else "", "age_days": v["age"],
                     "video_id": v["video_id"]})

N = len(rows)
B = sum(r["breakout"] for r in rows)
base = B / N if N else 0
H = sum(r["hit50k"] for r in rows)
print(f"[{tag}] channels: {n_channels} | titles: {N} | breakouts: {B} | baseline breakout rate: {100*base:.1f}% | videos with 50k+ views: {H} ({100*H/max(N,1):.1f}%)")


def pval(k1, n1, k2, n2):
    """two-sided two-proportion z test (rough guide only; videos of one channel are not independent)"""
    if n1 == 0 or n2 == 0:
        return ""
    p = (k1 + k2) / (n1 + n2)
    se = math.sqrt(p * (1 - p) * (1 / n1 + 1 / n2))
    if se == 0:
        return ""
    z = (k1 / n1 - k2 / n2) / se
    return round(math.erfc(abs(z) / math.sqrt(2)), 3)


out = []
def add(label, flag):
    w = [r for r in rows if flag(r)]
    wo = [r for r in rows if not flag(r)]
    k = sum(r["breakout"] for r in w); k0 = sum(r["breakout"] for r in wo)
    n_ch = len({r["channel_id"] for r in w})
    out.append({"feature": label, "titles_with": len(w), "channels_with": n_ch, "breakouts_with": k,
                "breakout_rate_pct": round(100 * k / len(w), 1) if w else "",
                "rate_without_pct": round(100 * k0 / len(wo), 1) if wo else "",
                "baseline_pct": round(100 * base, 1),
                "lift_vs_baseline": round((k / len(w)) / base, 2) if w and base else "",
                "p_value": pval(k, len(w), k0, len(wo)),
                "share_with_50k_views_pct": round(100 * sum(r["hit50k"] for r in w) / len(w), 1) if w else "",
                "share_50k_without_pct": round(100 * sum(r["hit50k"] for r in wo) / len(wo), 1) if wo else "",
                "small_sample": "yes" if len(w) < 40 else ""})

for f in FEATURES:
    add(f, lambda r, f=f: has(f, r["title"]))
add("length under 50 characters", lambda r: len(r["title"]) < 50)
add("length 50 to 90 characters", lambda r: 50 <= len(r["title"]) <= 90)
add("length over 90 characters", lambda r: len(r["title"]) > 90)
add("video under 15 min", lambda r: r["length_min"] != "" and r["length_min"] < 15)
add("video 15 to 30 min", lambda r: r["length_min"] != "" and 15 <= r["length_min"] < 30)
add("video 30 to 60 min", lambda r: r["length_min"] != "" and 30 <= r["length_min"] < 60)
add("video over 60 min", lambda r: r["length_min"] != "" and r["length_min"] >= 60)

cols = list(out[0].keys())
w = csv.DictWriter(open(os.path.join(OUT, f"step7_title_features_{tag}.csv"), "w", newline=""), cols)
w.writeheader(); w.writerows(out)
w = csv.DictWriter(open(os.path.join(OUT, f"step7_titles_{tag}.csv"), "w", newline=""), list(rows[0].keys()))
w.writeheader(); w.writerows(sorted(rows, key=lambda r: -r["views"]))
print(" | ".join(cols))
for r in sorted(out[:len(FEATURES)], key=lambda r: -(r["lift_vs_baseline"] or 0)) + out[len(FEATURES):]:
    print(" | ".join(str(r[c]) for c in cols))
print("\nBiggest breakouts (by views):")
for r in sorted([r for r in rows if r["breakout"]], key=lambda r: -r["views"])[:40]:
    print(f'{r["views"]:>9,} | x{r["ratio"]:<6} | {r["family"]:<22} | {r["channel"][:26]:<26} | {r["title"]}')
