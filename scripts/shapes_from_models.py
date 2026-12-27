#!/usr/bin/env python3
"""shapes_from_models.py <mod folder>... [--apply]: blocks that look thinner than a cube but are walked on and lit as a full one (template of a full
block, no `shapes`): writes the model's own boxes as `shapes` and "occludes": false. Only where the shape does not turn with the state (one model, or a
model that looks the same from all sides); the others are listed as TURNS and need shapes per state by hand. A block whose model reaches all six sides is left alone. Assumed: a smaller one has its model's shape in the original."""
import json, pathlib, sys
FULL = {"minecraft:" + x for x in "stone iron_block oak_planks cobblestone deepslate obsidian gold_block diamond_block copper_block smooth_stone bricks glass netherite_block oak_log dirt white_wool".split()}
def load(p): return json.loads(p.read_text(encoding="utf-8-sig"), strict=False)
def boxes(root, ns, mid, depth=0):
    n, p = mid.split(":") if ":" in mid else ("minecraft", mid); f = root / "assets" / n / "models" / (p + ".json")
    if depth > 8 or not f.exists(): return None
    d = load(f)
    if d.get("elements"): return [tuple(min(max(v, 0), 16) for v in (*[min(a, b) for a, b in zip(e["from"], e["to"])], *[max(a, b) for a, b in zip(e["from"], e["to"])])) for e in d["elements"] if not (e.get("rotation") or {}).get("angle")] or None
    return boxes(root, ns, d["parent"], depth + 1) if d.get("parent") else None
def turn(b, k): 
    for _ in range(k % 4): b = [(16 - z1, y0, x0, 16 - z0, y1, x1) for x0, y0, z0, x1, y1, z1 in b]
    return b
def solid(b):  # drop boxes inside others and flat ones
    b = [x for x in dict.fromkeys(b) if all(x[i + 3] - x[i] > 0.01 for i in range(3))]
    return sorted(x for x in b if not any(y != x and all(y[i] <= x[i] and y[i + 3] >= x[i + 3] for i in range(3)) for y in b))
go = "--apply" in sys.argv; tot = 0
for a in [x for x in sys.argv[1:] if x[0] != "-"]:
    root = pathlib.Path(a); done, turns = [], []
    for f in sorted(root.glob("data/*/horizon/block/**/*.json")):
        d = load(f); ns = f.relative_to(root).parts[1]; b = str(f.relative_to(root / "data" / ns / "horizon/block"))[:-5]; bs = root / "assets" / ns / "blockstates" / (b + ".json")
        if d.get("shapes") or d.get("shapes_from_block_entity") or d.get("template") not in FULL or not bs.exists(): continue
        s = load(bs); vs = [v[0] if isinstance(v, list) else v for v in (s.get("variants") or {}).values()]
        if not vs: continue
        sh = []
        for v in vs:
            m = boxes(root, ns, v["model"])
            if m is None or v.get("x"): sh = None; break
            sh.append(solid(turn(m, int(v.get("y", 0)) // 90)))
        if not sh or not sh[0]: continue
        lo = lambda x: tuple(min(q[i] for q in x) for i in range(3)) + tuple(max(q[i] for q in x) for i in range(3, 6))
        if all(lo(x) == (0, 0, 0, 16, 16, 16) for x in sh): continue  # reaches all six sides: the original is mostly a full cube there
        if any(x != sh[0] for x in sh): turns.append(b); continue
        x = sh[0] if len(sh[0]) <= 12 else [lo(sh[0])]
        if x == [(0, 0, 0, 16, 16, 16)]: continue
        d["shapes"] = {"default": [[round(v / 16, 5) for v in q] for q in x]}; d.setdefault("properties", {})["occludes"] = False; done.append(b)
        if go: f.write_text(json.dumps(d, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    tot += len(done)
    if done or turns: print(f"{root.name}: {len(done)} {'written' if go else 'to write'}: {' '.join(done[:12])}" + (f" | TURNS {len(turns)}: {' '.join(turns[:10])}" if turns else ""))
print(tot, "blocks")
