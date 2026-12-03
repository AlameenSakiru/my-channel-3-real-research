"""Label each channel by what its own video titles are about (its "lane").

The family column only says which search keyword found the channel. A lane is assigned from the
channel's own listed titles: the lane whose vocabulary matches the largest share of its titles,
if that share is at least 40% (and at least 3 titles). Otherwise the lane is "mixed_or_other".
Non-English channels (most titles not in Latin letters) are labelled "non_english".
"""
import csv, os, re
from collections import defaultdict
ROOT = os.path.join(os.path.dirname(__file__), "..")
STATES = ("alabama|alaska|arizona|arkansas|california|colorado|connecticut|delaware|florida|georgia|hawaii|idaho|illinois|"
          "indiana|iowa|kansas|kentucky|louisiana|maine|maryland|massachusetts|michigan|minnesota|mississippi|missouri|montana|"
          "nebraska|nevada|new hampshire|new jersey|new mexico|new york|north carolina|north dakota|ohio|oklahoma|oregon|"
          "pennsylvania|rhode island|south carolina|south dakota|tennessee|texas|utah|vermont|virginia|washington|west virginia|"
          "wisconsin|wyoming|appalachia|midwest|new england")
LANES = [  # order = tie-break priority
 ("great_lakes", r"\b(great lakes?|lake (superior|michigan|huron|erie|ontario)|edmund fitzgerald|fitzgerald|freighters?|lakers?|soo locks|upper peninsula|duluth|mackinac|ore (boat|dock|carrier)s?)\b"),
 ("sleep_history", r"\b(sleep|asleep|bedtime|sleepy|to relax)\b"),
 ("railroads", r"\b(railroads?|railways?|trains?|locomotives?|steam engines?|rail|diesels?|subway|tram|streetcar|depot|boxcar|caboose|amtrak|pullman)\b"),
 ("ships_maritime", r"\b(ships?|shipwrecks?|wrecks?|ocean liners?|liners?|titanic|vessels?|submarines?|u-boats?|lighthouses?|sailors?|harbou?rs?|ferry|ferries|maritime|tankers?|steamships?|steamers?|battleships?|aircraft carriers?|schooners?|cruise|sank|sinking|at sea|naval|navy)\b"),
 ("decades_nostalgia", r"(\b(19[0-9]0s|18[0-9]0s|nostalgi\w*|grandparents?|grandma|grandpa|boomers?|childhood|back then|never see again|disappeared from|vanished from|used to (be|do|eat|have)|what (life|it) was (really )?like|golden age|old days|born in 19\d\d|every \d{4}s)\b|\bin (the )?19[2-9]\d\b)"),
 ("brands_business", r"\b(brands?|chains?|compan(y|ies)|restaurants?|stores?|malls?|bankrupt\w*|rise and (ugly )?fall|out of business|ceo|retail\w*|airlines?|what(ever)? happened to|empire|billion|fast food|kmart|sears|walmart|mcdonald'?s|startup|corporation|franchise)\b"),
 ("old_work_and_daily_life", r"(\bhow (people|they|workers|families|pioneers|settlers|sailors|miners|keepers|farmers|cowboys|soldiers|americans|lumberjacks|\w+ (keepers|workers|crews?|men|families))\b.*\b(survived?|lived?|stayed?|kept|made|built|worked|ate|slept|heated|cooked|washed|stored)\b|\b(before (electricity|refrigerat\w+|modern|plumbing|machines|chainsaws|gps|computers)|logging camps?|lumberjacks?|homestead\w*|pioneers?|frontier|company towns?|jobs? that|lost trades?|by hand|blacksmith|ice harvest\w*|old[- ]timers?|bunkhouse|crew quarters|how it (was|worked)|how did (they|people|workers))\b)"),
 ("industry_mining", r"\b(mines?|mining|miners?|coal|steel|mills?|factory|factories|foundry|oil (boom|field|rig|town)s?|logging|quarry|smelter|plant|refinery|gold rush|silver|copper|ore|sawmill|industrial)\b"),
 ("us_states_places", r"\b(" + STATES + r"|towns?|small[- ]town|counties|county|suburbs?|neighborhoods?|places (in|where|you)|states? (that|where|ranked)|never move|locals|cities)\b"),
 ("abandoned_ghost", r"\b(abandoned|ghost towns?|dead malls?|decay\w*|ruins?|left to rot|derelict|deserted|empty)\b"),
 ("engineering_infrastructure", r"\b(bridges?|dams?|tunnels?|highways?|interstates?|megaprojects?|mega[- ]projects?|canals?|skyscrapers?|engineering|engineers?|construction|locks?|power plants?|pipelines?|route 66|turnpike|infrastructure|reactors?|aqueduct)\b"),
 ("disasters", r"\b(disasters?|crash\w*|collapse[ds]?|explosions?|traged(y|ies)|deadliest|mayday|derail\w*|catastroph\w*|flood|tornado\w*|hurricane|blizzard|earthquake|tsunami|avalanche|wildfire|eruption|storm)\b"),
 ("military_war", r"\b(wars?|wwii|ww2|wwi|ww1|battles?|army|soldiers?|nazis?|tanks?|fighters?|military|vietnam|cold war|pows?|d-day|marines?|bomber|luftwaffe|wehrmacht|sniper|troops|general|regiment|invasion)\b"),
 ("aviation", r"\b(planes?|aircraft|airliners?|boeing|airbus|airports?|flight|pilots?|jets?|aviation|cessna|lockheed|douglas dc)\b"),
 ("cars_vehicles", r"\b(cars?|trucks?|motorcycles?|dirtbikes?|ford|chevy|chevrolet|dodge|pontiac|buick|cadillac|sedan|muscle car|pickup|engine|v8|tractors?|bulldozers?)\b"),
 ("survival_stories", r"\b(surviv\w+|stranded|left behind|lost at sea|rescued?|castaway|trapped|expedition|everest|k2|antarctic\w*|arctic|polar|climbers?)\b"),
 ("space_science", r"\b(space|universe|planets?|nasa|galax\w+|physics|quantum|dinosaurs?|fossils?|geolog\w+|volcano\w*|black holes?|telescope|mars|moon|asteroid|ice age|evolution|scientists?|ocean|deep sea|species|animals?|wildlife)\b"),
 ("ancient_medieval_history", r"\b(ancient|medieval|rome|roman|egypt\w*|greek|empire|civilizations?|vikings?|kings?|queens?|pharaoh|dynasty|middle ages|archaeolog\w+|tomb|knights?|castle)\b"),
 ("true_crime", r"\b(murder\w*|killers?|detectives?|cold case|true crime|missing|suspects?|police|interrogation|serial)\b"),
 ("finance_ai", r"\b(invest\w*|stocks?|money|wealth|rich|budget|ai|chatgpt|claude|gemini|tutorial|prompts?|passive income|economy|recession|inflation|dollar|debt)\b"),
]
RX = [(n, re.compile(r, re.I)) for n, r in LANES]
by = defaultdict(list)
for v in csv.DictReader(open(os.path.join(ROOT, "data/videos.csv"))):
    by[v["channel_id"]].append(v["title"])
