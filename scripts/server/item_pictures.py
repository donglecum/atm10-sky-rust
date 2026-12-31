#!/usr/bin/env python3
"""item_pictures.py [--write]: items of the last started Sky pack that have no `assets/<mod>/items/<id>.json`, so the game draws them pink.
With --write, those whose `models/item/<id>.json` exists in the mod's source get the plain definition (26.x needs it, 1.21.1 did not)."""
import collections, glob, json, os, pathlib, sys, zipfile
I = pathlib.Path.home() / ".local/share/horizon/instances/sky-combined"; R = pathlib.Path(__file__).resolve().parents[2] / "mods-src"
have = set()
for z in [*I.glob("jars/*.jar"), *I.glob("horizon-*mods/*.hmod")]:
    for n in zipfile.ZipFile(z).namelist():
        p = n.split("/")
        if len(p) > 3 and p[0] == "assets" and p[2] == "items" and n.endswith(".json"): have.add(p[1] + ":" + "/".join(p[3:])[:-5])
items = json.load(open(max(glob.glob(str(I / ".horizon-cache/mod-content/*/items.json")), key=os.path.getmtime)))
left = collections.defaultdict(list)
for i in items:
    m, _, n = i.partition(":")
    if m == "minecraft" or i in have: continue
    d = next((x for x in (R / m, R / "_upstream" / m) if x.is_dir()), None); a = d and d / "assets" / m
    if a and (a / "items" / f"{n}.json").exists(): left[m].append(n + " (in the source, not in the pack)"); continue
    if a and (a / "models/item" / f"{n}.json").exists():
        if "--write" in sys.argv:
            f = a / "items" / f"{n}.json"; f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(json.dumps({"model": {"type": "minecraft:model", "model": f"{m}:item/{n}"}}, indent=2) + "\n"); left[m].append(n + " (written)")
        else: left[m].append(n + " (model there)")
    else: left[m].append(n)
for m, l in sorted(left.items(), key=lambda x: -len(x[1])): print(len(l), m, ", ".join(l[:60]))
