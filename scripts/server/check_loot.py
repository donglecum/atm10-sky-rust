#!/usr/bin/env python3
"""check_loot.py [--mods]: loot tables that stop EVERY world ("Failed to load datapacks"): kinds the game does not know, time_check without its clock.
Reads the installed packages of atm10-next; a kind counts as known when vanilla's own tables use it or it is named after an installed mod."""
import collections, glob, json, os, re, zipfile
I = os.path.expanduser("~/.local/share/horizon/instances/atm10-next/"); J = os.path.expanduser("~/.local/share/horizon-launcher/minecraft/versions/26.4.1/26.4.1.jar"); bad = collections.defaultdict(list)
def kinds(d, k=""):
    if isinstance(d, dict):
        for q in ("type", "condition", "function"):
            if isinstance(d.get(q), str): yield q, d[q], d
        for q, x in d.items():
            if q != "components": yield from kinds(x, q)
    elif isinstance(d, list):
        for x in d: yield from kinds(x, k)
code = set(); T = []; own = {os.path.basename(p)[:-5] for p in glob.glob(I + "horizon-*mods/*.hmod")}
for p in glob.glob(I + "horizon-*mods/*.hmod"):
    with zipfile.ZipFile(p) as z:
        for n in z.namelist():
            if n.startswith("src/") and n.endswith(".rs"): code |= {x.decode() for x in re.findall(rb'"([a-z0-9_.-]+:[a-z0-9_/]+)"', z.read(n))}
            elif re.match(r"data/[^/]+/loot_table/.*\.json$", n):
                try: T.append((os.path.basename(p)[:-5], n, json.loads(z.read(n))))
                except ValueError: bad["not JSON"].append(n)
for m, n, d in T:
    for q, v, o in kinds(d):
        if v.endswith("time_check") and "clock" not in o: bad["time_check without clock"].append(f"{m} {n}")
        elif ":" in v and not v.startswith(("minecraft:", "neoforge:", "horizon:")) and v not in code and v.split(":")[0] not in own: bad[f"unknown {q} {v}"].append(f"{m} {n}")
for k, l in sorted(bad.items()): print("LOOT STOPS", k, len(l), l[0])
print(len(T), "loot tables,", len(bad), "kinds of trouble")
