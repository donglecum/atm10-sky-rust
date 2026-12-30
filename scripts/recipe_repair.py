#!/usr/bin/env python3
"""recipe_repair.py <original jars,...> <packages folder> <tags.json> [--write]: brings recipes of our packages back to the original's inputs.
tags.json: {"tag": true|false} as the RUNNING game answered (true = known and not empty). --write puts the files into mods-src/skypack/original/<package>/ (overlay.py applies them; Sky's own overlay/ goes on top).
Recipes that Sky takes out come back here too: its scripts must see them to change them, and its filter takes them out of the game.
After --write run scripts/pack/run.sh, so that Sky's scripts see the recipes that came back.
Changes only what is certain, everything else is listed: same recipe type, every input a plain item or tag that exists here, the result stays OURS
(the ports keep their own components there). Recipes Sky removes or replaces (recipe_filter/removed.json) and files the overlay already has are left alone.
Also adds recipes we lack when their result is a plain item that exists, all inputs exist and all load conditions are answered with yes."""
import collections, glob, json, os, re, sys, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import recipe_compare as rc
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "server")); from sky_conditions import Facts
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."); OV = R + "/mods-src/skypack/overlay"; OUT = R + "/mods-src/skypack/original"; H = os.path.expanduser("~")
RENAMED = {"minecraft:chain": "minecraft:iron_chain", "minecraft:grass": "minecraft:short_grass"}
KINDS = {"minecraft:crafting_shaped", "minecraft:crafting_shapeless", "minecraft:smelting", "minecraft:blasting", "minecraft:smoking", "minecraft:campfire_cooking", "minecraft:stonecutting", "minecraft:smithing_transform"}
class No(Exception): pass
def main():
    a = [x for x in sys.argv[1:] if x != "--write"]; write = "--write" in sys.argv; tagok = json.load(open(a[2])) if os.path.exists(a[2]) else {}
    org = rc.read([j for d in a[0].split(",") for j in sorted(glob.glob(d + "/**/*.jar", recursive=True))]); packs = sorted(glob.glob(a[1] + "/*.hmod")); our = rc.read(packs)
    facts = Facts(H + "/.local/share/horizon/instances/atm10-to-the-sky", packs, set()); items = set(facts.items)
    with zipfile.ZipFile(H + "/.local/share/horizon-launcher/minecraft/versions/26.4.1/26.4.1.jar") as z: items |= {"minecraft:" + m[1] for n in z.namelist() if (m := re.fullmatch(r"assets/minecraft/items/(.+)\.json", n))}
    home = {}; mods = {"minecraft", "neoforge"}  # which package holds a namespace's recipes; which mods are here
    for p in packs:
        s = os.path.basename(p)[:-5]; mods.add(s)
        with zipfile.ZipFile(p) as z:
            c = collections.Counter(m[1] for n in z.namelist() if (m := re.match(r"data/([^/]+)/recipe/", n))); mods |= {m[1] for n in z.namelist() if (m := re.match(r"assets/([^/]+)/items/", n))}
        for ns, k in c.items():
            if k > home.get(ns, ("", 0))[1]: home[ns] = (s, k)
    facts.mods |= mods | {"ae2", "create", "occultism", "jei"}; asked = set()
    def one(v):
        if not isinstance(v, str): raise No("special ingredient")
        if v[0] == "#":
            asked.add(v[1:])
            if tagok.get(v[1:]) is not True: raise No("tag not here: " + v)
            return v
        v = RENAMED.get(v, v)
        if v not in items: raise No("item not here: " + v)
        return v
    def ingr(v):
        n = rc.ing(v)
        if isinstance(n, list):
            keep = []
            for x in n:  # a choice keeps the members we have
                try: keep.append(one(x))
                except No:
                    if not isinstance(x, str) or x[0] == "#": raise
            if not keep: raise No("no member of the choice is here")
            return keep[0] if len(keep) == 1 else keep
        return one(n)
    def convert(d, result):
        t = d["type"] if ":" in d["type"] else "minecraft:" + d["type"]; o = {"type": t}
        for k in ("category", "group", "show_notification"):
            if k in d: o[k] = d[k]
        if "pattern" in d: used = set("".join(d["pattern"])); o["pattern"] = d["pattern"]; o["key"] = {k: ingr(v) for k, v in d["key"].items() if k in used}
        if "ingredients" in d: o["ingredients"] = [ingr(x) for x in d["ingredients"]]
        for k in ("ingredient", "template", "base", "addition"):
            if k in d: o[k] = ingr(d[k])
        for k in ("experience", "cookingtime"):
            if k in d: o[k] = d[k]
        o["result"] = result; return o
    n = collections.Counter(); left = collections.defaultdict(list); out = {}; per = collections.Counter()
    for i, (d, jar) in sorted(org.items()):
        t = d.get("type", ""); t = t if ":" in t else "minecraft:" + t; ns, path = i.split(":", 1)
        if t == "cucumber:shaped_no_mirror": t = "minecraft:crafting_shaped"; d = {**d, "type": t}  # as our Mystical Agriculture ships it (mirrored works too)
        if t not in KINDS or ns not in home: continue
        f = f"data/{ns}/recipe/{path}.json"
        if i in our:
            b, pk = our[i]; pk = pk[:-5]; x, y = rc.norm(d), rc.norm(b)
            old = lambda v: isinstance(v, dict) and "type" not in v or isinstance(v, list) and any(map(old, v))
            if x == y and not any(map(old, [*b.get("key", {}).values(), *b.get("ingredients", []), b.get("ingredient"), b.get("base"), b.get("addition"), b.get("template")])): continue
            why = "the overlay has it" if os.path.exists(f"{OV}/{pk}/{f}") and not tagok.get("__again__") else None
            if not why and (not y or x["type"] != y["type"]): why = "our recipe has another type"
            if why: left[why].append(i); continue
            try: new = convert(d, b["result"])
            except No as e: left[str(e)].append(i); continue
            if rc.norm(new) == y and x != y: n["only the result or a new name differs"] += 1; continue
            n["repaired"] += 1
        else:
            pk = home[ns][0]; r = d.get("result"); r = r if isinstance(r, dict) else {"id": r, "count": d.get("count", 1)}; r = {"id": r.get("id") or r.get("item"), **{k: v for k, v in r.items() if k not in ("id", "item")}}
            if r.get("components"): left["we lack it: result with components"].append(i); continue
            if r["id"] not in items: left["we lack it: no such item here"].append(i); continue
            if any(facts.answer(c) is not True for c in d.get("neoforge:conditions", [])): left["we lack it: its condition says no"].append(i); continue
            try: new = convert(d, r)
            except No as e: left["we lack it: " + str(e)].append(i); continue
            n["added"] += 1
        out[pk, f] = new; per[pk, "added" if i not in our else "repaired"] += 1
    # item groups recipes ask for and nobody here has: taken from NeoForge and the originals, only their members that exist here
    want = {k for k, v in tagok.items() if v is False}; got = collections.defaultdict(list); nf = glob.glob(H + "/.local/share/horizon-launcher/minecraft/libraries/net/neoforged/neoforge/*/neoforge-*-universal.jar")
    for j in nf + [j for d in a[0].split(",") for j in sorted(glob.glob(d + "/**/*.jar", recursive=True))]:
        try: z = zipfile.ZipFile(j)
        except (OSError, zipfile.BadZipFile): continue
        with z:
            for k in z.namelist():
                if (m := re.fullmatch(r"data/([^/]+)/tags/item/(.+)\.json", k)) and f"{m[1]}:{m[2]}" in want:
                    try: got[f"{m[1]}:{m[2]}"] += [v if isinstance(v, str) else v["id"] for v in json.loads(z.read(k)).get("values", [])]
                    except (ValueError, KeyError): pass
    good = {}
    for _ in range(4):  # groups inside groups
        for k, v in got.items():
            keep = sorted({x for x in (RENAMED.get(x, x) for x in v) if (x in items if x[0] != "#" else tagok.get(x[1:]) is True or x[1:] in facts.full["item"] or x[1:] in good)})
            if keep: good[k] = keep
    print("item groups added:", {k: len(v) for k, v in sorted(good.items())})
    print(dict(n)); print(", ".join(f"{k[0]} {k[1]} {v}" for k, v in per.most_common()))
    g = collections.Counter()
    for k, v in left.items(): g[re.sub(r"(here): .*", r"\1", k)] += len(v)
    print("LEFT ALONE:", dict(g.most_common())); json.dump(left, open(a[2] + ".left" if not write else R + "/tracker/recipe-left.json", "w"), indent=1)
    json.dump(sorted(asked), open(a[2] + ".ask", "w"))
    if write:
        for (pk, f), d in out.items():
            q = f"{OUT}/{pk}/{f}"; os.makedirs(os.path.dirname(q), exist_ok=True); open(q, "w").write(json.dumps(d, indent=1, ensure_ascii=False) + "\n")
        for k, v in good.items():
            ns, path = k.split(":", 1); pk = ns if os.path.exists(f"{a[1]}/{ns}.hmod") else "atmcompat"; q = f"{OUT}/{pk}/data/{ns}/tags/item/{path}.json"; os.makedirs(os.path.dirname(q), exist_ok=True)
            open(q, "w").write(json.dumps({"values": [{"id": x, "required": False} for x in v]}, indent=1) + "\n")
        print(len(out), "files written")
    return out
if __name__ == "__main__": main()
