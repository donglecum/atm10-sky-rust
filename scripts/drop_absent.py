#!/usr/bin/env python3
"""drop_absent.py [--apply]: loot entries that name an item of a mod the pack does not have stop the world. Remove those entries from
all installed atm10-next packages (tables left without entries go away whole). NeoForge skipped them through load conditions."""
import glob, json, os, re, sys, zipfile
H = os.path.expanduser("~"); T = H + "/.local/share/horizon/instances/atm10-next/"; A = "--apply" in sys.argv
OFF = {l.split(":")[0][4:] for l in open(T + "horizon-mods.txt") if l.strip().endswith(":false")}
P = [p for p in glob.glob(T + "horizon-*mods/*.hmod") if os.path.basename(p)[:-5] not in OFF]; NS = {"minecraft"}
for p in P:
    with zipfile.ZipFile(p) as z: NS |= {m[1] for n in z.namelist() if (m := re.match(r"data/([^/]+)/horizon/(?:item|block|[a-z_]*item[a-z_]*|fluid)/", n))}
# the item list the game itself built at the last start, plus what newly added packages declare
KNOWN = set(); age = 0
for f in sorted(glob.glob(T + ".horizon-cache/mod-content/*/items.json"), key=os.path.getmtime)[-1:]:
    age = os.path.getmtime(f); d = json.load(open(f)); rows = d.get("items", d) if isinstance(d, dict) else d
    KNOWN = {k if isinstance(k, str) else k.get("id") for k in rows}
for p in P:
    with zipfile.ZipFile(p) as z: KNOWN |= {f"{m[1]}:{m[2]}" for n in z.namelist() if (m := re.match(r"data/([^/]+)/horizon/[a-z_]+/(.+)\.json$", n)) and (os.path.getmtime(p) > age or "/horizon/block/" not in n)}  # a block may have no item: the game's list knows
print(len(KNOWN), "known items")
def gone(e):
    r = e.get("name") if isinstance(e.get("name"), str) and str(e.get("type", "")).split(":")[-1] == "item" else None
    return r and ":" in r and (r.split(":")[0] not in NS or (len(KNOWN) > 20000 and r not in KNOWN))
def clean(o):
    c = 0
    if isinstance(o, dict):
        for k in ("entries", "children"):
            if isinstance(o.get(k), list):
                n = [e for e in o[k] if not (isinstance(e, dict) and gone(e))]; c += len(o[k]) - len(n); o[k] = n
                for e in n: c += clean(e)
        if isinstance(o.get("pools"), list):
            for q in o["pools"]: c += clean(q)
            if c: o["pools"] = [q for q in o["pools"] if q.get("entries")]
    return c
for p in P:
    with zipfile.ZipFile(p) as z:
        if not any("/loot_table/" in n for n in z.namelist()): continue
        f = [(n, z.read(n)) for n in z.namelist() if not n.endswith("/")]
    out = []; ch = dead = 0
    for n, b in f:
        if "/loot_table/" in n and n.endswith(".json"):
            try: d = json.loads(b)
            except ValueError: d = None
            if d is not None and (k := clean(d)):
                ch += k
                if not d.get("pools"): dead += 1; continue
                b = json.dumps(d, indent=2).encode() + b"\n"
        out.append((n, b))
    if ch:
        print(os.path.basename(p), ch, "entries of absent mods,", dead, "empty tables removed")
        if A:
            with zipfile.ZipFile(p + ".t", "w", zipfile.ZIP_DEFLATED) as z:
                for n, b in out: z.writestr(zipfile.ZipInfo(n), b, zipfile.ZIP_DEFLATED)
            os.replace(p + ".t", p)
