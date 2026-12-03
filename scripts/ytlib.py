"""Light reader for YouTube's public pages (no API key, no login).

Reads the data YouTube embeds in its own public pages (ytInitialData), one
request at a time with a pause between requests, and stops at the first sign
of a bot check. Nothing here tries to get around a block.
"""
import json
import random
import re
import subprocess
import sys
import time
import xml.etree.ElementTree as ET

sys.setrecursionlimit(20000)

UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/126.0 Safari/537.36")


class BotCheck(Exception):
    pass


_last = [0.0]
_fail_streak = [0]


def fetch(url, min_pause=1.0, max_pause=1.8, timeout=45):
    """GET one public page. Pauses before every request."""
    wait = random.uniform(min_pause, max_pause) - (time.time() - _last[0])
    if wait > 0:
        time.sleep(wait)
    p = subprocess.run(
        ["curl", "-sS", "--compressed", "-m", str(timeout), "-A", UA,
         "-H", "Accept-Language: en-US,en;q=0.9",
         "-w", "\n__HTTP__%{http_code}", url],
        capture_output=True)
    _last[0] = time.time()
    body = p.stdout.decode("utf8", "replace")
    code = "000"
    if "\n__HTTP__" in body:
        body, code = body.rsplit("\n__HTTP__", 1)
    low = body[:20000].lower()
    if code == "429" or "unusual traffic" in low or "/sorry/" in low:
        raise BotCheck(f"bot check / rate limit on {url} (HTTP {code})")
    if code != "200":
        _fail_streak[0] += 1
        if _fail_streak[0] >= 6:
            raise BotCheck(f"6 failed requests in a row, last HTTP {code} on {url}")
        return code, None
    _fail_streak[0] = 0
    return code, body


def initial_data(html):
    m = re.search(r"var ytInitialData = (\{.*?\});</script>", html, re.S)
    if not m:
        return None
    try:
        return json.loads(m.group(1))
    except Exception:
        return None


def find_all(o, key, out=None):
    """All values stored under `key`, in the order they appear on the page."""
    if out is None:
        out = []
    if isinstance(o, dict):
        for k, v in o.items():
            if k == key:
                out.append(v)
            find_all(v, key, out)
    elif isinstance(o, list):
        for v in o:
            find_all(v, key, out)
    return out


def text_of(node):
    if node is None:
        return ""
    if isinstance(node, str):
        return node
    if "simpleText" in node:
        return node["simpleText"]
    if "content" in node:
        return node["content"]
    if "runs" in node:
        return "".join(r.get("text", "") for r in node["runs"])
    return ""


def parse_count(s):
    """'2,893,986 views' -> 2893986 ; '31K' -> 31000 ; '1.2M subscribers' -> 1200000."""
    if not s:
        return None
    s = s.strip()
    if re.match(r"(?i)no\s", s):
        return 0
    m = re.search(r"([\d.,]+)\s*([KMB])?", s)
    if not m:
        return None
    num = m.group(1).replace(",", "")
    try:
        v = float(num)
    except ValueError:
        return None
    mult = {"K": 1e3, "M": 1e6, "B": 1e9}.get((m.group(2) or "").upper(), 1)
    return int(round(v * mult))


_UNITS = [
    (r"(\d+)\s*(?:y|yr|yrs|year|years)\b", 365, 364),
    (r"(\d+)\s*(?:mo|mos|month|months)\b", 30, 29),
    (r"(\d+)\s*(?:w|wk|wks|week|weeks)\b", 7, 6),
    (r"(\d+)\s*(?:d|day|days)\b", 1, 0),
    (r"(\d+)\s*(?:h|hr|hrs|hour|hours)\b", 0, 0),
    (r"(\d+)\s*(?:m|min|mins|minute|minutes)\b", 0, 0),
    (r"(\d+)\s*(?:s|sec|secs|second|seconds)\b", 0, 0),
]


def parse_age(s):
    """'3w ago' -> (21, 27): lowest and highest number of days it can mean."""
    if not s:
        return None, None
    t = s.lower()
    for rx, mult, slack in _UNITS:
        m = re.search(rx, t)
        if m:
            n = int(m.group(1))
            return n * mult, n * mult + slack
    return None, None


def parse_len(s):
    if not s or not re.match(r"^\d+(:\d+)+$", s.strip()):
        return None
    sec = 0
    for part in s.strip().split(":"):
        sec = sec * 60 + int(part)
    return sec


def parse_search(html):
    """Videos on a search results page, with exact view counts."""
    d = initial_data(html)
    if d is None:
        return None
    rows = []
    pos = 0
    for v in find_all(d, "videoRenderer"):
        if "videoId" not in v:
            continue
        pos += 1
        owner = (v.get("ownerText") or v.get("longBylineText") or {}).get("runs", [{}])[0]
        be = owner.get("navigationEndpoint", {}).get("browseEndpoint", {})
        lo, hi = parse_age(text_of(v.get("publishedTimeText")))
        rows.append({
            "pos": pos,
            "video_id": v["videoId"],
            "title": text_of(v.get("title")),
            "channel_name": owner.get("text", ""),
            "channel_id": be.get("browseId", ""),
            "channel_handle": be.get("canonicalBaseUrl", ""),
            "views": parse_count(text_of(v.get("viewCountText"))),
            "age_text": text_of(v.get("publishedTimeText")),
            "age_days_min": lo, "age_days_max": hi,
            "length_s": parse_len(text_of(v.get("lengthText"))),
            "verified": any("VERIFIED" in b.get("metadataBadgeRenderer", {}).get("style", "")
                            for b in v.get("ownerBadges", [])),
        })
    return rows


