#!/usr/bin/env python3
"""overlay.py: puts mods-src/skypack/overlay/<package>/ into the installed packages of atm10-next (tags are joined, other files replaced).
Runs with every build: a package that was installed anew has lost them. Changes nothing when everything is in already."""
import json, os, sys, zipfile
A = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../mods-src/skypack/overlay"); I = os.path.expanduser("~/.local/share/horizon/instances/atm10-next/"); tot = 0
O = os.path.join(os.path.dirname(A), "original")  # scripts/recipe_repair.py: recipes brought back to the original's; Sky's own files win over them
def join(o, d):
    name = lambda x: x if isinstance(x, str) else x["id"]; have = {name(x) for x in o["values"]}
    return {**o, "values": o["values"] + [x for x in d["values"] if name(x) not in have]}
for pk in sorted({x for f in (O, A) if os.path.isdir(f) for x in os.listdir(f)}):
    p = next((f"{I}{d}/{pk}.hmod" for d in ("horizon-native-mods", "horizon-mods") if os.path.exists(f"{I}{d}/{pk}.hmod")), None)
    if not p: print("not installed:", pk); continue
    new = {}
    for B in (O, A):
        for r, _, fs in os.walk(f"{B}/{pk}"):
            for f in fs:
                n = os.path.relpath(os.path.join(r, f), f"{B}/{pk}"); d = json.load(open(os.path.join(r, f))); new[n] = join(new[n], d) if n in new and "/tags/" in n else d
    with zipfile.ZipFile(p) as z: old = [(i, z.read(i)) for i in z.infolist() if not i.is_dir()]
    ch = 0; out = []
    for i, b in old:
        if i.filename in new:
            d = new.pop(i.filename); o = json.loads(b)
            if "/tags/" in i.filename: d = join(o, d)
            if d != o: b = json.dumps(d, ensure_ascii=False).encode(); ch += 1
        out.append((i.filename, b))
    out += [(n, json.dumps(d, ensure_ascii=False).encode()) for n, d in new.items()]; ch += len(new)
    if ch:
        t = p + ".tmp"
        with zipfile.ZipFile(t, "w", zipfile.ZIP_DEFLATED) as z:
            for n, b in out: z.writestr(zipfile.ZipInfo(n), b, zipfile.ZIP_DEFLATED)
        os.replace(t, p); tot += ch; print("sky overlay:", pk, ch)
print("sky overlay:", tot, "files put in")
