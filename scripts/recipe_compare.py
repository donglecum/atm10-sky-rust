#!/usr/bin/env python3
"""recipe_compare.py <original jars folder[,second]> <packages folder>... [--json out]: compares every recipe FILE of the original jars (data only) with
the same file in our packages. Shapes that only differ in spelling (1.21.1 {"item":x} / {"tag":t} against 26.x "x" / "#t") count as equal.
Reports: recipes we lack, and per ingredient or result what differs. Skips recipes switched off by a condition naming a mod we don't have."""
import collections, glob, json, os, re, sys, zipfile
A = [a for a in sys.argv[1:] if a != "--json"]; OUT = sys.argv[sys.argv.index("--json") + 1] if "--json" in sys.argv else None
if OUT: A.remove(OUT)
SKIPK = {"category", "group", "show_notification", "neoforge:conditions", "conditions", "fabric:load_conditions", "id"}
def ing(v):
    """one ingredient in one spelling"""
    if isinstance(v, str): return v if ":" in v else ("#minecraft:" + v[1:] if v[:1] == "#" else "minecraft:" + v)
    if isinstance(v, list):
        l = sorted({json.dumps(ing(x), sort_keys=True) for x in v}); return json.loads(l[0]) if len(l) == 1 else [json.loads(x) for x in l]
    if isinstance(v, dict):
        d = {k: x for k, x in v.items() if k != "count" or x != 1}
        if set(d) == {"item"}: return ing(d["item"])
        if set(d) == {"tag"}: return ing("#" + d["tag"].lstrip("#"))
        if set(d) == {"id"}: return ing(d["id"])
        return {("id" if k == "item" else k): (ing(x) if k in ("item", "id", "items", "children", "base", "subtracted") else x) for k, x in d.items()}
    return v
def norm(d):
    t = d.get("type", ""); t = t if ":" in t else "minecraft:" + t
    if t in ("minecraft:crafting_shaped", "minecraft:crafting_shapeless", "minecraft:smelting", "minecraft:blasting", "minecraft:smoking", "minecraft:campfire_cooking", "minecraft:stonecutting", "minecraft:smithing_transform"):
        o = {"type": t}
        if "pattern" in d:  # by cell, so other key letters are no difference
            key = {k: ing(v) for k, v in d.get("key", {}).items()}; o["cells"] = [[key.get(c, c) if c != " " else None for c in r] for r in d["pattern"]]
        for k in ("ingredients",):
            if k in d: o[k] = sorted((ing(x) for x in d[k]), key=lambda x: json.dumps(x, sort_keys=True))
        for k in ("ingredient", "base", "addition", "template"):
            if k in d: o[k] = ing(d[k])
        r = d.get("result"); c = d.get("count", 1); r = r if isinstance(r, dict) else {"id": r, "count": c}
        o["result"] = {"id": r.get("id") or r.get("item"), "count": r.get("count", 1), "components": r.get("components")}
        if t.split(":")[1] in ("smelting", "blasting", "smoking", "campfire_cooking"): o["time"] = d.get("cookingtime", {"smelting": 200, "blasting": 100, "smoking": 100}.get(t.split(":")[1], 100)); o["xp"] = d.get("experience", 0)
        return o
def read(paths):
    got = {}
    for p in paths:
        try: z = zipfile.ZipFile(p)
        except (OSError, zipfile.BadZipFile): continue
        with z:
            for n in z.namelist():
                if m := re.fullmatch(r"data/([^/]+)/recipe/(.+)\.json", n):
                    try: got.setdefault(f"{m[1]}:{m[2]}", (json.loads(z.read(n)), os.path.basename(p)))
                    except ValueError: pass
    return got
def cells(o): return [c for r in o.get("cells", []) for c in r if c is not None] + o.get("ingredients", []) + [o[k] for k in ("ingredient", "base", "addition", "template") if k in o]
if __name__ == "__main__":
    org = read([j for a in A[0].split(",") for j in sorted(glob.glob(a + "/**/*.jar", recursive=True))]); our = read([p for a in A[1:] for p in sorted(glob.glob(a + "/*.hmod"))])
    ns = {k.split(":")[0] for k in our}; miss = collections.defaultdict(list); diff = collections.defaultdict(list); same = 0
    for i, (d, jar) in sorted(org.items()):
        a = norm(d)
        if not a or i.split(":")[0] not in ns: continue
        if i not in our: miss[i.split(":")[0]].append((i, d.get("neoforge:conditions"))); continue
        b = norm(our[i][0])
        if a == b: same += 1; continue
        if not b or a["type"] != b["type"]: diff[our[i][1]].append((i, "type", a["type"], our[i][0].get("type"))); continue
        ca, cb = ({json.dumps(x, sort_keys=True) for x in cells(o)} for o in (a, b)); what = []
        if ca != cb: what.append(("in", sorted(ca - cb), sorted(cb - ca)))
        if a["result"] != b["result"]: what.append(("out", a["result"], b["result"]))
        for k in ("time", "xp"):
            if a.get(k) != b.get(k): what.append((k, a.get(k), b.get(k)))
        if not what: what.append(("pattern", a.get("cells"), b.get("cells")))
        diff[our[i][1]].append((i, *what))
    print(f"{same} the same, {sum(map(len, diff.values()))} differ, {sum(map(len, miss.values()))} not in ours")
    if OUT: json.dump({"diff": diff, "missing": miss}, open(OUT, "w"), indent=1)
    for t, x in (("DIFFER", diff), ("MISSING", miss)): print(t, ", ".join(f"{k} {len(v)}" for k, v in sorted(x.items(), key=lambda k: -len(k[1]))))
