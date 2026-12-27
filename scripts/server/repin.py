#!/usr/bin/env python3
"""repin.py <in.hmod|mod folder>... <out dir> <horizon-sha> <mixins-sha>: lock mods to another Horizon build without changing code.
Only for mods whose patched functions are byte-identical in both builds (compare sha256 in build-data's functions.json)."""
import pathlib, re, sys, zipfile
*src, out, sha, mix = sys.argv[1:]
def new(t):
    t = re.sub(r'(?m)^horizon = "[0-9a-f]{40}"', f'horizon = "{sha}"', t); return re.sub(r'(?m)^mixins = "[0-9a-f]{40}"', f'mixins = "{mix}"', t)
for s in map(pathlib.Path, src):
    if s.is_dir(): f = s / "horizon-mod.toml"; f.write_text(new(f.read_text())); print("folder", s); continue
    with zipfile.ZipFile(s) as z, zipfile.ZipFile(pathlib.Path(out) / s.name, "w", zipfile.ZIP_DEFLATED) as o:
        for i in z.infolist():
            b = z.read(i); o.writestr(zipfile.ZipInfo(i.filename), new(b.decode()).encode() if i.filename == "horizon-mod.toml" else b, zipfile.ZIP_DEFLATED)
    print("package", s.name)
