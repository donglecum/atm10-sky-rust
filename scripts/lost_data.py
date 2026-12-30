#!/usr/bin/env python3
"""lost_data.py <full instance> <final instance>: drop tables, recipes and tags of the packages that are nowhere in the final pack (packages, jars). The final pack must not lose a block's own drops."""
import collections, glob, os, sys, zipfile
full, final = sys.argv[1:3]; have = set(); lost = collections.defaultdict(list)
for p in glob.glob(final + "/horizon-*mods/*.hmod") + glob.glob(final + "/jars/*"):
    if zipfile.is_zipfile(p): have |= set(zipfile.ZipFile(p).namelist())
for p in sorted(glob.glob(final + "/horizon-*mods/*.hmod")):
    for d in ("horizon-native-mods", "horizon-mods"):
        f = f"{full}/{d}/{os.path.basename(p)}"
        if os.path.exists(f):
            for n in zipfile.ZipFile(f).namelist():
                q = n.split("/")
                if len(q) > 3 and q[0] == "data" and q[2] in ("loot_table", "recipe", "tags") and n.endswith(".json") and n not in have: lost[q[2], os.path.basename(p)[:-5]].append(n)
for (k, m), v in sorted(lost.items(), key=lambda x: (x[0][0], -len(x[1]))): print(k, m, len(v), v[0])
print(sum(map(len, lost.values())), "files lost")