out = []
for c in csv.DictReader(open(os.path.join(ROOT, "data/channels.csv"))):
    titles = by.get(c["channel_id"], [])
    row = {"channel_id": c["channel_id"], "name": c["name"], "family": c["family"], "lane": "mixed_or_other",
           "lane_share_pct": "", "second_lane": "", "second_share_pct": "", "n_titles": len(titles)}
    if titles:
        latin = sum(1 for t in titles if sum(ch.isascii() for ch in t) >= 0.7 * max(1, len(t)))
        if latin < 0.6 * len(titles):
            row["lane"] = "non_english"
        else:
            shares = [(sum(1 for t in titles if rx.search(t)) / len(titles), -i, n) for i, (n, rx) in enumerate(RX)]
            shares.sort(reverse=True)
            (s1, _, n1), (s2, _, n2) = shares[0], shares[1]
            row.update({"lane_share_pct": round(100 * s1), "second_lane": n2, "second_share_pct": round(100 * s2)})
            if s1 >= 0.40 and s1 * len(titles) >= 3:
                row["lane"] = n1
            elif len(titles) < 3 and s1 >= 0.5:
                row["lane"] = n1
    out.append(row)
w = csv.DictWriter(open(os.path.join(ROOT, "data/channel_lanes.csv"), "w", newline=""), list(out[0].keys()))
w.writeheader(); w.writerows(out)
from collections import Counter
print(Counter(r["lane"] for r in out).most_common())
