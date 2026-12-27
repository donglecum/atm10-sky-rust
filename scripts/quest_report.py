#!/usr/bin/env python3
"""quest_report.py <needs.json> <res.json>: which quests can't be completed because something doesn't exist, and what they block."""
import json, sys, collections
n = json.load(open(sys.argv[1])); r = json.load(open(sys.argv[2]))
REN = (("eternal_starlight:swamp_silver_", "eternal_starlight:deepsilver_"), ("eternal_starlight:starlight_mangrove_", "eternal_starlight:banyin_"), ("minecraft:chain", "minecraft:iron_chain"))
def ren(i):
    for a, b in REN: i = i.replace(a, b)
    return i
# the book itself (mods-src/ftbquests, open_dead_ends) turns tasks that only take Twilight Forest things into a click, and uses the new names
def bad(k, i): return False if ren(i) != i else _bad(k, i)
def _bad(k, i): l = r.get(k, {}).get(i, ""); return any(w in l for w in ("Unknown", "Can't find", "Invalid", "unknown")) if l else False
why = {}; soft = {}
for q in n["quests"]:
    for t in q["tasks"]:
        miss = []; opts = []
        if t["type"] == "item":
            opts = [("item", i) for i in t["items"]] + [("item_tag", i) for i in t["tags"]]
        else: opts = [(k, str(t[k]).lstrip("#")) for k in ("entity", "structure", "biome", "dimension", "advancement") if k in t and not str(t[k]).startswith("#")]
        miss = [i for k, i in opts if bad(k, i)]
        if opts and all(i.split(':')[0] == 'twilightforest' for _, i in opts): clicks = globals().get('clicks', 0) + 1; globals()['clicks'] = clicks; continue
        if opts and len(miss) == len(opts): why.setdefault(q["id"], []).extend(miss)
        elif miss: soft[q["id"]] = miss
Q = {q["id"]: q for q in n["quests"]}
dep = collections.defaultdict(list)
for q in n["quests"]:
    for d in q["deps"]: dep[d].append(q["id"])
blocked = set(why); st = list(why)
while st:
    for c in dep[st.pop()]:
        if c not in blocked: blocked.add(c); st.append(c)
print(f"{globals().get('clicks', 0)} tasks are a click (Twilight Forest)"); print(f"quests {len(Q)}; can't be completed {len(why)}; locked behind those {len(blocked)-len(why)}; some choices missing {len(soft)}")
print("missing by mod:", collections.Counter(i.split(':')[0] for v in why.values() for i in set(v)).most_common(60))
print("by chapter:", collections.Counter(Q[q]["chapter"] for q in why).most_common(70))
for k in r: b = [i for i in r[k] if bad(k, i)]; print(k, len(r[k]), "missing", len(b), collections.Counter(i.split(':')[0].lstrip('#') for i in b).most_common(12))
json.dump(why, open(sys.argv[2].replace("res", "missing"), "w"), indent=1)
