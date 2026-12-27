#!/usr/bin/env python3
"""fix_providers.py [--apply] <package.hmod>...: in world generation a text as state provider names a registered provider (minecraft:soil_beneath_tree), a block is {"id": ...}.
A block given as text ("unknown state provider X") keeps the whole dimension shut."""
import json, os, pathlib, re, sys, zipfile
A = "--apply" in sys.argv; H = pathlib.Path.home(); known = set(); tot = 0
def reg(z):
    for n in z.namelist():
        if m := re.match(r"data/([^/]+)/worldgen/(?:block_)?state_provider/(.+)\.json$", n): known.add(f"{m[1]}:{m[2]}")
reg(zipfile.ZipFile(H / ".local/share/horizon-launcher/minecraft/versions/26.4.1/26.4.1.jar"))
P = [p for p in sys.argv[1:] if not p.startswith("--")]
for p in {*P, *map(str, (H / ".local/share/horizon/instances/atm10-next").glob("horizon-*mods/*.hmod"))}: reg(zipfile.ZipFile(p))
def walk(o):
    n = 0
    if isinstance(o, dict):
        for k, v in o.items():
            if isinstance(v, str) and (k.endswith("provider") or k == "to_place") and ":" in v and not v.startswith("#") and v not in known: o[k] = {"id": v}; n += 1
            else: n += walk(v)
    elif isinstance(o, list): n += sum(map(walk, o))
    return n
for p in P:
    with zipfile.ZipFile(p) as z: files = [(n, z.read(n)) for n in z.namelist() if not n.endswith("/")]
    out, c = [], 0
    for n, b in files:
        if re.match(r"data/[^/]+/worldgen/(configured_|placed_)?feature/.+\.json$", n):
            try: d = json.loads(b)
            except ValueError: out.append((n, b)); continue
            if k := walk(d): c += k; b = json.dumps(d, indent=1).encode()
        out.append((n, b))
    if not c: continue
    tot += c; print(f"state providers: {os.path.basename(p)[:-5]} {c}")
    if A:
        with zipfile.ZipFile(p + ".tmp", "w", zipfile.ZIP_DEFLATED) as o: [o.writestr(zipfile.ZipInfo(n), b, zipfile.ZIP_DEFLATED) for n, b in out]
        os.replace(p + ".tmp", p)
print(tot, "repaired" if A else "found")
