"""loot_shape.py: compares drop tables of the running original with ours by what they DO, and gives the original's table in today's form (used by align_final.py).
Spelling is no difference: where "survives explosion" stands, the old way to name a block state, the shears test, a mod's "optional item" entry.
A table is only taken over when the game knows everything in it and nothing of ours is lost: what a block keeps inside (energy, contents, colours) is
written with OUR mods' own marks, so a table that copies anything into the item stays ours."""
import collections, hashlib, json, os, pickle, subprocess
TOOL = os.path.expanduser("~/horizon/tools-src/loot-upgrade/target/release/loot-upgrade")
RENAMED = {"minecraft:chain": "minecraft:iron_chain", "minecraft:grass": "minecraft:short_grass"}
OPTIONAL = {"productivelib:optional_loot_item", "dyenamicsandfriends:optional_loot_item"}
ANY = {"type": "minecraft:match_tool", "predicate": {}}; SILK = "minecraft:tool/can_silk_touch"; SHEAR = "minecraft:tool/can_shear"
listed = lambda x: [] if x is None else x if isinstance(x, list) else [x]
def today(tables):
    """the original's tables in the game's current form"""
    ids = sorted(tables); new = json.loads(subprocess.run([TOOL], input=json.dumps([tables[i] for i in ids]).encode(), stdout=subprocess.PIPE, check=True).stdout)
    return {i: ours(d) for i, d in zip(ids, new)}
def ours(v):
    """entries of a helper library written as the game's own"""
    if isinstance(v, list): return [ours(x) for x in v]
    if not isinstance(v, dict): return RENAMED.get(v, v) if isinstance(v, str) else v
    if v.get("type") == "neoforge:can_item_perform_ability" and str(v.get("ability", "")).startswith("shears_"): return SHEAR
    d = {k: ours(x) for k, x in v.items() if k != "neoforge:conditions" and not (k == "name" and "rolls" in v)}
    if d.get("type") in OPTIONAL: d["type"] = "minecraft:item"
    if d.get("type") == "minecraft:tag" and "expand" in d and isinstance(d.get("name"), str): d["items"] = "#" + d.pop("name")
    if d.get("type") == "minecraft:time_check": d.setdefault("clock", "minecraft:overworld")
    for k in ("condition", "terms"):  # a tool test that asks for nothing
        if k in d and any(x == ANY for x in listed(d[k])):
            d[k] = [x for x in listed(d[k]) if x != ANY]
            if not d[k]: del d[k]
            elif k == "condition" and len(d[k]) == 1: d[k] = d[k][0]
    return d
def term(c):
    if isinstance(c, str): return c
    c = {k: x for k, x in c.items()}; t = str(c.get("type", "")).split(":")[-1]
    if t == "match_tool":
        s = json.dumps(c.get("predicate", {}))
        if "silk_touch" in s and "mending" not in s: return SILK
        if '"minecraft:shears"' in s or '"#c:tools/shear"' in s or '"#c:tools/shears"' in s: return SHEAR
    if t in ("block_state_property", "match_block"): return {"type": "state", "of": c.get("block") or c.get("blocks"), "is": {k: str(x) for k, x in (c.get("properties") or c.get("state") or {}).items()}}
    if t in ("all_of", "any_of"): return {"type": t, "terms": sorted((term(x) for x in listed(c.get("terms"))), key=str)}
    if t == "inverted": return {"type": t, "term": term(c["term"])}
    return num(c)
def num(v):
    if isinstance(v, dict):
        v = {k: num(x) for k, x in v.items()}
        if v.get("type") == "minecraft:constant" and "value" in v: return v["value"]
        if v.get("type") == "minecraft:uniform": v.pop("type")
        return dict(sorted(v.items()))
    if isinstance(v, list): return num(v[0]) if len(v) == 1 else [num(x) for x in v]
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else v
def terms(c):
    out = []
    for x in listed(c):
        x = term(x)
        if isinstance(x, dict) and x["type"] == "all_of": out += x["terms"]
        elif not (isinstance(x, dict) and str(x.get("type")).endswith("survives_explosion")): out.append(x)
    return out
def mods(m):
    out = []
    for x in listed(m):
        t = str(x.get("type", "")).split(":")[-1]
        if t == "explosion_decay": continue
        x = {**x}; c = terms(x.pop("condition", None)); x = num({k: y for k, y in x.items() if not (k == "add" and y is False)}); out.append({**x, **({"if": sorted(c, key=str)} if c else {})})
    return out
def entry(e, c=(), m=()):
    t = str(e.get("type", "")).split(":")[-1]; o = {"type": t}; c = [*c, *terms(e.get("condition"))]; m = [*m, *mods(e.get("modifier"))]
    if t in ("alternatives", "group", "sequence"): o["children"] = [entry(x) for x in e.get("children", [])]
    for k, x in e.items():
        if k not in ("type", "condition", "modifier", "children") and not (k == "weight" and x == 1 or k == "quality" and x == 0 or k == "expand" and x is False): o[k] = num(x)
    if c: o["if"] = sorted(c, key=str)
    if m: o["do"] = sorted(m, key=str)
    if t == "alternatives" and len(o["children"]) == 1 and set(o) == {"type", "children"}: return o["children"][0]
    return o
