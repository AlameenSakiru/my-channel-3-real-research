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
IDEAS_LIFE = [  # second round: "life inside the machine" subjects (the topic type with the best measured odds)
    ("Type VII U-boat", "life inside a type vii u-boat crew", r"u-boat|uboat|type vii"),
    ("B-29 Superfortress", "life inside a b-29 crew mission", r"b-29|superfortress"),
    ("Lancaster bomber", "life inside a lancaster bomber crew", r"lancaster"),
    ("PT boat", "life aboard a pt boat ww2 crew", r"pt boat|pt-\d+|torpedo boat"),
    ("LST landing ship", "life aboard an lst landing ship ww2", r"\blst\b|landing ship"),
    ("Fletcher-class destroyer", "life aboard a fletcher class destroyer ww2", r"destroyer|fletcher|tin can"),
    ("Iowa-class battleship", "life aboard an iowa class battleship crew", r"battleship|iowa|missouri|new jersey"),
    ("Essex-class carrier", "life aboard essex class carrier ww2 crew", r"essex|carrier"),
    ("Nuclear attack submarine, Cold War", "life aboard a cold war nuclear attack submarine", r"submarine"),
    ("Flower-class corvette", "life aboard a flower class corvette atlantic convoy", r"corvette|flower.class|convoy"),
    ("Huey helicopter crew, Vietnam", "life of a huey helicopter crew vietnam", r"huey|helicopter"),
    ("River patrol boat, Vietnam", "life aboard a pbr river patrol boat vietnam", r"pbr|river patrol|swift boat|brown water"),
    ("Firebase, Vietnam", "life on a firebase vietnam war daily", r"firebase|fire base|fire support base"),
    ("M113 / armoured personnel carrier", "life inside m113 apc crew vietnam", r"m113|apc|personnel carrier"),
    ("WW1 Mark I tank", "life inside a ww1 tank crew mark iv", r"ww1|wwi|world war (one|1|i)\b|mark (i|iv|v)\b|first tanks?"),
    ("Churchill / British tank crew", "life inside a churchill tank crew ww2", r"churchill|cromwell|british tank"),
    ("Panther / German tank crew", "life inside a panther tank crew", r"panther|panzer"),
    ("PBY Catalina flying boat", "life aboard a pby catalina crew patrol", r"catalina|pby|flying boat"),
    ("B-24 Liberator", "life inside a b-24 liberator crew", r"b-24|liberator"),
    ("Ball turret gunner", "ball turret gunner b-17 what it was like", r"ball turret|turret gunner|tail gunner|gunner"),
    ("Lightship crew", "life aboard a lightship crew", r"lightship|light vessel"),
    ("Icebreaker / Antarctic station", "life at an antarctic station 1950s operation deep freeze", r"antarctic|deep freeze|icebreaker|south pole"),
    ("DEW Line station crew", "life at a dew line station arctic crew", r"dew line|radar station|arctic"),
    ("Nike missile battery crew", "life at a nike missile battery crew", r"nike"),
    ("Titan II launch crew", "titan ii launch crew 24 hour alert life", r"titan"),
    ("SR-71 crew", "what it was like to fly the sr-71 crew", r"sr-71|blackbird"),
    ("Troopship", "life aboard a ww2 troopship crossing", r"troopship|troop ship|queen mary|crossing"),
    ("Hospital ship / MASH", "life in a mash unit korean war", r"mash|field hospital|hospital ship"),
    ("Cold War missile cruiser / aircraft carrier 1960s", "life aboard a 1960s navy aircraft carrier vietnam yankee station", r"carrier|yankee station"),
    ("Soviet submarine crew", "life aboard a soviet submarine crew cold war", r"soviet|submarine|k-19|k-\d+"),
]
IDEAS_FIRST = [  # third round, for the first video. NOT RUN: YouTube showed a bot check on 5 Dec 2026 before this could start, so collection stopped.
    ("Minuteman launch crews, still on 24-hour alert", "minuteman missile launch crew 24 hour alert underground", r"minuteman|missileer|launch (control|crew|officer)|silo|nuclear missile"),
    ("Submarine crews sharing bunks (hot racking)", "why submarine crews share beds hot racking", r"submarine|hot.?rack|bunk"),
    ("Missile submarines with two crews (Blue and Gold)", "why ballistic missile submarines have two crews blue gold", r"submarine|blue (and|&) gold|two crews|boomer"),
    ("USS Constitution, still crewed by the Navy", "uss constitution still commissioned navy crew why", r"constitution|old ironsides"),
    ("USCGC Eagle, the German-built Coast Guard ship", "uscgc eagle coast guard german ship horst wessel", r"eagle|horst wessel|coast guard"),
    ("Iowa-class 16-inch turret and its crew", "iowa class battleship 16 inch gun turret crew inside", r"turret|16.inch|battleship|iowa"),
    ("Wooden Navy minesweepers (Avenger class)", "why us navy minesweepers are made of wood avenger class", r"minesweeper|mine countermeasure|avenger|wooden"),
    ("B-52 crews today", "why b-52 still flying crew inside", r"b-52|stratofortress"),
    ("E-4B / Looking Glass airborne command post crews", "e-4b nightwatch doomsday plane crew alert", r"e-4b|nightwatch|doomsday|looking glass|e-6"),
    ("USS Pueblo, still commissioned", "uss pueblo still commissioned north korea", r"pueblo"),
    ("Icebreaker Polar Star, still the only heavy one", "polar star icebreaker 50 years old only heavy icebreaker", r"polar star|icebreaker"),
    ("USS Blue Ridge, oldest deployed Navy ship", "uss blue ridge oldest ship navy still in service", r"blue ridge|oldest"),
    ("How a carrier feeds 5,000 crew", "how aircraft carrier feeds 5000 crew", r"carrier"),
    ("Why battleships needed 2,700 crew", "why battleship needed 2700 crew", r"battleship"),
]
OUTNAME = "extra_video_idea_demand_check.csv"
if len(sys.argv) > 1 and sys.argv[1] == "life":
    IDEAS = IDEAS_LIFE; OUTNAME = "extra_video_idea_demand_check_life_inside.csv"
if len(sys.argv) > 1 and sys.argv[1] == "first":
    IDEAS = IDEAS_FIRST; OUTNAME = "first_video_candidate_demand_check.csv"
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
w = csv.DictWriter(open(os.path.join(ROOT, "results", OUTNAME), "w", newline=""), list(out[0].keys()))
w.writeheader(); w.writerows(out)
for r in out:
    print(f'{r["idea"][:36]:36} | all-time on-topic {r["alltime_on_topic_videos"]:>2}, 100k+ {r["alltime_with_100k_views"]:>2}, top {r["biggest_video_views"]:>9} | this month {r["this_month_long_on_topic"]:>2}, 10k+ {r["this_month_with_10k_views"]}, median {r["this_month_median_views"]}, best {r["this_month_biggest_views"]} {r["this_month_biggest"][:50]} / {r["this_month_biggest_channel"]}')
