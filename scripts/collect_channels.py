"""Step 2b. Read each chosen channel's public pages.

For every channel id in data/channel_queue.csv:
  /videos  -> subscribers, video count, latest ~30 videos (views rounded by YouTube, age, length)
  /about   -> joined date, exact total views, country
  RSS feed -> exact publish time and exact views of the latest 15 uploads
Parsed results are saved one JSON per channel in data/raw/channels/.
"""
import csv, json, os, sys, time
sys.path.insert(0, os.path.dirname(__file__))
from ytlib import fetch, parse_channel_videos, parse_about, parse_rss, log, BotCheck

ROOT = os.path.join(os.path.dirname(__file__), "..")
RAW = os.path.join(ROOT, "data", "raw", "channels")
os.makedirs(RAW, exist_ok=True)
queue = list(csv.DictReader(open(os.path.join(ROOT, sys.argv[1] if len(sys.argv) > 1 else "data/channel_queue.csv"))))
# Fixed shuffle, so that if the run has to stop early every niche is still partly covered.
__import__("random").Random(7).shuffle(queue)
done = 0
try:
    for i, q in enumerate(queue):
        cid = q["channel_id"]
        path = os.path.join(RAW, cid + ".json")
        if os.path.exists(path):
            continue
        base = "https://www.youtube.com/channel/" + cid
        code, html = fetch(base + "/videos?hl=en&gl=US")
        ch = parse_channel_videos(html) if html else None
        if ch is None:
            log("FAIL videos", code, cid)
            json.dump({"channel_id": cid, "error": f"videos page HTTP {code}"}, open(path, "w"))
            continue
        ch["channel_id"] = ch.get("channel_id") or cid
        # Big channels are not the question here, so they get one request only (keeps volume down).
        if ch.get("subs") is not None and ch["subs"] >= 100000:
            ch["about"] = {"skipped": "100k+ subscribers"}
            ch["rss"] = None
        else:
            code, html = fetch(base + "/about?hl=en&gl=US")
            ab = parse_about(html) if html else None
            ch["about"] = ab if ab is not None else {"error": f"about page HTTP {code}"}
            code, xml = fetch("https://www.youtube.com/feeds/videos.xml?channel_id=" + cid, 0.6, 1.2)
            ch["rss"] = parse_rss(xml) if xml else None
        ch["fetched"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        json.dump(ch, open(path, "w"))
        done += 1
        if done % 25 == 0:
            log(f"{done} channels read, at {i+1}/{len(queue)}")
except BotCheck as e:
    log("STOPPED:", e)
    sys.exit(2)
log("channels done, new:", done)
