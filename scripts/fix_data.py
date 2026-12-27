#!/usr/bin/env python3
"""fix_data.py <instance> <errors file> [--apply]: repair the data files Horizon 26.4.1 refuses ("Couldn't parse data file ...").
Works on the instance's packages; for our own ports also on mods-src/<id>. Each repair is one of the rules below; anything else is listed."""
import collections, json, pathlib, re, sys, zipfile
root = pathlib.Path(__file__).resolve().parents[1]; inst = pathlib.Path.home() / ".local/share/horizon/instances" / sys.argv[1]; APPLY = "--apply" in sys.argv
errs = collections.defaultdict(list)
for l in open(sys.argv[2]):
    if m := re.match(r"Couldn't parse data file (data/\S+) \{[^}]*\}(.*)", l): errs[m[1]].append(m[2])
unknown = {k: {m[1] for v in errs.values() for w in v if (m := re.search(rf"Unknown minecraft:{k} (\S+)", w))} for k in ("item", "loot_condition_type", "loot_function_type", "trigger_type")}
did = collections.Counter(); DROP = object()
SHORT = lambda t: t.removeprefix("minecraft:")
def cond(c):
    if isinstance(c, list): return [cond(x) for x in c]
    if not isinstance(c, dict): return c
    t = SHORT(c.get("type", c.get("condition", "")) if isinstance(c.get("type", c.get("condition", "")), str) else "")
    if t.startswith(("tool/", "block/")): did["condition is a named predicate"] += 1; return "minecraft:" + t
    if t == "block_state_property":
        did["block_state_property -> match_block"] += 1; o = {"type": "minecraft:match_block", "blocks": c["block"]}
        if "properties" in c: o["state"] = c["properties"]
        return o
    return {k: cond(v) if k in ("terms", "term") else v for k, v in c.items()}
def fun(f):
    if isinstance(f, list): return [y for x in f if (y := fun(x)) is not DROP]
    if isinstance(f, dict):
        if f.get("type", f.get("function")) in unknown["loot_function_type"]: did["function of a mod, never read: removed"] += 1; return DROP
        return {k: cond(v) if k in ("condition", "conditions") else v for k, v in f.items()}
    return f
def entry(e):
    e = {k: (cond(v) if k in ("condition", "conditions") else fun(v) if k in ("modifier", "functions") else v) for k, v in e.items()}
    for k in ("modifier", "functions"):
        if e.get(k) in (DROP, []): e.pop(k)
    t = SHORT(e.get("type", ""))
    if t == "tag" and "name" in e and "items" not in e: did["tag entry: name -> items"] += 1; e["items"] = "#" + e.pop("name").lstrip("#")
    if t == "tag" and str(e.get("items")).startswith("#byg:"): did["entry for a mod not in the pack: removed"] += 1; return DROP
    if t == "item" and e.get("name") in unknown["item"]: did["entry for an item that does not exist: removed"] += 1; return DROP
    if "children" in e:
        e["children"] = [y for x in e["children"] if (y := entry(x)) is not DROP]
        if not e["children"]: return DROP
    return e
def table(d):
    d = {k: (fun(v) if k in ("modifier", "functions") else v) for k, v in d.items()}
    for k in ("modifier", "functions"):
        if d.get(k) in (DROP, []): d.pop(k)
    pools = []
    for p in d.get("pools", []):
        p = {k: (cond(v) if k in ("condition", "conditions") else fun(v) if k in ("modifier", "functions") else v) for k, v in p.items()}
        for k in ("modifier", "functions"):
            if p.get(k) in (DROP, []): p.pop(k)
        p["entries"] = [y for x in p.get("entries", []) if (y := entry(x)) is not DROP]
        if p["entries"]: pools.append(p)
    d["pools"] = pools; return d
def advancement(d):
    if any(c.get("trigger") in unknown["trigger_type"] for c in d.get("criteria", {}).values()): did["advancement with a trigger Horizon lacks: impossible"] += 1; d["criteria"] = {k: ({"trigger": "minecraft:impossible"} if c.get("trigger") in unknown["trigger_type"] else c) for k, c in d["criteria"].items()}
    return d
left = set(errs); changed = collections.Counter()
for pkg in sorted([*(inst / "horizon-mods").glob("*.hmod"), *(inst / "horizon-native-mods").glob("*.hmod")]):
    with zipfile.ZipFile(pkg) as z:
        key = lambda n: n.split("/datapack/", 1)[-1]  # Undergarden keeps its data in assets/<ns>/datapack/
        names = {key(n) for n in z.namelist()}
        if not names & set(errs): continue
        files = [(n, z.read(n)) for n in z.namelist() if not n.endswith("/")]
    out = []
    for n, b in files:
        if key(n) in errs:
            old = json.loads(b); new = (advancement if "/advancement/" in n else table)(old if "/advancement/" not in n else json.loads(b)); left.discard(key(n))
            nb = json.dumps(new, indent=2).encode()
            if new != json.loads(b):
                changed[pkg.stem] += 1; b = nb; src = root / "mods-src" / pkg.stem / n
                if APPLY and src.is_file(): src.write_bytes(nb + b"\n")
            else: print("UNCHANGED", pkg.stem, n, errs[key(n)][0][:120])
        out.append((n, b))
    if APPLY:
        with zipfile.ZipFile(pkg.with_suffix(".tmp"), "w", zipfile.ZIP_DEFLATED) as z:
            for n, b in out: z.writestr(zipfile.ZipInfo(n), b, zipfile.ZIP_DEFLATED)
        pkg.with_suffix(".tmp").replace(pkg)
print(dict(changed)); print(dict(did)); print(len(left), "files not found in any package:", sorted(left)[:20])
