"""Demand check for the first-video ideas in the report.

For each idea, read two public search pages (default, and "uploaded this month, over 20 minutes")
and record what already exists: the biggest videos, and how many were uploaded this month with real views.
This shows whether people watch the subject; it does not predict what a new video will get.
"""
import csv, json, os, re, sys, time, urllib.parse
sys.path.insert(0, os.path.dirname(__file__))
from ytlib import fetch, parse_search, log, BotCheck

ROOT = os.path.join(os.path.dirname(__file__), "..")
RAW = os.path.join(ROOT, "data", "raw", "idea_check")
os.makedirs(RAW, exist_ok=True)
IDEAS = [  # (idea, search words, words a title must contain to count as on-topic)
    ("Camp Century", "camp century greenland under the ice", r"camp century|greenland|iceworm"),
    ("Safeguard pyramid, Nekoma", "nekoma north dakota pyramid safeguard complex", r"nekoma|safeguard|pyramid"),
    ("Titan II missile silo, Arizona", "titan ii missile silo arizona", r"titan"),
    ("Greenbrier bunker", "greenbrier bunker congress", r"greenbrier|congress"),
    ("DEW Line radar stations", "dew line radar stations arctic", r"dew line|distant early|arctic radar"),
    ("Maunsell sea forts", "maunsell sea forts thames", r"maunsell|sea fort|sealand"),
    ("Maralinga test site", "maralinga nuclear tests australia", r"maralinga"),
    ("Hanford B Reactor", "hanford b reactor", r"hanford|b reactor"),
    ("Davis-Monthan boneyard", "davis monthan aircraft boneyard", r"boneyard|davis|graveyard"),
    ("Alaska Highway 1942", "alaska highway 1942 built", r"alaska|alcan"),
    ("Diefenbunker", "diefenbunker canada cold war bunker", r"diefenbunker"),
    ("Nike missile sites", "abandoned nike missile sites", r"nike"),
    ("B-52 airborne alert (Chrome Dome)", "b-52 airborne alert chrome dome crew", r"chrome dome|airborne alert|b-52"),
    ("Life on a Cold War missile submarine", "life aboard cold war ballistic missile submarine patrol", r"submarine"),
    ("Life aboard a Liberty ship", "liberty ship ww2 life aboard", r"liberty ship"),
    ("Inside a WW2 Gato-class submarine", "inside ww2 gato class submarine daily life", r"submarine|gato"),
    ("Texas Towers radar platforms", "texas tower radar platform cold war", r"texas tower"),
    ("NS Savannah nuclear ship", "ns savannah nuclear merchant ship", r"savannah"),
    ("Suisun Bay mothball fleet", "suisun bay mothball fleet ghost fleet", r"mothball|suisun|ghost fleet|reserve fleet"),
    ("B-36 Peacemaker", "b-36 peacemaker bomber", r"b-36|peacemaker"),
    ("Atlas missile silos", "atlas missile silo abandoned", r"atlas"),
    ("Cheyenne Mountain", "cheyenne mountain complex inside", r"cheyenne"),
    ("Avro Arrow", "avro arrow cancelled", r"arrow"),
    ("Woomera rocket range", "woomera rocket range history", r"woomera"),
    ("Orford Ness", "orford ness secret site", r"orford"),
    ("Mallows Bay ghost fleet", "mallows bay ghost fleet", r"mallows"),
    ("LST-325 still sailing", "lst 325 ww2 landing ship still sailing", r"lst"),
    ("XB-70 Valkyrie", "xb-70 valkyrie last one", r"xb-70|valkyrie"),
    ("Sound mirrors, Denge", "sound mirrors denge britain", r"sound mirror|acoustic mirror|listening ear"),
    ("Chain Home radar", "chain home radar towers", r"chain home|radar"),
    ("Atomic cannon M65", "atomic cannon m65 atomic annie", r"atomic cannon|atomic annie|m65"),
    ("Fort Drum concrete battleship", "fort drum concrete battleship", r"fort drum|concrete battleship"),
    ("Flak towers", "flak towers still standing", r"flak tower"),
    ("U-boat pens in France", "u-boat pens france still standing", r"u-boat|submarine pen|pens"),
    ("Mulberry harbours", "mulberry harbour remains arromanches", r"mulberry"),
    ("Project Habakkuk ice ship", "project habakkuk ice aircraft carrier", r"habakkuk|habbakuk|ice (aircraft )?carrier|pykrete"),
    ("U-505 in Chicago", "u-505 chicago museum", r"u-505|u505"),
    ("Antarctic Snow Cruiser", "antarctic snow cruiser", r"snow cruiser"),
    ("USS Texas dry dock", "uss texas battleship dry dock", r"texas"),
    ("Raven Rock Site R", "raven rock site r bunker", r"raven rock|site r"),
    ("Life inside a Sherman tank", "life inside sherman tank crew ww2", r"sherman"),
    ("Life aboard a WW2 aircraft carrier", "life aboard ww2 aircraft carrier crew daily", r"carrier"),
    ("Life inside a B-17", "life inside b-17 crew mission", r"b-17|flying fortress"),
    ("Life in a Minuteman launch capsule", "minuteman missile launch control crew life", r"minuteman|missile"),
]
PAGES = {"A": "", "B": "&sp=EgYIBBABGAI%253D"}
slug = lambda s: re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")
out = []
try:
    for name, q, rx in IDEAS:
        res = {}
        for pg, sp in PAGES.items():
            path = os.path.join(RAW, f"{slug(q)}__{pg}.json")
            if os.path.exists(path):
                res[pg] = json.load(open(path))["results"]; continue
            url = "https://www.youtube.com/results?search_query=" + urllib.parse.quote_plus(q) + sp + "&hl=en&gl=US"
            code, html = fetch(url)
            rows = parse_search(html) if html else None
            if rows is None:
                log("FAIL", code, q, pg); res[pg] = []; continue
            json.dump({"idea": name, "query": q, "page": pg, "url": url,
                       "fetched": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "results": rows}, open(path, "w"), indent=0)
            res[pg] = rows
        on = lambda r: r.get("views") is not None and re.search(rx, r.get("title", ""), re.I)
        a = sorted([r for r in res["A"] if on(r)], key=lambda r: -r["views"])
        b = sorted([r for r in res["B"] if on(r)], key=lambda r: -r["views"])
        top = a[0] if a else {}
        topb = b[0] if b else {}
        med = (sorted(r["views"] for r in b)[len(b) // 2]) if b else ""
        out.append({"idea": name, "search_words": q, "on_topic_words": rx,
                    "alltime_on_topic_videos": len(a),
                    "alltime_with_100k_views": sum(1 for r in a if r["views"] >= 100000),
                    "alltime_with_1m_views": sum(1 for r in a if r["views"] >= 1000000),
                    "biggest_video": top.get("title", ""), "biggest_video_channel": top.get("channel_name", ""),
                    "biggest_video_views": top.get("views", ""), "biggest_video_id": top.get("video_id", ""),
                    "this_month_long_on_topic": len(b),
                    "this_month_with_10k_views": sum(1 for r in b if r["views"] >= 10000),
                    "this_month_median_views": med,
                    "this_month_biggest": topb.get("title", ""), "this_month_biggest_channel": topb.get("channel_name", ""),
                    "this_month_biggest_views": topb.get("views", ""), "this_month_biggest_id": topb.get("video_id", ""),
                    "page_failed": "yes" if (not res["A"] or res.get("B") is None) else ""})
except BotCheck as e:
    log("BOT CHECK - stopping", e); sys.exit(2)
w = csv.DictWriter(open(os.path.join(ROOT, "results", "extra_video_idea_demand_check.csv"), "w", newline=""), list(out[0].keys()))
w.writeheader(); w.writerows(out)
for r in out:
    print(f'{r["idea"][:36]:36} | all-time on-topic {r["alltime_on_topic_videos"]:>2}, 100k+ {r["alltime_with_100k_views"]:>2}, top {r["biggest_video_views"]:>9} | this month {r["this_month_long_on_topic"]:>2}, 10k+ {r["this_month_with_10k_views"]}, median {r["this_month_median_views"]}, best {r["this_month_biggest_views"]} {r["this_month_biggest"][:50]} / {r["this_month_biggest_channel"]}')
