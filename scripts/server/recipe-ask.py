#!/usr/bin/env python3
"""recipe-ask.py <folder with data/<ns>/recipe> [max]: asks the RUNNING game for each recipe file whether it knows it (/recipe give); lists the refused ones by type."""
import collections, json, os, re, subprocess, sys
HZ = os.path.expanduser("~/horizon/bin/hz"); env = dict(os.environ, HZ_PIN="4d72ee1"); D = sys.argv[1] + "/data"; ids = []
for r, _, fs in os.walk(D):
    for f in fs:
        q = os.path.relpath(os.path.join(r, f), D).split("/")
        if len(q) > 2 and q[1] == "recipe" and f.endswith(".json"): ids.append((q[0] + ":" + "/".join(q[2:])[:-5], json.load(open(os.path.join(r, f)))))
ids = sorted(ids, key=lambda x: x[0])[:int(sys.argv[2]) if len(sys.argv) > 2 else None]; ok = collections.Counter(); bad = collections.defaultdict(list)
for i, d in ids:
    t = subprocess.run(["timeout", "20", HZ, "command", f"/recipe give @s {i}"], capture_output=True, text=True, env=env).stdout
    if "Can't find" in t: bad[d.get("type", "none")].append(i)
    elif '"ok":true' in t: ok[d.get("type", "none")] += 1
    else: print("NO ANSWER", i, t[:120]); break
print("known:", sum(ok.values()), dict(ok.most_common(12)))
for t, l in sorted(bad.items(), key=lambda x: -len(x[1])): print("REFUSED", len(l), "of", len(l) + ok[t], t, l[:6])
