#!/usr/bin/env python3
"""clean-extra.py <hmod...>: drop files the launcher does not know from native packages ("unexpected package path" stops the build)."""
import pathlib, sys, zipfile
n = 0
for f in map(pathlib.Path, sys.argv[1:]):
    with zipfile.ZipFile(f) as z:
        names = [i for i in z.namelist() if not i.endswith("/")]
        # only build leftovers and test files; licences, notices and readmes always stay
        bad = [i for i in names if i.split('/')[0] in ('tests', 'examples', 'benches') or ('/' not in i and i.endswith(('.log', '.sh', '.bak', '.orig'))) or (i.startswith('src/') and i.endswith(('.json', 'Cargo.lock')))]
        if not bad: continue
        t = f.with_suffix(".t")
        with zipfile.ZipFile(t, "w", zipfile.ZIP_DEFLATED) as o:
            for i in names:
                if i not in bad: o.writestr(zipfile.ZipInfo(i), z.read(i), zipfile.ZIP_DEFLATED)
    t.replace(f); n += 1; print(f.stem, bad[:4])
print(n, "packages cleaned")
