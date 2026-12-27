#!/usr/bin/env python3
"""star_chain.py [item]: can the item (default the ATM Star) be MADE with our packages? Works upwards from vanilla items: an item counts when
one of its recipes has only countable inputs (a tag counts with one member). Prints the dead ends below the target: items nothing makes, and
circles. Static: what machines do in code shows up as a dead end, so read the list. Sky's own recipes replace the mods' ones."""
import collections, glob, json, os, re, sys, zipfile
H = os.path.expanduser("~"); I = H + "/.local/share/horizon/instances/atm10-next/"; T = sys.argv[1] if len(sys.argv) > 1 else "allthetweaks:atm_star"
P = sorted(glob.glob(I + "horizon-*mods/*.hmod")); OFF = {l.split(":")[0][4:] for l in open(I + "horizon-mods.txt") if l.strip().endswith(":false")} if os.path.exists(I + "horizon-mods.txt") else set()
P = [p for p in P if os.path.basename(p)[:-5] not in OFF]
VAN = H + "/.local/share/horizon-launcher/minecraft/versions/26.4.1/26.4.1.jar"; SKY = H + "/horizon/work/sky/kubejs/data"
IDS = re.compile(r"^#?[a-z0-9_.-]+:[a-z0-9_./-]+$"); OUT = re.compile(r"^(result|results|output|outputs|.*_output|output_?[a-z]*|by_?products?|main_?output|products?|slag|chance_outputs|itemOutput|.*_result|.*[oO]utputs?|drops?|secondary.*)$")
rec = {}; tags = collections.defaultdict(set); loot = {}; items = set(); code = collections.defaultdict(set); src = {}
def ids(v, k=""):
    if isinstance(v, str): return {("#" + v if k == "tag" and v[0] != "#" else v)} if IDS.match(v) else set()
    if isinstance(v, list): return set().union(*[ids(x, k) for x in v]) if v else set()
    if isinstance(v, dict) and v.get("components") and set(v) & {"item", "id", "items"}:  # honeycombs, singularities, spawn eggs: same id, another item
        c = v["components"]; c = json.dumps({k.lstrip("!"): x for k, x in c.items() if k not in ("minecraft:custom_name", "minecraft:lore")}, sort_keys=True) if isinstance(c, dict) else ""
        n = v.get("item") or v.get("id") or v.get("items"); return {x + c for x in (n if isinstance(n, list) else [n]) if isinstance(x, str) and x[0] != "#"} if c not in ("", "{}") else ids({k: x for k, x in v.items() if k != "components"}, k)
    if isinstance(v, dict): return set().union(*[ids(x, q) for q, x in v.items() if q not in ("type", "conditions", "neoforge:conditions", "components", "fabric:load_conditions", "category", "group", "sound", "biome", "pentacle_id", "ritual_type", "ritual_dummy", "entity_to_sacrifice", "entity_to_summon", "spirit_job_type", "entity_tag", "mode")]) if v else set()
    return set()
def alts(v):
    """groups of inputs: every group needs one member"""
    if isinstance(v, str): return [ids(v)] if ids(v) else []
    if isinstance(v, list): return [set().union(*[ids(x) for x in v])] if v and all(isinstance(x, str) or (isinstance(x, dict) and set(x) <= {"item", "tag"}) for x in v) and len(v) > 0 else [g for x in v for g in alts(x)]
    if isinstance(v, dict):
        if set(v) & {"item", "tag", "id", "fluid", "fluid_tag", "items", "fluids", "ingredient_id", "chemical"}: return [ids(v)] if ids(v) else []
        return [g for k, x in v.items() if k not in ("type", "conditions", "neoforge:conditions", "components", "category", "group", "pattern", "sound", "biome", "dimension", "pentacle_id", "ritual_type", "ritual_dummy", "entity_to_sacrifice", "entity_to_summon", "spirit_job_type", "mode") for g in alts(x)]
    return []
