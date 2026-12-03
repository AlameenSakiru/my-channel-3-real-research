"""Turn the per-channel JSON files into data/channels.csv and data/videos.csv.

Every derived column is defined here so the numbers in the report can be re-made.
"""
import csv, glob, json, os, statistics, sys
from datetime import datetime, timezone
sys.path.insert(0, os.path.dirname(__file__))
from ytlib import parse_count

ROOT = os.path.join(os.path.dirname(__file__), "..")
SNAPSHOT = datetime(2026, 12, 3, tzinfo=timezone.utc)

queue = {}
for qf in sorted(glob.glob(os.path.join(ROOT, "data/channel_queue*.csv"))):
    for r in csv.DictReader(open(qf)):
        queue.setdefault(r["channel_id"], r)


def days_since(iso):
    try:
        return (SNAPSHOT - datetime.fromisoformat(iso)).total_seconds() / 86400
    except Exception:
        return None


def joined_days(s):
    try:
        return (SNAPSHOT - datetime.strptime(s, "%b %d, %Y").replace(tzinfo=timezone.utc)).days
    except Exception:
        return None


chan_rows, vid_rows = [], []
for f in sorted(glob.glob(os.path.join(ROOT, "data/raw/channels/*.json"))):
    c = json.load(open(f))
    if c.get("error") or not c.get("name"):
        continue
    cid = c["channel_id"]
    q = queue.get(cid, {})
    rss = {e["video_id"]: e for e in ((c.get("rss") or {}).get("entries") or [])}
    vids = []
    for v in c.get("videos", []):
        e = rss.get(v["video_id"])
        age_exact = days_since(e["published"]) if e else None
        views = e["views_exact"] if e and e.get("views_exact") is not None else v["views"]
        # best single estimate of age in days: exact when the RSS feed has it, else mid-point
        if age_exact is not None:
            age = age_exact
        elif v["age_days_min"] is not None:
            age = (v["age_days_min"] + v["age_days_max"]) / 2
        else:
            age = None
        vids.append({**v, "views_best": views, "views_exact": e["views_exact"] if e else None,
                     "published_exact": e["published"] if e else "", "age_days_est": age,
                     "age_days_lo": age_exact if age_exact is not None else v["age_days_min"],
                     "age_days_hi": age_exact if age_exact is not None else v["age_days_max"]})
    listed = [v for v in vids if v["views_best"] is not None]
    all_listed = not c.get("has_more", False)
    ab = c.get("about") or {}
    # fall back to the About page when the header did not show the numbers;
    # a channel whose pages show no subscriber text at all has none yet
    if c.get("subs") is None and "total_views" in ab:
        c["subs"] = parse_count(ab.get("about_subs_text") or "") or 0
    if c.get("video_count") is None:
        c["video_count"] = ab.get("about_video_count")
    views_list = [v["views_best"] for v in listed]
    # videos old enough to judge (7+ days) are used for the channel's "typical" views
    mature = [v["views_best"] for v in listed if (v["age_days_est"] or 0) >= 7]
    last6 = [v for v in listed if v["age_days_hi"] is not None and v["age_days_hi"] <= 183]
    long6 = [v for v in last6 if (v["length_s"] or 0) > 480]
    oldest = max((v["age_days_est"] for v in vids if v["age_days_est"] is not None), default=None)
    oldest_hi = max((v["age_days_hi"] for v in vids if v["age_days_hi"] is not None), default=None)
    jd = joined_days(ab.get("joined", ""))
    lens = [v["length_s"] for v in listed if v["length_s"]]
    top3 = sorted(listed, key=lambda v: -v["views_best"])[:3]
    row = {
        "channel_id": cid,
        "name": c["name"],
        "url": "https://www.youtube.com/channel/" + cid,
        "handle": c.get("handle") or "",
        "family": q.get("family", ""),
        "picked_keyword": q.get("picked_keyword", ""),
        "picked_page": q.get("picked_page", ""),
        "keywords_found": q.get("keywords_found", ""),
        "subs": c.get("subs"),
        "video_count": c.get("video_count"),
        "total_views": ab.get("total_views"),
        "country": ab.get("country") or "",
        "joined": ab.get("joined") or "",
        "joined_days": jd,
        "n_listed": len(vids),
        "all_videos_listed": int(all_listed),
        "oldest_listed_days_est": round(oldest, 1) if oldest is not None else "",
        "oldest_listed_days_hi": round(oldest_hi, 1) if oldest_hi is not None else "",
        # first upload age is only known when every video is on the page
        "first_upload_days_est": round(oldest, 1) if (all_listed and oldest is not None) else "",
        "first_upload_days_hi": round(oldest_hi, 1) if (all_listed and oldest_hi is not None) else "",
        "visible_views": sum(views_list),
        "median_views": statistics.median(views_list) if views_list else "",
        "median_views_mature": statistics.median(mature) if mature else "",
        "max_views": max(views_list) if views_list else "",
        "median_len_min": round(statistics.median(lens) / 60, 1) if lens else "",
        "n_last6mo": len(last6),
        "n_long8_last6mo": len(long6),
        "max_views_last6mo": max((v["views_best"] for v in last6), default=""),
        "n_50k_last6mo": sum(1 for v in last6 if v["views_best"] >= 50000),
        "n_30k": sum(1 for v in listed if v["views_best"] >= 30000),
        "top1": f'{top3[0]["title"]} [{top3[0]["views_best"]}]' if len(top3) > 0 else "",
        "top2": f'{top3[1]["title"]} [{top3[1]["views_best"]}]' if len(top3) > 1 else "",
        "top3": f'{top3[2]["title"]} [{top3[2]["views_best"]}]' if len(top3) > 2 else "",
        "description": (c.get("description") or "").replace("\n", " ")[:300],
    }
    chan_rows.append(row)
    for v in vids:
        vid_rows.append({
            "channel_id": cid, "channel_name": c["name"], "family": row["family"], "subs": row["subs"],
            "video_id": v["video_id"], "title": v["title"], "views": v["views_best"],
            "views_is_exact": int(v["views_exact"] is not None), "views_text": v["views_text"],
            "age_text": v["age_text"], "age_days_est": round(v["age_days_est"], 1) if v["age_days_est"] is not None else "",
            "age_days_lo": round(v["age_days_lo"], 1) if v["age_days_lo"] is not None else "",
            "age_days_hi": round(v["age_days_hi"], 1) if v["age_days_hi"] is not None else "",
            "published_exact": v["published_exact"], "length_s": v["length_s"] or "",
        })

w = csv.DictWriter(open(os.path.join(ROOT, "data/channels.csv"), "w", newline=""), list(chan_rows[0].keys()))
w.writeheader(); w.writerows(chan_rows)
w = csv.DictWriter(open(os.path.join(ROOT, "data/videos.csv"), "w", newline=""), list(vid_rows[0].keys()))
w.writeheader(); w.writerows(vid_rows)
print("channels:", len(chan_rows), "| videos:", len(vid_rows))
