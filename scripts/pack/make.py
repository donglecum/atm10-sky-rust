#!/usr/bin/env python3
"""make.py <db.json> <kube.json> <kubejs folder> <mod folder>: writes the content package that carries the pack's own recipes, tags and data.
Removed recipes become recipe filters (Horizon removes them itself); a recipe under an id that exists gets a new id and the old one is filtered,
so the order of the packages does not matter. What cannot be carried is written to REPORT.md, never dropped silently."""
import collections, glob, json, os, re, shutil, subprocess, sys, zipfile
db, kube, src, out = json.load(open(sys.argv[1])), json.load(open(sys.argv[2])), sys.argv[3], sys.argv[4]
I = os.path.expanduser("~/.local/share/horizon/instances/atm10-next/"); REC, ITEMS, TAGS = db["recipes"], set(db["items"]), db["tags"]; rep = collections.defaultdict(list); NS = set(db["mods"])
newtags = {"#" + t["tag"] for t in kube["tags"]}
def style():
    s = collections.defaultdict(collections.Counter)
    def go(t, v, k=""):
        if isinstance(v, dict):
            if set(v) & {"item", "tag"} and k not in ("result", "results", "output", "outputs"): s[t]["dict"] += 1
            for q, x in v.items(): q in ("type", "neoforge:conditions", "conditions", "category", "group", "components", "result", "results", "output", "outputs") or go(t, x, q)
        elif isinstance(v, list): [go(t, x, k) for x in v]
        elif isinstance(v, str) and re.match(r"^#?[a-z0-9_.-]+:[a-z0-9_./-]+$", v) and k not in ("item", "tag", "id", "fluid"): s[t]["str"] += 1
    for d in REC.values(): go(d["type"], d)
    return s
ST = style(); CODE = set()
for p in glob.glob(I + "horizon-native-mods/*.hmod"):
    with zipfile.ZipFile(p) as z:
        for n in z.namelist():
            if n.startswith("src/") and n.endswith(".rs"): CODE |= {x.decode() for x in re.findall(rb'"([a-z0-9_.-]+:[a-z0-9_/]+)"', z.read(n))}
def leaf(x, d):  # one ingredient in the way this recipe type writes it
    if isinstance(x, str): return ({"tag": x[1:]} if x[0] == "#" else {"item": x}) if d else x
    if isinstance(x, list): return leaf(x[0], d) if len(x) == 1 else [leaf(y, d) for y in x]
    if not isinstance(x, dict): return x
    if set(x) == {"item"} and isinstance(x["item"], str): return leaf(x["item"], d)
    if set(x) == {"tag"} and isinstance(x["tag"], str): return leaf("#" + x["tag"], d)
    if x.get("type", "").startswith("neoforge:"): return {k: ([leaf(y, False) for y in v] if k == "children" else leaf(v, False) if k in ("base", "subtracted") else v) for k, v in x.items()}
    return x
ALL = json.dumps(REC)
def conv(v, d, isout=False):
    if isinstance(v, list): return [conv(x, d, isout) for x in v]
    if not isinstance(v, dict): return v
    if "$big" in v: return int(v["$big"])
    if "$ing" in v:
        i = leaf(v["$ing"], d); rest = {k: x for k, x in v.items() if k not in ("$ing", "$count")}; n = v.get("$count")
        if n is None and not rest: return i
        return {**(i if isinstance(i, dict) else {"ingredient": i}), **({"count": n} if n else {}), **rest}
    if not isout and set(v) in ({"item"}, {"tag"}): return leaf(v, d)
    return {k: conv(x, d, isout or k in ("result", "results", "output", "outputs", "main_output", "secondary_output", "secondary")) for k, x in v.items()}
def refs(v, k=""):  # items this recipe names
    if isinstance(v, str): return [(k, v)]
    if isinstance(v, list): return [r for x in v for r in refs(x, k)]
    if isinstance(v, dict): return [r for q, x in v.items() if q not in ("type", "components", "pattern", "neoforge:conditions", "category", "group", "fluid", "fluids", "sound", "result_amount", "chemical", "pentacle_id", "mode", "ritual_type", "source", "requisites") for r in refs(x, q if not (q == "id" or k == "key") else k or q)]
    return []
def missing(d):
    r = []
    for k, x in refs(d):
        if not re.match(r"^#?[a-z0-9_.-]+:[a-z0-9_./-]+$", x): continue
        if x[0] == "#" or k == "tag": 
            t = x if x[0] == "#" else "#" + x
            if t not in TAGS and t not in newtags and not t.startswith(("#c:", "#minecraft:")): r.append(t)
        elif x not in ITEMS and not (x.split(":")[0] in NS and f'"{x}"' in ALL) and k in ("item", "items", "result", "results", "output", "outputs", "ingredient", "ingredients", "key", "input", "inputs", "main_output", "secondary_output", "secondary", "catalyst", "reagent", "pedestalItems", "base", "addition", "template", "mesh"): r.append(x)
    return sorted(set(r))
