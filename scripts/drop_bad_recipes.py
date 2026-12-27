#!/usr/bin/env python3
"""drop_bad_recipes.py [--apply]: remove recipes the newest complete start log calls invalid because of an item the pack does not
have ("invalid recipe skipped: recipe FILE ..: unknown item X"). They never worked; this keeps the log readable for real mistakes."""
import collections, glob, os, re, sys, zipfile
H = os.path.expanduser("~"); A = "--apply" in sys.argv; bad = collections.defaultdict(dict)
logs = sorted(glob.glob(H + "/.local/share/horizon-launcher/run-records/*/stderr.log"), key=os.path.getmtime, reverse=True)
log = next(t for l in logs if "resources loaded in" in (t := open(l, errors="replace").read()))
for m in re.finditer(r"mod (\w+): invalid recipe skipped: recipe (data/\S+?\.json):? [^\n]*?unknown item (?!ae2:chest)([a-z0-9_]+:[a-z0-9_/]+)", log): bad[m[1]][m[2]] = m[3]
for mod, files in bad.items():
    for p in glob.glob(f"{H}/.local/share/horizon/instances/atm10-next/horizon-*mods/{mod}.hmod"):
        with zipfile.ZipFile(p) as z: f = [(n, z.read(n)) for n in z.namelist() if not n.endswith("/")]
        k = [(n, b) for n, b in f if n not in files]
        print(mod, len(f) - len(k), "recipes for missing items:", *sorted(set(files.values()))[:12])
        if A and len(k) < len(f):
            with zipfile.ZipFile(p + ".t", "w", zipfile.ZIP_DEFLATED) as z:
                for n, b in k: z.writestr(zipfile.ZipInfo(n), b, zipfile.ZIP_DEFLATED)
            os.replace(p + ".t", p)
