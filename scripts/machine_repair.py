#!/usr/bin/env python3
"""machine_repair.py <original jars,...> <folder with our packages> <known ids json> [--write]: brings back machine recipes (Mekanism, Botany Pots, ...) our packages lack.
Only for recipe types our ports read from data files: a type counts when at least 3 of its recipes exist in both, and one of the plain conversions
below turns the original's file into ours for 9 of 10 of them. A recipe comes back when its conditions hold and every name in it is known: an item or
block of the running game (known ids), a filled tag, or a name one of our own recipes of that kind already uses (fluids, chemicals).
--write puts the files into mods-src/skypack/original/<package>/ like recipe_repair.py; what is left out, and why, into tracker/machine-left.json."""
import collections, glob, json, os, re, sys
H = os.path.expanduser("~"); R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [R + "/scripts", R + "/scripts/server"]
import recipe_compare as rc
from sky_conditions import Facts
q = lambda t: t if ":" in t else "minecraft:" + t
bare = lambda d: {k: v for k, v in d.items() if k not in ("neoforge:conditions", "bookshelf:load_conditions")}
def flat(v):
    """{"item": x} -> x, {"tag": x} -> #x, a count of 1 is not written"""
    if isinstance(v, dict):
        if set(v) == {"item"} and isinstance(v["item"], str): return v["item"]
        if set(v) == {"tag"} and isinstance(v["tag"], str): return "#" + v["tag"].lstrip("#")
        return {k: flat(x) for k, x in v.items() if not (k == "count" and x == 1 and "id" in v)}
    return [flat(x) for x in v] if isinstance(v, list) else v
def unwrap(v):
    """a compound of one ingredient is that ingredient"""
    if isinstance(v, dict):
        if v.get("type") == "neoforge:compound" and len(v.get("ingredients", [])) == 1: return unwrap(v["ingredients"][0])
        return {k: unwrap(x) for k, x in v.items()}
    return [unwrap(x) for x in v] if isinstance(v, list) else v
def cutting(d):
    d = flat(d); d["result"] = [{**(r["item"] if isinstance(r.get("item"), dict) else {"id": r["item"]} if "item" in r else {}), **{k: x for k, x in r.items() if k != "item"}} for r in d["result"]]
    if isinstance(d.get("sound"), dict): d["sound"] = d["sound"]["sound_id"]
    t = d["tool"]; a = next((x for x in t if isinstance(x, dict) and "action" in x), None) if isinstance(t, list) else t if isinstance(t, dict) and "action" in t else None
    if a and a["action"] == "knife_dig" or t in ("#c:tools/knife", ["#c:tools/knife"]): d["tool"] = "#c:tools/knives"
    elif a: d["tool"] = {"fabric:type": "farmersdelight:tool_action", "action": a["action"]}
    return d
def crop(d):
    """a plant drawn from several parts also names its block (our Botany Pots reads it)"""
    b = d["display"][0]["block_state"]["block"] if isinstance(d.get("display"), list) and "block_state" in d["display"][0] else None
    return {**d, "block": b} if b and "block" not in d else d
WAYS = [("as it is", lambda d: d), ("crop", crop), ("one ingredient", unwrap), ("flat", lambda d: flat(unwrap(d))), ("cutting", cutting)]
def same(a, b):
    n = lambda v: {k: n(x) for k, x in v.items()} if isinstance(v, dict) else [n(x) for x in v] if isinstance(v, list) else float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else v
    return n(a) == n(b) or n(flat(a)) == n(flat(b)) and unwrap(a) == a if a is not None else False
def names(v, out, tag=False):
    if isinstance(v, dict):
        for k, x in v.items():
            if k not in ("type", "neoforge:conditions", "pattern", "fabric:type", "action", "sound"): names(x, out, k in ("tag", "fluid_tag", "fluidTag"))
    elif isinstance(v, list): [names(x, out, tag) for x in v]
    elif isinstance(v, str) and re.fullmatch(r"#?[a-z0-9_.-]+:[a-z0-9_./-]+", v): out.add("#" + v if tag and v[0] != "#" else v)
