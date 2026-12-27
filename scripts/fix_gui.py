#!/usr/bin/env python3
"""fix_gui.py [--apply] <package.hmod>...: lists every menu picture a mod's code draws in assets/minecraft/atlases/gui.json. The game's GUI atlas holds
textures/gui/sprites/** and what atlases list; a picture outside it is not drawn. Named pictures ("ns:gui/x") and whole folders of built names ("ns:gui/dir/{}")."""
import json, os, re, sys, zipfile
A = "--apply" in sys.argv; tot = 0
for p in sys.argv[1:]:
    if p.startswith("--"): continue
    with zipfile.ZipFile(p) as z: files = [(n, z.read(n)) for n in z.namelist() if not n.endswith("/")]
    code = "\n".join(b.decode("utf-8", "replace") for n, b in files if n.startswith("src/") and n.endswith(".rs"))
    if not code: continue
    pics = {f"{m[1]}:{m[2]}" for n, _ in files if (m := re.fullmatch(r"assets/([^/]+)/textures/(.+)\.png", n))}
    F = "assets/minecraft/atlases/gui.json"; old = next((json.loads(b) for n, b in files if n == F), {"sources": []}); have = set(); dirs = []
    for s in old["sources"]:
        t = s.get("type", "").split(":")[-1]
        if t == "single": have.add(s.get("sprite") or s["resource"])
        elif t == "directory": dirs.append((s["source"].strip("/") + "/", s["prefix"]))
    for i in pics:
        ns, q = i.split(":", 1)
        for src, pre in dirs:
            if q.startswith(src): have.add(f"{ns}:{pre}{q[len(src):]}")
    names = set(re.findall(r'"([a-z0-9_.-]+:[a-z0-9_/.-]+)"', code)); built = {m.rsplit("/", 1)[0] + "/" for m in re.findall(r'"([a-z0-9_.-]+:[a-z0-9_/.-]*)\{[^"]*"', code) if "/" in m}
    # a path as the code of some mods gives it: "gui/x" with the namespace added elsewhere
    nss = {i.split(":")[0] for i in pics}; names |= {f"{ns}:{q}" for q in re.findall(r'"((?:gui|screens?|container)/[a-z0-9_/.-]+)"', code) for ns in nss}
    gui = lambda i: re.match(r"[^:]+:(gui|screens?|container|guis)/", i) and "/sprites/" not in i.replace(":gui/sprites/", ":gui/sprites/", 1)
    add = sorted(i for i in pics if i not in have and re.match(r"[^:]+:(gui|guis|screens?|container)/", i) and not re.match(r"[^:]+:gui/sprites/", i) and (i in names or any(i.startswith(b) for b in built)))
    if not add: continue
    tot += len(add); print(f"GUI atlas: {os.path.basename(p)[:-5]} +{len(add)}")
    if A:
        old["sources"] += [{"type": "minecraft:single", "resource": i} for i in add]; files = [(n, b) for n, b in files if n != F] + [(F, json.dumps(old, indent=1).encode())]
        with zipfile.ZipFile(p + ".tmp", "w", zipfile.ZIP_DEFLATED) as o: [o.writestr(zipfile.ZipInfo(n), b, zipfile.ZIP_DEFLATED) for n, b in files]
        os.replace(p + ".tmp", p)
print(tot, "pictures")