OWN = {}
for p in glob.glob(I + "horizon-*mods/*.hmod"):
    if os.path.basename(p) == "skypack.hmod": continue
    with zipfile.ZipFile(p) as z:
        for x in z.namelist():
            q = x.split("/")
            if len(q) > 2 and q[0] in ("data", "assets"): OWN.setdefault(q[1], os.path.basename(p)[:-5])
NAMED = {os.path.basename(p)[:-5] for f in ("horizon-native-mods", "horizon-mods") for p in glob.glob(f"{I}{f}/*.hmod")}; OWN.update({k: k for k in OWN if k in NAMED})  # the mod itself before a package that only adds to it
for x in ("data", "overlay"): shutil.rmtree(f"{out}/{x}", ignore_errors=True)  # hand-made files belong in original/<package>/, which stays
mine = set()
def write(rel, d):
    # a package may only use its own names, vanilla's and the c tags: what belongs to another mod goes to overlay/<package>/ and scripts/pack/overlay.py puts it in there
    q = rel.split("/"); tag = q[1] == "tags"
    if q[0] == "skypack" or (tag and q[0] in ("c", "minecraft")): base = "data"
    elif q[0] in OWN: base = f"overlay/{OWN[q[0]]}/data"
    else: base = "data"; mine.add(q[0])
    p = os.path.join(out, base, rel); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "w").write(json.dumps(d, indent=1, ensure_ascii=False) + "\n")
gone = set(kube["removed"]) | set(db["foreign"]); n = collections.Counter(); seen = {}
def add(rid, j, frm, original=False, exact=False):
    t = j.get("type", ""); t = t if ":" in t else "minecraft:" + t
    if any(c.get("type") == "neoforge:mod_loaded" and c.get("modid") not in NS for c in j.get("neoforge:conditions") or []): rep["needs a mod that is not in our pack"].append(f"{rid} ({t})"); return
    cs = j.pop("neoforge:conditions", None) or []; left = []
    for c in cs:
        c = c.get("value", c) if c.get("type") == "productivelib:lazy" else c
        if c["type"] == "neoforge:false": gone.add(rid); n["switched off"] += 1; return
        if c["type"] == "productivebees:bee_exists":
            if '"' + c["bee"] + '"' not in ALL: rep["a bee we do not have"].append(f"{rid}: {c['bee']}"); return
        elif c["type"] != "neoforge:mod_loaded": left.append(c)
    if left: j["neoforge:conditions"] = left
    known = t.startswith("minecraft:") or ST.get(t) or t in CODE
    if not known: rep[f"no mod of ours has the recipe type"].append(f"{t}: {rid}"); return
    van = t.startswith("minecraft:"); c = ST.get(t, {}); d = conv(j, not van and c.get("dict", 0) > c.get("str", 0))
    m = missing(d)
    if m: rep["names something we do not have"].append(f"{rid} ({t}): {', '.join(m)}")
    if m and rid in gone and rid in REC: rep["LOST: the pack replaces this recipe, ours is taken out and the new one does not fit"].append(rid)
    if m: return
    if REC.get(rid) == d and rid not in gone: n["the same already in a mod"] += 1; return
    ns, path = rid.split(":", 1); path = re.sub(r"[^a-z0-9_./-]", "_", path)
    exact = exact and ns != "minecraft"  # a package may not add recipes in vanilla's namespace
    if rid in REC or rid in gone: n["instead of a mod's recipe"] += 1
    if exact:
        # KubeJS-shaped/shapeless Sky recipes keep their original id: own or unowned
        # namespaces go into our data (namespaces list), other mods' via overlay/.
        gone.discard(rid)
        write(f"{ns}/recipe/{path}.json", d); n["recipes"] += 1; seen[rid] = t
        return
    if rid in REC or rid in gone: gone.add(rid)
    write(f"skypack/recipe/{ns}/{path}.json", d); n["recipes"] += 1; seen[rid] = t
for rid, a in kube["added"].items():
    j = a["json"]
    add(rid, j, a["file"], exact=(not a.get("instead") and j.get("type") in ("minecraft:crafting_shaped", "minecraft:crafting_shapeless")))
other = collections.Counter()
for k, j in kube["other"].items():
    ns, path = k.split(":", 1); path = path.removesuffix(".json")
    if path.startswith("recipe/"): add(f"{ns}:{path[7:]}", j, "generateData")
    elif ns not in OWN: rep["data of a mod we do not have"].append(k)
    else: write(f"{ns}/{path}.json", j); other[path.split("/")[0]] += 1
