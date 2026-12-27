#!/usr/bin/env python3
"""overlay.py: puts mods-src/skypack/overlay/<package>/ into the installed packages of atm10-next (tags are joined, other files replaced).
Runs with every build: a package that was installed anew has lost them. Changes nothing when everything is in already."""
import json, os, sys, zipfile
A = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../mods-src/skypack/overlay"); I = os.path.expanduser("~/.local/share/horizon/instances/atm10-next/"); tot = 0
for pk in sorted(os.listdir(A)) if os.path.isdir(A) else []:
    p = next((f"{I}{d}/{pk}.hmod" for d in ("horizon-native-mods", "horizon-mods") if os.path.exists(f"{I}{d}/{pk}.hmod")), None)
    if not p: print("not installed:", pk); continue
    new = {os.path.relpath(os.path.join(r, f), f"{A}/{pk}"): json.load(open(os.path.join(r, f))) for r, _, fs in os.walk(f"{A}/{pk}") for f in fs}
    with zipfile.ZipFile(p) as z: old = [(i, z.read(i)) for i in z.infolist() if not i.is_dir()]
    ch = 0; out = []
    for i, b in old:
        if i.filename in new:
            d = new.pop(i.filename); o = json.loads(b)
            if "/tags/" in i.filename: have = {x if isinstance(x, str) else x["id"] for x in o["values"]}; d = {**o, "values": o["values"] + [x for x in d["values"] if x["id"] not in have]}
            if d != o: b = json.dumps(d, ensure_ascii=False).encode(); ch += 1
        out.append((i.filename, b))
    out += [(n, json.dumps(d, ensure_ascii=False).encode()) for n, d in new.items()]; ch += len(new)
    if ch:
        t = p + ".tmp"
        with zipfile.ZipFile(t, "w", zipfile.ZIP_DEFLATED) as z:
            for n, b in out: z.writestr(zipfile.ZipInfo(n), b, zipfile.ZIP_DEFLATED)
        os.replace(t, p); tot += ch; print("sky overlay:", pk, ch)
print("sky overlay:", tot, "files put in")
