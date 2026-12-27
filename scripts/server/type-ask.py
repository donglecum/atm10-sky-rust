#!/usr/bin/env python3
"""type-ask.py: asks the RUNNING game for up to 4 recipes of every recipe type in our packages. A type none of whose recipes it knows was never
registered (`registrar.register_recipe_type`): its machine finds no recipe, with all unit tests green (excessive_utilities 2026-12-26)."""
import collections, glob, json, os, subprocess, zipfile
HZ = os.path.expanduser("~/horizon/bin/hz"); env = dict(os.environ, HZ_PIN="4d72ee1"); I = os.path.expanduser("~/.local/share/horizon/instances/atm10-next/"); T = collections.defaultdict(list); gone = set()
for p in glob.glob(I + "horizon-*mods/*.hmod"):
    with zipfile.ZipFile(p) as z:
        for n in z.namelist():
            q = n.split("/")
            if q[0] == "data" and len(q) > 3 and n.endswith(".json"):
                if q[2] == "recipe_filter": gone |= {f["id"] for f in json.loads(z.read(n))["filters"] if f.get("remove")}
                elif q[2] == "recipe":
                    try: d = json.loads(z.read(n))
                    except ValueError: continue
                    if isinstance(d, dict) and "type" in d and not d.get("neoforge:conditions"): T[d["type"]].append((q[1] + ":" + "/".join(q[3:])[:-5], os.path.basename(p)[:-5]))
for t, l in sorted(T.items()):
    l = [x for x in l if x[0] not in gone]; k = 0
    for i, _ in l[:4]:
        a = subprocess.run(["timeout", "20", HZ, "command", f"/recipe give @s {i}"], capture_output=True, text=True, env=env).stdout
        if '"ok":true' not in a: raise SystemExit("no answer: " + a[:200])
        k += "Can't find" not in a
        if k: break
    if l and not k: print("NOT KNOWN", t, len(l), "recipes,", ",".join(sorted({m for _, m in l}))[:80], l[0][0])
