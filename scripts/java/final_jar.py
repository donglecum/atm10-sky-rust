#!/usr/bin/env python3
"""final_jar.py <final folder> <out.jar>: the lists of zz_final.js as one data jar (recipes, loot tables, tags), so that the comparison and repair scripts read the original's FINAL data like a mod's jar"""
import collections, glob, json, os, sys, zipfile
src, out = sys.argv[1:3]; n = collections.Counter(); types = collections.Counter()
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    for kind, folder in (("recipes", "recipe"), ("loot", "loot_table")):
        for f in sorted(glob.glob(f"{src}/{kind}_[0-9]*.json")):
            for i, d in json.load(open(f, encoding="utf-8")).items():
                ns, p = i.split(":", 1); z.writestr(f"data/{ns}/{folder}/{p}.json", json.dumps(d)); n[kind] += 1
                if kind == "recipes": types[d.get("type")] += 1
    for kind, tags in json.load(open(f"{src}/tags.json", encoding="utf-8")).items():
        for t, l in tags.items(): ns, p = t.split(":", 1); z.writestr(f"data/{ns}/tags/{kind}/{p}.json", json.dumps({"replace": True, "values": l})); n["tags " + kind] += 1
print(dict(n), len(types), "recipe types"); print(types.most_common(25))
for k in ("recipes", "loot"):
    b = json.load(open(f"{src}/{k}_bad.json", encoding="utf-8")); print(k, "not writable", len(b), collections.Counter(v[:90] for v in b.values()).most_common(8))
