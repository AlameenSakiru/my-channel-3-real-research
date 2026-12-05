"""Check candidate channel names: does the @handle page exist, and do channels with that name show up in search?
A handle page that returns 404 is probably free, but only YouTube's own handle picker can confirm it."""
import csv, json, os, re, sys, time, urllib.parse
sys.path.insert(0, os.path.dirname(__file__))
from ytlib import fetch, initial_data, find_all, text_of, log, BotCheck
ROOT = os.path.join(os.path.dirname(__file__), "..")
NAMES = ["Still on Station", "General Quarters History", "The Long Watch", "Duty Roster", "Crew Manifest", "Stand Watch", "Battle Stations History", "Below Decks History",
         "The Watch Bill", "Crew Compartment", "Mess Deck History", "Iron Crew History", "Full Crew History", "Hatch and Hull", "The Crew Log", "Station Keeping History",
         "Steel and Crew", "Crew Seat History", "Turret and Hatch", "Men and Machines History"]
norm = lambda s: re.sub(r"[^a-z0-9]", "", s.lower())
out = []
try:
    done = {r['name']: r for r in csv.DictReader(open(os.path.join(ROOT, 'results/extra_channel_name_check.csv')))} if os.path.exists(os.path.join(ROOT, 'results/extra_channel_name_check.csv')) else {}
    for nm in NAMES:
        h = norm(nm)
        code, html = fetch(f"https://www.youtube.com/@{h}?hl=en&gl=US")
        handle_page = ("taken" if str(code) == "200" and html and '"externalId":"UC' in html
                       else "no page (404), probably free" if str(code) == "404" else f"unclear (HTTP {code})")
        code2, html2 = fetch("https://www.youtube.com/results?search_query=" + urllib.parse.quote_plus(nm) + "&sp=EgIQAg%253D%253D&hl=en&gl=US")
        names = []
        d = initial_data(html2) if html2 else None
        if d:
            for r in find_all(d, "channelRenderer"):
                names.append(text_of(r.get("title")))
        same = [x for x in names if norm(x) == h]
        close = [x for x in names if h in norm(x) and norm(x) != h]
        out.append({"name": nm, "handle": "@" + h, "handle_page": handle_page, "channels_with_same_name": len(same),
                    "channels_containing_name": len(close), "examples": "; ".join((same + close)[:4]),
                    "checked": time.strftime("%Y-%m-%d")})
        print(out[-1])
except BotCheck as e:
    log("BOT CHECK - stopping", e)
w = csv.DictWriter(open(os.path.join(ROOT, "results/extra_channel_name_check.csv"), "w", newline=""), list(out[0].keys()))
w.writeheader(); w.writerows(out)
