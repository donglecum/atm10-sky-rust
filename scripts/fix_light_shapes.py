#!/usr/bin/env python3
"""fix_light_shapes.py [--apply]: blocks named in ~/horizon/work/light-shapes.json (made by occlusion-count.py) get `"occludes": false`.
Why: every distinct partial face of a light-blocking block is compared with every other one at each start (2,086 faces = 170 s).
In the Java game such a block does not block light by its shape either unless it asks for it."""
import glob, json, os, re, sys, zipfile
H = os.path.expanduser("~"); L = set(json.load(open(H + "/horizon/work/light-shapes.json"))); A = "--apply" in sys.argv; tot = 0
for p in glob.glob(H + "/.local/share/horizon/instances/atm10-next/horizon-*mods/*.hmod") + glob.glob(H + "/horizon/pending/*.hmod"):
    with zipfile.ZipFile(p) as z:
        N = z.namelist(); hit = [n for n in N if (m := re.match(r"data/([^/]+)/horizon/block/(.+)\.json$", n)) and f"{m[1]}:{m[2]}" in L]
        if not hit: continue
        f = [(n, z.read(n)) for n in N if not n.endswith("/")]
    c = 0
    for i, (n, b) in enumerate(f):
        if n in hit:
            d = json.loads(b); q = d.setdefault("properties", {})
            if q.get("occludes") is not False:
                q["occludes"] = False; c += 1; f[i] = (n, json.dumps(d, indent=2).encode())
                for s in ("", "_upstream/"):
                    o = f"{H}/hzn/{s}{os.path.basename(p)[:-5]}/{n}"
                    if A and os.path.exists(o): open(o, "wb").write(f[i][1] + b"\n")
    tot += c
    if c: print(os.path.basename(p), c)
    if c and A:
        with zipfile.ZipFile(p + ".t", "w", zipfile.ZIP_DEFLATED) as z:
            for n, b in f: z.writestr(zipfile.ZipInfo(n), b, zipfile.ZIP_DEFLATED)
        os.replace(p + ".t", p)
print(tot, "blocks", "changed" if A else "to change")