def does(d):
    """what a table does, spelled one way"""
    out = []; whole = mods(d.get("modifier"))
    for p in d.get("pools", []):
        c, m, e = terms(p.get("condition")), mods(p.get("modifier")), p.get("entries", [])
        if len(e) == 1: r = {"entries": [entry(e[0], c, m + whole)]}
        else: r = {"entries": sorted((entry(x) for x in e), key=str), **({"if": sorted(c, key=str)} if c else {}), **({"do": sorted(m + whole, key=str)} if m + whole else {})}
        roll = num(p.get("rolls", 1))
        if roll != 1: r["rolls"] = roll
        if p.get("bonus_rolls"): r["bonus"] = num(p["bonus_rolls"])
        if r["entries"] and not all(x["type"] == "empty" for x in r["entries"]): out.append(r)
    return sorted(out, key=str)
def walk(v, types, names, role=None):
    if isinstance(v, list): [walk(x, types, names, role) for x in v]
    elif isinstance(v, dict):
        t = v.get("type")
        if isinstance(t, str) and (role or "pools" not in v): types.add((role, t if ":" in t else "minecraft:" + t))
        if str(t).split(":")[-1] == "item" and isinstance(v.get("name"), str): names.add(v["name"])
        for k, x in v.items(): walk(x, types, names, {"modifier": "do", "condition": "if", "term": "if", "terms": "if", "entries": "entry", "children": "entry"}.get(k))
def keeps(d):
    """whether a table copies something of the block into the item"""
    t = set(); walk(d, t, set()); return any(x.split(":")[-1].startswith("copy_") or x.split(":")[-1] in ("set_contents", "dynamic") or role in ("do", "entry") and not x.startswith("minecraft:") for role, x in t)
def states(v, out):
    """block properties a table asks for"""
    if isinstance(v, list): [states(x, out) for x in v]
    elif isinstance(v, dict):
        if v.get("type") == "state": out |= {(v["of"], k) for k in v["is"]}
        [states(x, out) for x in v.values()]
    return out
def original(orig, vanilla):
    """the original's tables today, what they do, and the old game's own; kept on disk under the hash of everything they are made from"""
    h = hashlib.sha256(open(__file__, "rb").read() + open(TOOL, "rb").read()); [h.update(json.dumps(x, sort_keys=True).encode()) for x in (orig, vanilla)]
    f = os.path.expanduser(f"~/horizon/work/loot-cache/{h.hexdigest()}.pkl")
    if os.path.exists(f):
        with open(f, "rb") as x: return pickle.load(x)
    org = today(orig); do, bad = {}, {}
    for i, d in org.items():
        try: do[i] = does(d)
        except (KeyError, TypeError, AttributeError) as e: bad[i] = repr(e)
    r = org, do, bad, {i: does(d) for i, d in today(vanilla).items()}; os.makedirs(os.path.dirname(f), exist_ok=True)
    with open(f + ".tmp", "wb") as x: pickle.dump(r, x)
    os.replace(f + ".tmp", f); return r
def unknown_tables(v, known, bad):
    """the value without entries that name a drop table nobody has: one such name and the game opens no world"""
    if isinstance(v, list): return [y for x in v if (y := unknown_tables(x, known, bad)) is not None]
    if not isinstance(v, dict): return v
    if v.get("type") == "minecraft:loot_table" and isinstance(v.get("value"), str) and v["value"] not in known: bad.add(v["value"]); return None
    return {k: y for k, x in v.items() if (y := unknown_tables(x, known, bad)) is not None}
def align(orig, ours_, vanilla, items, blocks, has):
    """-> tables to write, counts, notes"""
    n, left, new = collections.Counter(), collections.defaultdict(list), {}; org, do, bad, old = original(orig, {i: d for i, d in vanilla.items() if i in orig}); types = set(); known = items | blocks
    for d in ours_.values(): walk(d, types, set())
    for i, d in sorted(org.items()):
        if i in bad: left["cannot be read"].append([i, bad[i]]); continue
        a = do[i]
        b = ours_.get(i)
        if i in old and a == old[i]: n["drop tables: the game's own, unchanged by the original"] += 1; continue
        if b is not None and a == does(b): n["drop tables the same"] += 1; continue
        t, nm, nb = set(), set(), set(); walk(d, t, nm)
        if b is not None: walk(b, set(), nb)
        elif not a: n["drop tables: nothing in it and none here"] += 1; continue
        elif "blocks/" in i and i.replace("blocks/", "", 1) not in known: left["block not here"].append(i); continue
        more = "ours stays" if b is not None else "missing"
        if t - types: left[more + ": a kind the game does not know"].append([i, sorted(x[1] for x in t - types)]); continue
        if nm - items: left[more + ": item not here"].append([i, sorted(nm - items)]); continue
        if b is None and ("copy_" in json.dumps(d)): left["missing: keeps something in the item"].append(i); continue
        if b is not None:
            if keeps(b) or keeps(d): left["ours stays: keeps something in the item"].append([i, sorted(nm ^ nb)]); continue
            if nb - nm and nm <= nb: left["ours stays: drops more"].append([i, sorted(nb - nm)]); continue
            if [x for x in states(a, set()) - states(does(b), set()) if not has(*x)]: left["ours stays: asks for another block state"].append([i, sorted(states(a, set()))]); continue
        n["drop tables corrected" if b is not None else "drop tables added"] += 1; left["corrected" if b is not None else "added"].append([i, sorted(nb), sorted(nm)]); new[i] = d
    have = set(new) | set(ours_) | set(vanilla)
    for i in new:
        bad = set(); new[i] = unknown_tables(new[i], have, bad)
        if bad: left["names a table that is not here"].append([i, sorted(bad)])
    return new, n, left
