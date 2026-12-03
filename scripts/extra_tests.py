"""Extra tests used in the report: more title patterns (Step 7) and view/subscriber benchmarks for new channels."""
import csv, math, os, re, statistics
ROOT = os.path.join(os.path.dirname(__file__), "..")
rows = list(csv.DictReader(open(os.path.join(ROOT, "results/step7_titles_promising.csv"))))
for r in rows:
    r["b"] = int(r["breakout"]); r["h"] = int(r["hit50k"])
N = len(rows); base = sum(r["b"] for r in rows) / N

def pval(k1, n1, k2, n2):
    p = (k1 + k2) / (n1 + n2); se = math.sqrt(p * (1 - p) * (1 / n1 + 1 / n2))
    return round(math.erfc(abs((k1 / n1 - k2 / n2) / se) / math.sqrt(2)), 3) if se else ""

TESTS = {
    "starts with Why, statement (no question mark)": lambda t: re.search(r"^\W*why\b", t, re.I) and "?" not in t,
    "starts with Why, question (ends with ?)": lambda t: re.search(r"^\W*why\b", t, re.I) and "?" in t,
    "starts with How or What, question (has ?)": lambda t: re.search(r"^\W*(how|what)\b", t, re.I) and "?" in t,
    "starts with How or What, statement": lambda t: re.search(r"^\W*(how|what)\b", t, re.I) and "?" not in t,
    "contains 'inside'": lambda t: re.search(r"\binside\b", t, re.I),
    "contains 'every' or 'all'": lambda t: re.search(r"\b(every|all)\b", t, re.I),
    "contains 'entire'": lambda t: re.search(r"\bentire\b", t, re.I),
    "starts with a number (list title)": lambda t: re.search(r"^\W*\d{1,3}\b(?!\d)", t) and not re.search(r"^\W*(1[0-9]\d\d|20[0-2]\d)\b", t),
    "starts with 'In <year>' or a year": lambda t: re.search(r"^\W*(in\s+)?(1[0-9]\d\d|20[0-2]\d)\b", t, re.I),
    "contains 'the real reason'": lambda t: re.search(r"\breal reason\b", t, re.I),
    "contains 'life' / 'lived' / 'living'": lambda t: re.search(r"\b(life|lived|living|live)\b", t, re.I),
    "text in brackets at the end": lambda t: re.search(r"\([^)]{3,}\)\s*$", t),
}
out = []
for name, fn in TESTS.items():
    w = [r for r in rows if fn(r["title"])]; wo = [r for r in rows if not fn(r["title"])]
    k = sum(r["b"] for r in w); k0 = sum(r["b"] for r in wo)
    out.append({"feature": name, "titles_with": len(w), "channels_with": len({r["channel_id"] for r in w}),
                "breakout_rate_pct": round(100 * k / len(w), 1) if w else "", "rate_without_pct": round(100 * k0 / len(wo), 1),
                "lift_vs_baseline": round(k / len(w) / base, 2) if w else "", "p_value": pval(k, len(w), k0, len(wo)) if w else "",
                "share_with_50k_views_pct": round(100 * sum(r["h"] for r in w) / len(w), 1) if w else "",
                "share_50k_without_pct": round(100 * sum(r["h"] for r in wo) / len(wo), 1),
                "small_sample": "yes" if len(w) < 40 else ""})
w = csv.DictWriter(open(os.path.join(ROOT, "results/step7_more_title_patterns.csv"), "w", newline=""), list(out[0].keys()))
w.writeheader(); w.writerows(out)
print(f"titles {N}, baseline {100*base:.1f}%")
for r in out: print(r)

# ---- benchmarks: where do new channels stand at each age (accounts older than their videos excluded)
f = lambda x: float(x) if x not in ("", None) else None
ch = list(csv.DictReader(open(os.path.join(ROOT, "data/channels.csv"))))
new = [c for c in ch if c["all_videos_listed"] == "1" and f(c["first_upload_days_hi"]) is not None and f(c["first_upload_days_hi"]) <= 92
       and 1 <= f(c["n_listed"]) <= 30 and not (f(c["joined_days"]) is not None and f(c["joined_days"]) > f(c["first_upload_days_hi"]) + 60)]
def q(v, p):
    v = sorted(v); return v[min(len(v) - 1, int(p * len(v)))]
bench = []
for lo, hi in [(0, 14), (14, 30), (30, 60), (60, 92)]:
    g = [c for c in new if lo < f(c["first_upload_days_hi"]) <= hi] if lo else [c for c in new if f(c["first_upload_days_hi"]) <= hi]
    tv = [f(c["total_views"]) or f(c["visible_views"]) or 0 for c in g]; sb = [f(c["subs"]) or 0 for c in g]
    bench.append({"first_upload_days_ago": f"{lo} to {hi}", "new_channels": len(g),
                  "views_median": int(statistics.median(tv)), "views_top_quarter_starts_at": int(q(tv, .75)), "views_top_tenth_starts_at": int(q(tv, .9)),
                  "subs_median": int(statistics.median(sb)), "subs_top_quarter_starts_at": int(q(sb, .75)), "subs_top_tenth_starts_at": int(q(sb, .9))})
w = csv.DictWriter(open(os.path.join(ROOT, "results/extra_new_channel_benchmarks_by_age.csv"), "w", newline=""), list(bench[0].keys()))
w.writeheader(); w.writerows(bench)
for b in bench: print(b)
