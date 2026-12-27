#!/usr/bin/env python3
"""collect.py <out.json>: every recipe, tag and item of the installed packages, for kube.mjs. Leaves out our own pack package (id skypack)."""
import collections, glob, json, os, sys, zipfile
H = os.path.expanduser("~"); I = H + "/.local/share/horizon/instances/atm10-next/"; rec = {}; tags = collections.defaultdict(list); items = set(); mods = []; own = {}; foreign = []
off = {l.split(":")[0][4:] for l in open(I + "horizon-mods.txt") if l.strip().endswith(":false")} if os.path.exists(I + "horizon-mods.txt") else set()
W = {os.path.basename(x): x for x in glob.glob(H + "/horizon/pending/*.hmod")}  # what waits for the next build counts already
for p in [H + "/.local/share/horizon-launcher/minecraft/versions/26.4.1/26.4.1.jar"] + [W.get(os.path.basename(x), x) for x in sorted(glob.glob(I + "horizon-*mods/*.hmod"))]:
    m = os.path.basename(p)[:-5]
    if m in off or m == "skypack": continue
    mods.append(m)
    with zipfile.ZipFile(p) as z:
        for n in z.namelist():
            q = n.split("/")
            if q[0] == "assets" and len(q) > 3 and q[2] == "items" and n.endswith(".json"): items.add(q[1] + ":" + "/".join(q[3:])[:-5]); mods.append(q[1])
            if q[0] == "data" and len(q) > 4 and q[2] == "horizon" and q[3] in ("item", "block") and n.endswith(".json"): items.add(q[1] + ":" + "/".join(q[4:])[:-5]); mods.append(q[1])
            if q[0] != "data" or len(q) < 4 or not n.endswith(".json"): continue
            try:
                if q[2] == "recipe":
                    d = json.loads(z.read(n)); k = q[1] + ":" + "/".join(q[3:])[:-5]
                    if isinstance(d, dict) and "type" in d and (q[1] == "allthemods" or "/atm10_" in k): foreign.append(k)  # ATM10's own pack recipes: not in this pack
                    elif isinstance(d, dict) and "type" in d: rec[k] = d; own[k] = m
                elif q[2] == "tags" and q[3] in ("item", "block", "fluid"):
                    d = json.loads(z.read(n)); t = "#" + q[1] + ":" + "/".join(q[4:])[:-5]
                    if q[3] == "item" or t not in tags: tags[t] += [v if isinstance(v, str) else v["id"] for v in d.get("values", [])]
            except ValueError: pass
u = json.loads("{}"); f = H + "/horizon/work/sky/config/almostunified/unification/materials.json"
if os.path.exists(f): u = json.load(open(f))
json.dump({"recipes": rec, "tags": tags, "items": sorted(items), "mods": sorted(set(mods)), "owner": own, "foreign": foreign, "unify": u.get("mod_priorities", ["alltheores", "minecraft"])}, open(sys.argv[1], "w")); print(len(rec), "recipes", len(tags), "tags", len(items), "items", len(set(mods)), "mods")
