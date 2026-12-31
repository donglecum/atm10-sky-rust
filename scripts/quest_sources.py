#!/usr/bin/env python3
"""quest_sources.py <needs.json> [instance]: quest items that nothing in the pack makes: no recipe result, no loot table, no trade or reward names them.
A static look at the packages' data (and vanilla's), so a machine whose recipes are in code shows up here too: read the list, do not trust it blindly."""
import collections, glob, json, os, re, sys, zipfile
H = os.path.expanduser("~"); I = H + "/.local/share/horizon/instances/" + (sys.argv[2] if len(sys.argv) > 2 else "atm10-next") + "/"; off = {l.split(":")[0][4:] for l in open(I + "horizon-mods.txt") if l.strip().endswith(":false")}
P = [p for p in glob.glob(I + "horizon-*mods/*.hmod") if os.path.basename(p)[:-5] not in off]; ID = re.compile(rb'"([a-z0-9_.-]+:[a-z0-9_./-]+)"')
made = set(); code = set(); van = set()
def recipe(d):
    for k in ("result", "results", "output", "outputs", "secondary_output", "byproducts", "itemOutput", "item_output", "output_item", "mainOutput", "product", "products", "slag", "chance_outputs"):
        if k in d: made.update(x.decode() for x in ID.findall(json.dumps(d[k]).encode())); isinstance(d[k], str) and made.add(d[k])
def eat(z, vanilla=False):
    for n in z.namelist():
        q = n.split("/")
        if q[0] == "src" and n.endswith((".rs", ".json")): code.update(x.decode() for x in ID.findall(z.read(n))); continue
        if q[0] != "data" or len(q) < 4 or not n.endswith(".json"): continue
        b = None
        if q[2] in ("loot_table", "loot_modifiers", "neoforge", "trades", "villager_trade", "affix_loot_entries", "gems", "gear_sets"): made.update(x.decode() for x in ID.findall(z.read(n)))
        elif q[2] == "recipe":
            try: recipe(json.loads(z.read(n)))
            except (ValueError, AttributeError): pass
        elif q[2] not in ("tags", "worldgen", "horizon", "advancement", "structure", "blueprints"): code.update(x.decode() for x in ID.findall(z.read(n)))
for p in P:
    with zipfile.ZipFile(p) as z: eat(z)
with zipfile.ZipFile(H + "/.local/share/horizon-launcher/minecraft/versions/26.4.1/26.4.1.jar") as z: eat(z, True)
n = json.load(open(sys.argv[1])); Q = {q["id"]: q for q in n["quests"]}; REN = (("eternal_starlight:swamp_silver_", "eternal_starlight:deepsilver_"), ("eternal_starlight:starlight_mangrove_", "eternal_starlight:banyin_"))
bad = collections.defaultdict(list); weak = collections.defaultdict(list)
for q in n["quests"]:
    for t in q["tasks"]:
        if t["type"] != "item" or t["tags"]: continue
        o = []
        for i in t["items"]:
            for a, b in REN: i = i.replace(a, b)
            o.append(i)
        o = [i for i in o if not i.startswith(("twilightforest:", "minecraft:", "ftbfiltersystem:"))]
        if not o or any(i in made for i in o): continue
        (weak if any(i in code for i in o) else bad)[o[0].split(":")[0]].append((o[0], q["chapter"]))
print("no source found at all:", sum(map(len, bad.values()))); [print(f"  {m} {len(v)}:", ", ".join(sorted({i.split(':')[1] for i, _ in v})[:40])) for m, v in sorted(bad.items(), key=lambda x: -len(x[1]))]
print("only named in code or a mod's own data (probably a machine recipe, bee, ritual...):", sum(map(len, weak.values())), {m: len(v) for m, v in sorted(weak.items(), key=lambda x: -len(x[1]))})
json.dump({"bad": bad, "weak": weak}, open(os.path.dirname(sys.argv[1]) + "/sources.json", "w"), indent=1)
