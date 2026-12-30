#!/usr/bin/env python3
"""loot_format.py <packages...>: loot tables and loot modifiers that still use the 1.21.1 fields ("conditions" and "functions" lists, "function") the 26.x game does not read, per package"""
import collections, json, sys, zipfile
def old(x):
    if isinstance(x, dict):
        for k, v in x.items():
            if k in ("conditions", "functions") and isinstance(v, list) or k == "function" and isinstance(v, str): yield k
            yield from old(v)
    elif isinstance(x, list):
        for v in x: yield from old(v)
total = 0
for p in sys.argv[1:]:
    if not zipfile.is_zipfile(p): continue
    z = zipfile.ZipFile(p); n = collections.Counter(); ex = {}; new = 0
    for f in z.namelist():
        q = f.split("/")
        if len(q) > 3 and q[0] == "data" and q[2] in ("loot_table", "loot_modifiers") and f.endswith(".json"):
            try: d = json.loads(z.read(f))
            except ValueError: print("BROKEN JSON", p, f); continue
            k = tuple(sorted(set(old(d))))
            if k: n[q[2], k] += 1; ex.setdefault((q[2], k), f)
            else: new += 1
    for k, c in n.items(): total += c; print(p.split("/")[-1], c, *k, "|", ex[k], f"| {new} others fine")
print(total, "with old fields")
