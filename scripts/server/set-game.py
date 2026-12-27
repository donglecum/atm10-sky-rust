#!/usr/bin/env python3
"""set-game.py <folder of .hmod> <game version> : set `game` in the [native] table of every package made for our pin (fe2aeab).
Packages made for another Horizon build keep the game version of that build: the launcher checks that the two belong together."""
import pathlib, re, sys, zipfile
n = 0
for p in sorted(pathlib.Path(sys.argv[1]).glob("*.hmod")):
    with zipfile.ZipFile(p) as z: files = [(i, z.read(i)) for i in z.namelist() if not i.endswith("/")]
    m = dict(files)["horizon-mod.toml"].decode()
    if not re.search(r'(?m)^horizon\s*=\s*"fe2aeab', m): continue
    new = re.sub(r'(?m)^(\[native\]\n(?:.*\n)*?)game\s*=\s*"[^"]*"', rf'\1game = "{sys.argv[2]}"', m.replace("\r\n", "\n"), count=1)
    if new == m: continue
    with zipfile.ZipFile(p.with_suffix(".tmp"), "w", zipfile.ZIP_DEFLATED) as z:
        for i, b in files: z.writestr(zipfile.ZipInfo(i), new.encode() if i == "horizon-mod.toml" else b, zipfile.ZIP_DEFLATED)
    p.with_suffix(".tmp").replace(p); n += 1
print(n, "packages now for", sys.argv[2])
