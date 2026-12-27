#!/usr/bin/env python3
"""fix_recipes.py [--apply] <package or mod folder>...: vanilla-type recipes still in the 1.21.1 shape -> today's shape
(Horizon's own converter), old item ids, components that no longer exist, item names stored as text."""
import collections, json, pathlib, re, subprocess, sys, zipfile
APPLY = "--apply" in sys.argv; TOOL = pathlib.Path.home() / "horizon/tools-src/loot-upgrade/target/release/loot-upgrade"
WANT = re.compile(r"(^|/)data/[^/]+/recipe/.*\.json$"); REN = {"minecraft:chain": "minecraft:iron_chain", "minecraft:grass": "minecraft:short_grass", "minecraft:scute": "minecraft:turtle_scute"}
def tidy(o):
    if isinstance(o, list): return [tidy(x) for x in o]
    if isinstance(o, str): return REN.get(o, o)
    if not isinstance(o, dict): return o
    o = {k: tidy(v) for k, v in o.items()}
    c = o.get("components")
    if isinstance(c, dict):
        for k in ("minecraft:hide_additional_tooltip", "minecraft:hide_tooltip", "hide_additional_tooltip"): c.pop(k, None)
        for k in ("minecraft:item_name", "minecraft:custom_name"):
            if isinstance(c.get(k), str) and c[k][:1] in '{"[':
                try: c[k] = json.loads(c[k])
                except ValueError: pass
    return o
tot = collections.Counter()
for a in [x for x in sys.argv[1:] if x != "--apply"]:
    p = pathlib.Path(a); pkg = p.suffix == ".hmod"
    if pkg:
        with zipfile.ZipFile(p) as z:
            if not any(map(WANT.search, z.namelist())): continue
            files = [(n, z.read(n)) for n in z.namelist() if not n.endswith("/")]
    else: files = [(str(f.relative_to(p)), f.read_bytes()) for f in p.rglob("*.json") if f.is_file() and f.relative_to(p).parts[0] not in ("target", ".git", ".horizon", "reference")]
    todo = []
    for i, (n, b) in enumerate(files):
        if WANT.search(n):
            try: d = json.loads(b)
            except ValueError: print("UNREADABLE", p.name, n); continue
            if isinstance(d, dict): todo.append((i, n, d))
    if not todo: continue
    van = lambda d: str(d.get("type", "")).startswith("minecraft:") or ":" not in str(d.get("type", ""))
    new = json.loads(subprocess.run([TOOL, "recipes"], input=json.dumps([tidy(d) if van(d) else d for _, _, d in todo]).encode(), stdout=subprocess.PIPE, check=True).stdout)
    ch = [(i, n, d) for (i, n, o), d in zip(todo, new) if d != o and van(o)]
    if not ch: continue
    tot["recipes"] += len(ch); print(p.name, len(ch), "of", len(todo), ch[0][1].split("/")[-1])
    if APPLY:
        for i, n, d in ch:
            files[i] = (n, json.dumps(d, indent=2).encode() + b"\n")
            if not pkg: (p / n).write_bytes(files[i][1])
        if pkg:
            t = p.with_suffix(".tmp")
            with zipfile.ZipFile(t, "w", zipfile.ZIP_DEFLATED) as z:
                for n, b in files: z.writestr(zipfile.ZipInfo(n), b, zipfile.ZIP_DEFLATED)
            t.replace(p)
print(tot["recipes"], "converted" if APPLY else "to convert")
