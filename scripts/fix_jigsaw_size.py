#!/usr/bin/env python3
"""fix_jigsaw_size.py [--apply] <hmod or mod folder>...: a jigsaw structure with `size: 0` (only its start piece) never generates in Horizon
("Failed to place structure"), and a search for it goes on for minutes. Size 1 gives the same building."""
import json, pathlib, re, sys, zipfile
A = "--apply" in sys.argv; W = re.compile(r"data/[^/]+/worldgen/structure/.+\.json$"); n = 0
def new(b):
    d = json.loads(b)
    if "jigsaw" in str(d.get("type")) and d.get("size") == 0: d["size"] = 1; return json.dumps(d, indent=2).encode() + b"\n"
for a in [x for x in sys.argv[1:] if x != "--apply"]:
    p = pathlib.Path(a); hit = []
    if p.is_dir():
        for f in p.glob("data/*/worldgen/structure/**/*.json"):
            if c := new(f.read_bytes()): hit.append(f.stem); A and f.write_bytes(c)
    else:
        with zipfile.ZipFile(p) as z: files = {i: z.read(i) for i in z.namelist() if not i.endswith("/")}
        for i, b in files.items():
            if W.match(i) and (c := new(b)): files[i] = c; hit.append(i.split("/")[-1])
        if hit and A:
            t = p.with_suffix(".t")
            with zipfile.ZipFile(t, "w", zipfile.ZIP_DEFLATED) as o:
                for i, b in files.items(): o.writestr(zipfile.ZipInfo(i), b, zipfile.ZIP_DEFLATED)
            t.replace(p)
    if hit: n += len(hit); print(p.stem, len(hit), hit[:12])
print(n, "structures of size 0", "fixed" if A else "")
