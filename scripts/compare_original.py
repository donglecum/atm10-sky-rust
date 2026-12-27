#!/usr/bin/env python3
"""compare_original.py [mod...]: every item, block and creature of the running original (tracker/java/dump, made by scripts/java/zz_dump.js) against ours
(the Sky profile's registry cache and the packages' block files). Writes tracker/ours/numbers/<mod>.md: one line per number that differs."""
import collections, glob, gzip, json, os, pathlib, re, sys, zipfile
P = pathlib.Path(__file__).resolve().parents[1]; D = P / "tracker/java/dump"; I = pathlib.Path.home() / ".local/share/horizon/instances/atm10-to-the-sky"; O = P / "tracker/ours/numbers"; O.mkdir(parents=True, exist_ok=True)
def load(kind):
    out = {}
    for f in sorted(glob.glob(f"{D}/{kind}_*.json*")): out.update(json.load(gzip.open(f) if f.endswith("gz") else open(f)))
    return out
C = pathlib.Path(max(glob.glob(f"{I}/.horizon-cache/mod-content/*/items.json"), key=os.path.getmtime)).parent
ours = json.load(open(C / "items.json")); mobs = json.load(open(C / "entity-types.json")); blocks = {}; itemfile = {}
for p in glob.glob(f"{I}/horizon-*mods/*.hmod") + glob.glob(f"{I}/jars/*.jar"):
    with zipfile.ZipFile(p) as z:
        for n in z.namelist():
            if m := re.match(r"data/([^/]+)/horizon/(block|item)/(.+)\.json$", n):
                try: (blocks if m[2] == "block" else itemfile)[f"{m[1]}:{m[3]}"] = json.loads(z.read(n))
                except ValueError: pass
only = set(sys.argv[1:]); L = collections.defaultdict(list); N = collections.Counter()
def say(i, what, java, we): L[i.split(":")[0]].append((what, i, java, we)); N[what] += 1
def near(a, b): return abs(float(a) - float(b)) <= 0.011 + abs(float(a)) * 0.001
J = load("items"); mine = {i.split(":")[0] for i in ours}
SLOT = {"mainhand": "mainhand"}
for i, a in J.items():
    ns = i.split(":")[0]
    if ns == "minecraft" or ns not in mine or (only and ns not in only): continue
    b = ours.get(i)
    if b is None: say(i, "missing item", "exists", "-"); continue
    g = lambda k, d=None: b.get("minecraft:" + k, d)
    if a.get("max", 64) != g("max_stack_size", 64): say(i, "stack size", a.get("max"), g("max_stack_size", 64))
    if a.get("damage", 0) != (g("max_damage", 0) or 0): say(i, "durability", a.get("damage", 0), g("max_damage", 0))
    f, h = a.get("food"), g("food")
    if isinstance(f, dict) or h:
        if not isinstance(f, dict): say(i, "food", "not food", h)
        elif not h: say(i, "food", {k: f[k] for k in "nsa"}, "not food")
        elif f["n"] != h.get("nutrition") or not near(f["s"], h.get("saturation", 0)) or f["a"] != bool(h.get("can_always_eat")): say(i, "food", {k: f[k] for k in "nsa"}, h)
    at = {}
    for l in a.get("attr", []) if isinstance(a.get("attr"), list) else []:
        n, v, op, slot = l.split(" ", 3); n = n.split(":")[-1].split(".")[-1]; at[(n, slot.lower())] = round(at.get((n, slot.lower()), 0) + float(v), 4)
    bt = {}
    for m in g("attribute_modifiers") or []: k = (m["type"].split(":")[-1].split(".")[-1], m.get("slot", "any")); bt[k] = round(bt.get(k, 0) + m["amount"], 4)
    for k in sorted(set(at) | set(bt)):
        if not near(at.get(k, 0), bt.get(k, 0)): say(i, "attribute " + k[0], at.get(k, 0), bt.get(k, 0))
    if a.get("ench", 0) != ((g("enchantable") or {}).get("value", 0)): say(i, "enchantability", a.get("ench", 0), (g("enchantable") or {}).get("value", 0))
    if a.get("rarity", "COMMON").lower() != g("rarity", "common"): say(i, "rarity", a.get("rarity", "COMMON").lower(), g("rarity"))
    if bool(a.get("fire")) != ("minecraft:damage_resistant" in b): say(i, "fire proof", bool(a.get("fire")), "minecraft:damage_resistant" in b)
    if isinstance(a.get("tool"), dict):
        t = g("tool")
        s = [float(x) for x in re.findall(r"speed=Optional\[([\d.E+-]+)\]", a["tool"]["rules"])]; u = [r["speed"] for r in (t or {}).get("rules", []) if "speed" in r]
        if not t: say(i, "tool", f"speed {s[:3]}", "no tool")
        elif s and u and not near(max(x for x in s if x < 1e30) if any(x < 1e30 for x in s) else 0, max([x for x in u if x < 1e30] or [0])): say(i, "tool speed", s[:4], u[:4])
JB = load("blocks")
for i, a in JB.items():
    ns = i.split(":")[0]
    if ns == "minecraft" or ns not in mine or (only and ns not in only): continue
    b = blocks.get(i)
    if b is None: say(i, "missing block", "exists", "-") if i not in ours else None; continue
    b = {**b, **(b.get("properties") if isinstance(b.get("properties"), dict) and "hardness" in b.get("properties", {}) else {})}
    if "hard" in a and "hardness" in b and not near(a["hard"], b["hardness"]): say(i, "hardness", a["hard"], b["hardness"])
    r = b.get("resistance", b.get("explosion_resistance"))
    if "blast" in a and r is not None and not near(a["blast"], r): say(i, "blast resistance", a["blast"], r)
    for key, names in (("tool", ("requires_correct_tool", "requires_tool", "requires_correct_tool_for_drops")),):
        v = next((b[n] for n in names if n in b), False)
        if key in a and a[key] != bool(v): say(i, "needs the right tool", a[key], bool(v))
JM = load("mobs")
for i, a in JM.items():
    ns = i.split(":")[0]
    if ns == "minecraft" or ns not in mine or (only and ns not in only): continue
    b = mobs.get(i)
    if b is None: say(i, "missing creature", a.get("cat"), "-"); continue
    for k, w in (("w", "width"), ("h", "height")):
        if not near(a[k], b[w]): say(i, w, a[k], b[w])
    if isinstance(a.get("attr"), dict) and b.get("attributes"):
        for k, w in (("max_health", "max_health"), ("movement_speed", "movement_speed"), ("attack_damage", "attack_damage"), ("armor", "armor"), ("follow_range", "follow_range"), ("knockback_resistance", "knockback_resistance")):
            x, y = a["attr"].get("minecraft:generic." + k), b["attributes"].get("minecraft:" + w)
            if x is not None and y is not None and not near(x, y): say(i, k, x, y)
for f in O.glob("*.md") if not only else []: f.unlink()
for ns, l in L.items():
    l.sort(key=str)
    (O / f"{ns}.md").write_text(f"# {ns}: what the running original says and we say differently ({len(l)})\n| what | id | original | ours |\n|---|---|---|---|\n" + "".join(f"| {w} | {i} | {a} | {b} |\n" for w, i, a, b in l))
print(sum(N.values()), dict(N.most_common())); print(sorted(((len(v), k) for k, v in L.items()), reverse=True)[:60])