def parse_channel_videos(html):
    """Header + latest videos from a channel's /videos page."""
    d = initial_data(html)
    if d is None:
        return None
    out = {"name": None, "subs": None, "subs_text": None, "video_count": None,
           "video_count_text": None, "handle": None, "videos": []}
    md = d.get("metadata", {}).get("channelMetadataRenderer", {})
    out["name"] = md.get("title")
    out["channel_id"] = md.get("externalId")
    out["vanity"] = md.get("vanityChannelUrl")
    out["description"] = (md.get("description") or "")[:600]
    for parts in find_all(d.get("header", {}), "metadataParts"):
        for p in parts:
            t = text_of(p.get("text"))
            if t.startswith("@"):
                out["handle"] = t
            elif "subscriber" in t:
                out["subs_text"] = t
                out["subs"] = parse_count(t)
            elif re.search(r"\bvideos?\b", t):
                out["video_count_text"] = t
                out["video_count"] = parse_count(t)
    tabs = d.get("contents", {}).get("twoColumnBrowseResultsRenderer", {}).get("tabs", [])
    sel = None
    for t in tabs:
        tr = t.get("tabRenderer", {})
        if tr.get("selected"):
            sel = tr
    out["tab"] = sel.get("title") if sel else None
    if not sel or sel.get("title") != "Videos":
        return out
    # True when the page says there are more videos than the ones listed
    out["has_more"] = bool(find_all(sel.get("content", {}), "continuationItemRenderer"))
    for l in find_all(sel.get("content", {}), "lockupViewModel"):
        if l.get("contentType") != "LOCKUP_CONTENT_TYPE_VIDEO":
            continue
        meta = l.get("metadata", {}).get("lockupMetadataViewModel", {})
        views_t = age_t = ""
        for row in find_all(meta, "metadataParts"):
            for p in row:
                t = text_of(p.get("text"))
                a = p.get("accessibilityLabel", "")
                if "ago" in t or "ago" in a:
                    age_t = a or t
                elif "view" in a.lower() or "watching" in a.lower() or re.match(r"^[\d.,]+[KMB]?( views?)?$", t):
                    views_t = t if "watching" not in a.lower() else ""
        length_t = ""
        for b in find_all(l.get("contentImage", {}), "thumbnailBadgeViewModel"):
            if re.match(r"^\d+(:\d+)+$", b.get("text", "")):
                length_t = b["text"]
        lo, hi = parse_age(age_t)
        out["videos"].append({
            "video_id": l.get("contentId"),
            "title": text_of(meta.get("title")),
            "views": parse_count(views_t) if views_t else None,
            "views_text": views_t,
            "age_text": age_t,
            "age_days_min": lo, "age_days_max": hi,
            "length_s": parse_len(length_t),
        })
    # older page layout fallback
    if not out["videos"]:
        for v in find_all(sel.get("content", {}), "videoRenderer"):
            lo, hi = parse_age(text_of(v.get("publishedTimeText")))
            vt = text_of(v.get("viewCountText"))
            out["videos"].append({
                "video_id": v.get("videoId"),
                "title": text_of(v.get("title")),
                "views": parse_count(vt), "views_text": vt,
                "age_text": text_of(v.get("publishedTimeText")),
                "age_days_min": lo, "age_days_max": hi,
                "length_s": parse_len(text_of(v.get("lengthText"))),
            })
    return out


def parse_about(html):
    """Joined date, total views, country from a channel's /about page."""
    d = initial_data(html)
    if d is None:
        return None
    abouts = find_all(d, "aboutChannelViewModel")
    if not abouts:
        return {}
    a = abouts[0]
    return {
        "country": a.get("country"),
        "total_views": parse_count(a.get("viewCountText") or ""),
        "joined": text_of(a.get("joinedDateText")).replace("Joined ", ""),
        "about_subs_text": a.get("subscriberCountText"),
        "about_video_count": parse_count(a.get("videoCountText") or ""),
        "about_description": (a.get("description") or "")[:400],
    }


def parse_rss(xml_text):
    """Latest 15 uploads with exact publish time and exact views."""
    ns = {"a": "http://www.w3.org/2005/Atom",
          "yt": "http://www.youtube.com/xml/schemas/2015",
          "m": "http://search.yahoo.com/mrss/"}
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError:
        return None
    out = {"channel_published": (root.findtext("a:published", default="", namespaces=ns)),
           "entries": []}
    for e in root.findall("a:entry", ns):
        link = e.find("a:link", ns)
        st = e.find("m:group/m:community/m:statistics", ns)
        out["entries"].append({
            "video_id": e.findtext("yt:videoId", default="", namespaces=ns),
            "title": e.findtext("a:title", default="", namespaces=ns),
            "published": e.findtext("a:published", default="", namespaces=ns),
            "views_exact": int(st.get("views")) if st is not None and st.get("views") else None,
            "is_short": bool(link is not None and "/shorts/" in link.get("href", "")),
        })
    return out


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)
    sys.stdout.flush()