def main():
    a = [x for x in sys.argv[1:] if x != "--write"]; write = "--write" in sys.argv
    packs = sorted(glob.glob(a[1] + "/*.hmod")); our = rc.read(packs); org = rc.read([j for d in a[0].split(",") for j in sorted(glob.glob(d + "/**/*.jar", recursive=True))])
    known = set(json.load(open(a[2]))); sky = {v["modId"] for v in json.load(open(H + "/horizon/work/sky/config/crash_assistant/modlist.json", encoding="utf-8-sig")).values() if v.get("modId")}
    facts = Facts(H + "/.local/share/horizon/instances/atm10-to-the-sky", packs, sky); facts.items |= known; filled = {k for k, v in {**facts.full["item"], **facts.full["fluid"]}.items() if v} if isinstance(facts.full["item"], dict) else set(facts.full["item"]) | set(facts.full["fluid"])
    pack = {os.path.basename(p)[:-5] for p in packs}; ns_pack = collections.defaultdict(collections.Counter); used = collections.defaultdict(set)
    for i, (d, p) in our.items():
        ns_pack[i.split(":")[0]][p[:-5]] += 1; names(d, used[q(d.get("type", "")).split(":")[0]])
    pairs = collections.defaultdict(list)
    for i, (d, _) in org.items():
        t = q(d.get("type", ""))
        if not t.startswith("minecraft:") and i in our and q(our[i][0].get("type", "")) == t: pairs[t].append((bare(d), bare(our[i][0])))
    way = {}
    for t, l in pairs.items():
        def score(f):
            n = e = 0
            for x, y in l:
                try: z = f(json.loads(json.dumps(x)))
                except (KeyError, TypeError, AttributeError): continue
                n += same(z, y); e += z == y
            return n, e
        best = max(WAYS, key=lambda w: score(w[1])); n, _ = score(best[1])
        if len(l) >= 3 and n >= .9 * len(l): way[t] = best
    left = collections.defaultdict(list); out = {}; per = collections.Counter()
    for i, (d, jar) in sorted(org.items()):
        t = q(d.get("type", "")); ns, path = i.split(":", 1)
        if t.startswith("minecraft:") or i in our: continue
        if t not in way: left["type not read from files, or written another way: " + t].append(i); continue
        c = [facts.answer(x) for x in d.get("neoforge:conditions", [])] + [all(b in known for b in x.get("values", [])) if x.get("type") == "bookshelf:block_exists" else None for x in d.get("bookshelf:load_conditions", [])]
        if any(x is not True for x in c): left["its condition says no"].append(i); continue
        pk = ns if ns in pack else ns_pack[ns].most_common(1)[0][0] if ns_pack[ns] else None
        if not pk: left["no package of ours for " + ns].append(i); continue
        s = set(); names(bare(d), s); bad = sorted(x for x in s if x not in known and x not in used[t.split(":")[0]] and not (x[0] == "#" and x[1:] in filled))
        if bad: left["unknown here: " + bad[0]].append(i); continue
        try: out[pk, f"data/{ns}/recipe/{path}.json"] = way[t][1](json.loads(json.dumps(bare(d)))); per[t] += 1
        except (KeyError, TypeError, AttributeError): left["cannot be written our way"].append(i)
    print(len(way), "types read from files;", sum(per.values()), "recipes come back:", ", ".join(f"{k} {v}" for k, v in per.most_common(40)))
    g = collections.Counter({k: len(v) for k, v in left.items()}); print("LEFT OUT:", sum(g.values()), dict(g.most_common(45)))
    if write:
        json.dump(left, open(R + "/tracker/machine-left.json", "w"), indent=1)
        for (pk, f), d in out.items():
            p = f"{R}/mods-src/skypack/original/{pk}/{f}"; os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "w").write(json.dumps(d, indent=1, ensure_ascii=False) + "\n")
        print(len(out), "files written")
if __name__ == "__main__": main()
