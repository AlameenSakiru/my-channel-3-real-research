# Labelling instructions

Input: a JSON list of YouTube channels. Each item has `id`, `name`, `country`, `about` (start of the channel description) and `titles` (its 4 most-viewed listed videos followed by up to 6 of its latest videos).

For EVERY item, decide three labels from the titles (and name/about), then write one CSV row.

## 1. lane (exactly one of these words)

- great_lakes: Great Lakes ships, wrecks, places, history
- ships_maritime: ships, ocean liners, shipwrecks, lighthouses, navy ship history, life at sea (not Great Lakes)
- railroads: trains, railroads, locomotives, railway history
- decades_nostalgia: daily life in past decades (1900s to 1990s), things that disappeared, "what life was like", old commercials
- brands_business: defunct or declining brands, restaurant chains, retail, malls, rise and fall of companies, company histories
- old_work_daily_life: how people worked or lived in the past, old trades and jobs, logging camps, lighthouse keepers, pioneers, how things were done before modern technology
- industry_mining: mines, steel, factories, oil, logging, industrial history and industrial processes, heavy machinery at work
- us_states_places: US states, towns and regions: lists of towns, state facts, regional US history, moving/cost of living
- world_places_geography: countries, borders, remote places, geography explainers, travel documentaries outside the US
- abandoned_places: abandoned buildings, ghost towns, urban exploration, lost or demolished buildings
- cities_architecture: city histories, urban planning, architecture
- engineering_infrastructure: bridges, dams, tunnels, roads, megaprojects, construction, how big things are built
- disasters: disaster explainers (general, natural, industrial); weather events
- aviation: aircraft, airlines, air crashes
- cars_vehicles_machines: cars, trucks, motorcycles, tractors, restorations
- military_war: wars, battles, weapons, military history
- survival_exploration: survival stories, expeditions, mountaineering, polar exploration
- space: space and astronomy
- science_nature: geology, earth history, animals, physics, general science, archaeology finds
- ancient_medieval_history: ancient and medieval history, lost civilizations, royalty
- general_history_other: history that fits none of the above (American frontier, presidents, mixed history)
- sleep_history: videos sold as sleep or bedtime listening
- true_crime: crime cases
- finance_economy: money, investing, economy news
- ai_tech: AI tools, software tutorials, gadgets
- news_politics: current news and politics commentary
- drama_stories: narrated personal drama or revenge stories (family, neighbours, HOA, workplace, "she bought X then...")
- non_english: most titles are not in English
- other: music, gaming, vlogs, kids, anything unrelated to the above

Pick the lane that describes most of the channel's titles. If a channel is clearly split, pick the lane of its most-viewed titles (the first four).

## 2. format (exactly one)

- documentary: each title is a distinct real subject (a named place, ship, company, event, machine)
- listicle: most titles are numbered lists or rankings ("10 towns...", "25 things...")
- template_series: almost every title follows one fixed sentence pattern with a word swapped (for example "The ENTIRE History of X in N Minutes", "Why X Is Hiding Something Nobody Talks About")
- story_narration: titles read like anecdotes about unnamed people ("He Was Left Behind...", "A Farmer Found...", "They Laughed When...")
- compilation_reupload: re-uploads of TV shows, old films, stock footage reels, long compilations of other people's material
- real_footage: the uploader's own filming (vlogs, railfanning, urban exploring, boat watching, restorations)
- other

## 3. invented_stories (yes / no / unsure)

"yes" when the titles strongly suggest made-up or unverifiable stories presented as true: unnamed people, no checkable place or date, soap-opera hooks ("Then the County Came Looking for It", "What He Found Changed Everything", "German POWs were shocked when..."). "no" when titles name real, checkable subjects. "unsure" when you cannot tell.

## Output

Write a CSV file with the header exactly:

channel_id,lane,format,invented_stories

One row per input item, same order, `channel_id` copied from `id`. No extra columns, no quotes needed, no commentary rows. Every input item must have a row.