def recipe(key, d, name):
    if not isinstance(d, dict) or "type" not in d: return
    if any("false" in json.dumps(c) and c.get("type", "").endswith("false") for c in (d.get("neoforge:conditions") or []) if isinstance(c, dict)): rec.pop(key, None); return
    o = set(); need = []
    for k, v in d.items():
        if k in ("type", "conditions", "neoforge:conditions", "category", "group", "pattern", "pentacle_id", "ritual_type", "ritual_dummy", "entity_to_sacrifice", "entity_to_summon", "spirit_job_type", "mode", "result_amount"): continue
        if OUT.match(k): o |= ids(v)
        elif k == "key": need += [x for x in ([set().union(*[ids(y) for y in (i if isinstance(i, list) else [i])]) for i in v.values()]) if x]
        elif k in ("ingredients", "inputs", "item_inputs", "fluid_inputs", "inputItems", "pedestalItems", "pedestal_items", "input_items"): need += [g for x in (v if isinstance(v, list) else [v]) for g in ([set().union(*[ids(y) for y in x])] if isinstance(x, list) else alts(x)) if g]
        elif k in ("ingredient", "input", "base", "addition", "template", "activator", "reagent"): g = set().union(*[ids(y) for y in v]) if isinstance(v, list) and all(isinstance(y, str) or set(y) <= {"item", "tag"} for y in v) else None; need += [g] if g else alts(v)
        else: need += alts(v)
    rec[key] = (d["type"], {x for x in o if x[0] != "#"} | {m for x in o if x[0] == "#" for m in [x]}, [g for g in need if g], name)
def eat(q, read, name):
    if q[0] == "assets" and len(q) > 3 and q[2] == "items": items.add(q[1] + ":" + "/".join(q[3:])[:-5]); return
    if q[0] == "data" and len(q) > 4 and q[2] == "horizon" and q[3] in ("item", "block"): items.add(q[1] + ":" + "/".join(q[4:])[:-5]); return
    if q[0] == "src" and q[-1].endswith((".rs", ".json")) and "test" not in q[-1]:
        for x in re.findall(rb'"([a-z0-9_.-]+:[a-z0-9_./-]+)"', read()): code[x.decode()].add(name)
        return
    if q[0] != "data" or len(q) < 4 or not q[-1].endswith(".json"): return
    try: d = json.loads(read())
    except ValueError: return
    k = "/".join(q[3:])[:-5]
    if q[2] in ("recipe", "recipes"): recipe(q[1] + ":" + k, d, name)
    elif q[2] == "tags" and q[3] in ("item", "items", "block", "fluid", "fluids"):
        for v in d.get("values", []): tags["#" + q[1] + ":" + "/".join(q[4:])[:-5]].add(v if isinstance(v, str) else v.get("id", ""))
    elif q[2] in ("loot_table", "loot_modifiers"):
        got = {x for x in ids(d) if x[0] != "#"}; b = q[1] + ":" + "/".join(q[4:])[:-5] if q[2] == "loot_table" and q[3] in ("blocks", "block") else None
        loot[name + "/" + "/".join(q)] = (b, got)
for p in [VAN] + P:
    with zipfile.ZipFile(p) as z:
        for n in z.namelist(): eat(n.split("/"), lambda: z.read(n), os.path.basename(p)[:-5] if p != VAN else "minecraft")
SKY = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../mods-src/skypack/data")  # what scripts/pack made
FILT = SKY + "/skypack/recipe_filter/removed.json"
for x in json.load(open(FILT))["filters"] if os.path.exists(FILT) else []: rec.pop(x["id"], None)
for r, _, fs in os.walk(SKY):
    for f in fs: eat(["data"] + os.path.relpath(os.path.join(r, f), SKY).split("/"), lambda: open(os.path.join(r, f), "rb").read(), "SKY")
def members(t, seen=()):
    r = set()
    for v in tags.get(t, ()): r |= members(v, (*seen, t)) if v[:1] == "#" and v not in seen else {v} if v[:1] != "#" else set()
    return r
