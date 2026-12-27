#!/usr/bin/env python3
"""check_holes.py [regex]: blocks of atm10-next whose model does not cover the whole bottom of the cell although the block counts as a full opaque cube:
the floor under them is not drawn and one looks into the depth. Remedy: `"properties": {"occludes": false}` in data/<ns>/horizon/block/<id>.json (and the original's `shapes`).
The original has a few such blocks too (Clibano parts): compare tracker/ours/sheets before changing. Lists `mod: ids`."""
import collections, json, pathlib, re, sys, zipfile
H = pathlib.Path.home(); T = H / ".local/share/horizon/instances/atm10-next"
W = re.compile(sys.argv[1]) if len(sys.argv) > 1 else None
F = {}
for p in [*T.glob("horizon-*mods/*.hmod"), *(H / "horizon/pending").glob("*.hmod")]:
    z = zipfile.ZipFile(p)
    for n in z.namelist():
        if re.search(r"assets/[^/]+/(models/block|blockstates)/.*\.json$|data/[^/]+/horizon/block/.*\.json$", n): F[n] = (z.read(n), p.stem)  # read now: helpers replace packages
van = sorted((H / ".local/share/horizon-launcher/versions").glob("*/.local/**/client*.jar"))[:1] or sorted((H / ".local/share/horizon").glob("versions/*/*.jar"))[:1]
if van:
    z = zipfile.ZipFile(van[0])
    for n in z.namelist():
        if re.match(r"assets/minecraft/(models|blockstates)/.*\.json$", n): F.setdefault(n, (z.read(n), "minecraft"))
def load(n):
    e = F.get(n)
    if not e: return None
    try: return json.loads(e[0], strict=False)
    except ValueError: return None
def elements(m, k=0):
    ns, p = m.split(":", 1) if ":" in m else ("minecraft", m)
    if ns == "minecraft" and p in ("block/block", "block/cube", "block/cube_all"): return "cube" if p != "block/block" else None
    d = load(f"assets/{ns}/models/{p}.json")
    if d is None or k > 12: return "?"
    if d.get("elements"): return d["elements"]
    if any(x in d for x in ("loader", "children", "model")): return "?"
    return elements(d["parent"], k + 1) if d.get("parent") else None
def covers(el):  # do the down faces at y=0 cover the whole cell? 16x16 raster
    if el == "cube": return True
    g = set()
    for e in el or []:
        a, b = e["from"], e["to"]
        if min(a[1], b[1]) > 0.01 or e.get("rotation", {}).get("angle") or "down" not in e.get("faces", {}): continue
        g |= {(x, z) for x in range(16) for z in range(16) if min(a[0], b[0]) <= x + .01 and x + .99 <= max(a[0], b[0]) and min(a[2], b[2]) <= z + .01 and z + .99 <= max(a[2], b[2])}
    return len(g) == 256
FULL = re.compile(r"minecraft:(.*_block|stone|furnace|blast_furnace|smoker|dispenser|dropper|observer|crafting_table|.*_planks|.*_ore|deepslate|cobblestone|bookshelf|barrel|obsidian|dirt|sand|gravel|.*_bricks?|.*_log|jukebox|note_block|loom|smithing_table|cartography_table|fletching_table|beehive|terracotta|.*_terracotta|.*_concrete|netherrack|end_stone|bedrock|glowstone|command_block|crafter)$")
out = collections.defaultdict(list)
for n, (_, mod) in sorted(F.items()):
    m = re.match(r"data/([^/]+)/horizon/block/(.+)\.json$", n)
    if not m or (W and not W.search(f"{m[1]}:{m[2]}")): continue
    d = load(n) or {}
    if (d.get("properties") or {}).get("occludes") is False or d.get("shapes") or d.get("shape") or d.get("render_shape") in ("invisible", "none") or not FULL.match(d.get("template") or ""): continue
    s = load(f"assets/{m[1]}/blockstates/{m[2]}.json")
    if not s or "variants" not in s: continue
    ms = {v["model"] for x in s["variants"].values() for v in (x if isinstance(x, list) else [x]) if v.get("model")}
    el = [elements(x) for x in ms]
    if el and all(e not in ("?", None) and not covers(e) for e in el): out[mod].append(f"{m[1]}:{m[2]}")
for k, v in sorted(out.items()): print(f"{k} ({len(v)}): {' '.join(v)}")
print(sum(map(len, out.values())), "blocks in", len(out), "mods")
