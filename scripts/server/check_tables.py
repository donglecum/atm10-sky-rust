#!/usr/bin/env python3
"""check_tables.py <instance>: faults in drop tables with which the game opens no world (one is enough). Exit code 1 when there are any.

The LAST package that has a table is not known here, so every copy is checked: tag entries without "items", time checks without "clock",
old spellings, names of tables that nobody has. Of a borrowed archive only what its packages `take` counts: the game loads no more."""
import collections, glob, io, json, os, re, sys, tomllib, zipfile
I = sys.argv[1]; V = os.path.expanduser("~/.local/share/horizon-launcher/minecraft/versions/26.4.1/26.4.1.jar"); rx = re.compile(r"data/([^/]+)/loot_table/(.+)\.json$"); have, refs, bad = set(), {}, []
def look(v, at):
    if isinstance(v, list): [look(x, at) for x in v]; return
    if not isinstance(v, dict): return
    t = v.get("type"); k = str(t).split(":")[-1]
    if t == "minecraft:tag" and "items" not in v: bad.append((at, "tag entry without items"))
    if k == "time_check" and "clock" not in v: bad.append((at, "time check without clock"))
    if k == "loot_table" and "entries" not in v and isinstance(v.get("value"), str): refs.setdefault(v["value"], at)
    if "functions" in v and "entries" in v or "conditions" in v and "rolls" in v: bad.append((at, "old spelling"))
    [look(x, at) for x in v.values()]
def read(z, f, take=None):
    for n in z.namelist():
        if take is not None and not any(n == t or n.startswith(t.rstrip("/") + "/") for t in take): continue
        if m := rx.match(n):
            have.add(f"{m[1]}:{m[2]}")
            if f != "vanilla" and (b := z.read(n)).strip():
                try: d = json.loads(b)
                except ValueError as e: bad.append((f + " " + n, f"not JSON: {e}")); continue
                if not d.get("neoforge:conditions"): look(d, f + " " + n)
        elif n.endswith("own_files.zip"): read(zipfile.ZipFile(io.BytesIO(z.read(n))), f)
read(zipfile.ZipFile(V), "vanilla")
takes = {}  # archive -> the folders taken from it; None: all of it
for f in sorted(glob.glob(I + "/horizon-mods/*.hmod") + glob.glob(I + "/horizon-native-mods/*.hmod")):
    z = zipfile.ZipFile(f); read(z, os.path.basename(f)[:40])
    for j in tomllib.loads(z.read("horizon-mod.toml").decode()).get("jar", []) if "horizon-mod.toml" in z.namelist() else []:
        old = takes.get(j["sha512"], []); takes[j["sha512"]] = None if old is None or not j.get("take") else old + j["take"]
for f in sorted(glob.glob(I + "/jars/*.jar")): read(zipfile.ZipFile(f), os.path.basename(f)[:40], takes.get(os.path.basename(f)[:-4]))
bad += [(at, "names a table nobody has: " + r) for r, at in refs.items() if r not in have]
print(f"drop tables: {len(have)}, faults {len(bad)}"); [print("  ", *x) for x in bad[:40]]; sys.exit(bool(bad))