mem = {}
def grp(g): return set().union(*[mem.setdefault(x, members(x)) if x[0] == "#" else {x} for x in g])
R = [(t, set().union(*[mem.setdefault(x, members(x)) if x[0] == "#" else {x} for x in o]) if o else set(), [grp(g) for g in need], nm, k) for k, (t, o, need, nm) in rec.items()]
SKIP = re.compile(sys.argv[2] if len(sys.argv) > 2 else r"atm_star_from|atmstar_block|starry"); R = [r for r in R if not SKIP.search(r[4])]  # ways that need a star already
R += [("loot", got - {b}, [{b}] if b else [], nm, n) for n, (b, got) in loot.items() for nm in [n.split("/")[0]] if got - {b}]
have = {i: ("vanilla",) for i in items if i.startswith("minecraft:")}; have.update({"minecraft:water": 1, "minecraft:lava": 1, "minecraft:flowing_water": 1})
extra = [l.split()[0] for l in open(os.path.join(os.path.dirname(__file__), "star_chain_known.txt")) if l.strip() and l[0] != "#"] if os.path.exists(os.path.join(os.path.dirname(__file__), "star_chain_known.txt")) else []
have.update({x: ("known",) for x in extra}); todo = R; go = True
while go:
    go = False; rest = []
    for r in todo:
        if all(g & have.keys() for g in r[2]):
            for x in r[1]:
                if x not in have: have[x] = r; go = True
                b = x.split("{")[0]  # any kind of it will do where no kind is asked for
                if b not in have: have[b] = r
        else: rest.append(r)
    todo = rest
print(len(P), "packages,", len(rec), "recipes,", len(have), "items can be made;", T, "CAN be made" if T in have else "can NOT be made")
by = collections.defaultdict(list)
for r in R:
    for x in r[1]:
        by[x].append(r)
        if "{" in x: by[x.split("{")[0]].append(r)
seen = {}; near = {}; q = collections.deque([(T, "")]); dead = []; circ = []
while q:
    x, w = q.popleft()
    if x in seen or x in have: continue
    seen[x] = w; rs = [r for r in by.get(x, []) if x not in (set().union(*r[2]) if r[2] else ())]
    if not rs: dead.append(x); continue
    new = [r for r in rs if not any(g and not g & have.keys() and (g <= seen.keys() or all(by.get(y) and all(any(x in h or x.split("{")[0] in h for h in b[2]) for b in by[y]) for y in g)) for g in r[2])] or rs  # not back to where we come from (block <-> ingots)
    r = min(new, key=lambda r: sum(1 for g in r[2] if not g & have.keys())); near[x] = r
    for g in r[2]:
        if not g & have.keys():
            if not g: dead.append("(empty tag) in " + r[4]); continue
            for y in sorted(g, key=lambda y: (y.split(":")[0] != x.split(":")[0], y))[:4]: q.append((y, x + " <" + r[0] + ">"))
print("dead ends below it (nothing makes them; 'code' = named in a mod's code, may be made there):")
for x in dead: print("  %-52s needed for %-62s %s" % (x, seen.get(x, "")[:62], "code: " + ",".join(sorted(code[x])[:3]) if code.get(x) else ("" if x in items else "NO SUCH ITEM")))
if T not in have:
    print("\nnot makeable, and what is missing in the recipe that is nearest:")
    for x, w in seen.items():
        if x in near:
            r = near[x]; print("  %-60s %s: %s | missing %s" % (x[:120], r[0], r[4][-60:], [sorted(g)[:3] for g in r[2] if not g & have.keys()][:4]))
# the proof: every item on the way that was counted, with its weak spots
if T in have:
    way = {}; q = collections.deque([T]); van_need = collections.Counter()
    while q:
        x = q.popleft()
        if x in way: continue
        r = have[x]; way[x] = r
        if r in (1, ("vanilla",), ("known",)): continue
        for g in r[2]:
            c = [y for y in g if y in have]; c.sort(key=lambda y: (y not in way, not y.startswith("minecraft:"), y)); q.append(c[0])
    known = {b"crafting_shaped"}; types = collections.defaultdict(list)
    for x, r in way.items():
        if len(r) == 5: types[r[0]].append((x, r))
    print("\nthe proof uses", len(way), "items. Recipe types, how many, and which of our mods' code names the type:")
    for t, l in sorted(types.items(), key=lambda a: -len(a[1])): print("  %4d  %-52s %s" % (len(l), t, ",".join(sorted(code.get(t, []))[:4]) or ("vanilla" if t.startswith("minecraft:") else "" if t == "loot" else "NAMED BY NO CODE")))
    print("\nonly from loot (not a block's drop):"); [print("  %-50s %s" % (x, r[4])) for x, r in way.items() if len(r) == 5 and r[0] == "loot" and not r[2]]
    print("\nrecipes without a readable input:"); [print("  %-50s %s %s" % (x, r[0], r[4])) for x, r in way.items() if len(r) == 5 and r[0] != "loot" and not r[2]]
    print("\nvanilla items it starts from:", " ".join(sorted(x[10:] for x, r in way.items() if r in (1, ("vanilla",)))))
