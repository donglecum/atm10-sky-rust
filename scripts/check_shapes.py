#!/usr/bin/env python3
"""check_shapes.py <mod folder>... [--fix]: a block's `shapes`/`collision_shapes` by a property the block has not stops the game ("state lacks property X").
--fix: shapes by `facing` of a block that has `logic_facing` (RFTools' slabs) are made again per logic_facing; anything else is only listed."""
import json, pathlib, sys
REP = pathlib.Path.home() / ".local/share/horizon-launcher/versions/nightly-2026-12-23-fe2aeab/.local/datagen/out/reports/blocks.json"
VAN = {k: v.get("properties", {}) for k, v in json.loads(REP.read_text()).items()} if REP.exists() else {}
fix = "--fix" in sys.argv; n = 0
def values(d, p):
    v = (d.get("state_properties") or {}).get(p)
    if v is not None: return list(map(str, v.get("values") or (["false", "true"] if v.get("type") in ("boolean", "bool") else [*range(v.get("min", 0), v.get("max", 15) + 1)])))
    return VAN.get(d.get("template") or "", {}).get(p)
for m in sys.argv[1:]:
    if m.startswith("--"): continue
    for f in sorted(pathlib.Path(m).glob("data/*/horizon/block/**/*.json")):
        try: d = json.loads(f.read_text())
        except ValueError: print(f, "is no JSON"); n += 1; continue
        if not isinstance(d, dict): continue
        ch = False
        for k in ("shapes", "collision_shapes", "visual_shapes", "interaction_shapes"):
            s = d.get(k)
            if not isinstance(s, dict) or "property" not in s: continue
            p = s["property"]; have = values(d, p)
            if have is not None:
                miss = [v for v in s.get("values", {}) if v not in have]; lack = [v for v in have if v not in s.get("values", {})]
                if miss: print(f"{f}: {k} by {p} names {miss[:4]}, which it does not have"); n += 1
                elif lack and "default" not in s: print(f"{f}: {k} by {p} says nothing for {lack[:4]}"); n += 1
                continue
            lf = values(d, "logic_facing")
            if fix and p == "facing" and lf:
                box = next(iter(s["values"].values()))[0]; t = min(box[3 + i] - box[i] for i in range(3))
                side = {"down": [0, 0, 0, 1, t, 1], "up": [0, 1 - t, 0, 1, 1, 1], "north": [0, 0, 0, 1, 1, t], "south": [0, 0, 1 - t, 1, 1, 1], "west": [0, 0, 0, t, 1, 1], "east": [1 - t, 0, 0, 1, 1, 1]}
                d[k] = {"property": "logic_facing", "values": {v: [side[v.split("_")[0]]] for v in lf}}; ch = True; print(f"{f}: {k} made per logic_facing"); continue
            print(f"{f}: {k} by {p}, which the block does not have"); n += 1
        if ch: f.write_text(json.dumps(d, indent=2) + "\n")
sys.exit(1 if n else 0)
