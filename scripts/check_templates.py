#!/usr/bin/env python3
"""check_templates.py [--fix] <hmod...>: block and entity templates that are not vanilla ids stop the whole game ("template X is not a block").
--fix replaces the known wrong ones (a wall, stairs... of a material vanilla has none of) by the nearest real one."""
import json, pathlib, re, sys, zipfile
R = sorted((pathlib.Path.home() / ".local/share/horizon-launcher/versions").glob("nightly-*4d72ee1/.local/horizon-client/26.4.1"))[-1]
van = {p.stem for p in (R / "assets/minecraft/blockstates").glob("*.json")}
near = {"stone_wall": "stone_brick_wall", "obsidian_stairs": "stone_stairs", "obsidian_slab": "stone_slab", "iron_block_stairs": "stone_stairs"}
fix = "--fix" in sys.argv; bad = 0
for f in [a for a in sys.argv[1:] if a.endswith(".hmod")]:
    ch = {}
    with zipfile.ZipFile(f) as z:
        for n in z.namelist():
            if not re.fullmatch(r"data/[^/]+/horizon/block/.+\.json", n): continue
            d = json.loads(z.read(n)); t = d.get("template")
            if isinstance(t, str) and t.startswith("minecraft:") and t[10:] not in van:
                bad += 1; g = near.get(t[10:]); print(pathlib.Path(f).stem, n.split("/horizon/block/")[1], t, "->", g)
                if g: d["template"] = "minecraft:" + g; ch[n] = json.dumps(d, indent=2).encode()
        if fix and ch:
            t2 = pathlib.Path(f).with_suffix(".tmp")
            with zipfile.ZipFile(t2, "w", zipfile.ZIP_DEFLATED) as o:
                for i in z.namelist():
                    if not i.endswith("/"): o.writestr(zipfile.ZipInfo(i), ch.get(i, z.read(i)), zipfile.ZIP_DEFLATED)
            t2.replace(f)
print(len(van), "vanilla blocks known;", bad, "wrong templates")