for r, _, fs in os.walk(src + "/data"):
    for f in fs:
        rel = os.path.relpath(os.path.join(r, f), src + "/data"); q = rel.split("/")
        if q[1] == "kubejs" or not f.endswith(".json"): continue
        try: j = json.load(open(os.path.join(r, f)))
        except ValueError as e: rep["unreadable file"].append(f"{rel}: {e}"); continue
        if q[1] == "loot_modifiers": rep["loot changes, need code"].append(rel); continue
        if q[1] == "advancement": continue  # only unlocks recipes in the book
        if q[1] == "recipe": add(q[0] + ":" + "/".join(q[2:])[:-5], j, rel)
        elif q[0] not in OWN and q[0] not in ("minecraft", "c"): rep["data of a mod we do not have"].append(rel)
        else: write(rel, j); other[q[1]] += 1
# The last overlay runs after package repairs. Convert the generated copy too,
# or it will put the old conditions back over the repaired loot tables.
overlay = os.path.join(out, "overlay")
if os.path.isdir(overlay):
    converter = os.path.join(os.path.dirname(__file__), "..", "fix_loot.py")
    subprocess.run([sys.executable, converter, "--apply", overlay], check=True)
gone = {g for g in gone if g in REC or g in db["foreign"]}
write("skypack/recipe_filter/removed.json", {"filters": [{"id": g, "remove": True} for g in sorted(gone)]}); n["removed"] = len(gone)
tg = collections.defaultdict(lambda: {"values": [], "remove": []})
# Standard NeoForge / vanilla block & item tags referenced by Sky mods when ATM10-only mods are excluded.
for _k, _t, _vs in [
    ("block", "c:enchanting_tables", ["minecraft:enchanting_table"]),
    ("block", "c:lightning_rods", ["minecraft:lightning_rod"]),
    ("block", "c:iron_bars", ["minecraft:iron_bars"]),
    ("block", "c:ores/redstone", ["minecraft:redstone_ore", "minecraft:deepslate_redstone_ore"]),
    ("block", "minecraft:bamboo_blocks", ["minecraft:bamboo_block", "minecraft:stripped_bamboo_block"]),
    ("item", "c:lightning_rods", ["minecraft:lightning_rod"]),
    ("item", "c:bricks/normal", ["minecraft:brick"]),
    ("item", "c:foods/cooked_fish", ["minecraft:cooked_cod", "minecraft:cooked_salmon"]),
    ("item", "c:foods/cooked_meat", ["minecraft:cooked_beef", "minecraft:cooked_porkchop", "minecraft:cooked_chicken", "minecraft:cooked_mutton", "minecraft:cooked_rabbit"]),
]:
    tg[(_k, _t)]["values"] += _vs
for t in kube["tags"]:
    k = (t["kind"], t["tag"]); vs = [v for x in t["values"] for v in ([x] if isinstance(x, str) else [i for i in db["items"] if re.search(x["regex"], i)])]
    if t["op"] == "add": tg[k]["values"] += vs
    elif t["op"] == "remove": tg[k]["remove"] += vs; rep["tag entries to take out (Horizon has no such field: check)"].append(f"{k}: {vs}")
    else: rep["tag operation not carried"].append(json.dumps(t))
for (kind, tag), v in tg.items():
    if v["values"]: ns, path = tag.split(":", 1); write(f"{ns}/tags/{kind}/{path}.json", {"values": [{"id": x, "required": False} for x in dict.fromkeys(v["values"])]}); n["tags"] += 1
rep["what the scripts DO in the game, needs code"] = [x[10:] for x in kube["notes"] if x.startswith("BEHAVIOUR")]; rep["crafting details not carried"] = [x for x in kube["notes"] if "keepIngredient" in x or "replaceIngredient" in x or "modifyResult" in x or "damageIngredient" in x]; rep["script errors"] = kube["errors"]
t = open(out + "/horizon-mod.toml").read(); t = re.sub(r"(?m)^namespaces = .*\n", "", t); open(out + "/horizon-mod.toml", "w").write(t.replace('side = "both"\n', 'side = "both"\nnamespaces = ' + json.dumps(sorted(mine)) + "\n") if mine else t)
with open(out + "/REPORT.md", "w") as f:
    f.write("# What the Sky pack's own files give (made by scripts/pack, do not edit)\n\n" + "\n".join(f"- {k}: {v}" for k, v in n.items()) + f"\n- other data: {dict(other)}\n")
    for k, v in rep.items():
        if v: f.write(f"\n## {k} ({len(v)})\n" + "\n".join("- " + x for x in v) + "\n")
print(dict(n), dict(other)); [print(f"  {len(v):4d} {k}") for k, v in rep.items() if v]
