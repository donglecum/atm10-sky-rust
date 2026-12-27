#!/usr/bin/env python3
"""check_gui.py <mod folder>...: menu pictures the mod's code draws ("ns:gui/...") that are not in the GUI atlas: they draw as nothing or as flat boxes.
The atlas takes textures/gui/sprites/** by itself; everything else has to be listed in assets/minecraft/atlases/gui.json (single: resource; directory: source+prefix)."""
import json, pathlib, re, sys
tot = 0
for m in map(pathlib.Path, sys.argv[1:]):
    if not (m / "horizon-mod.toml").exists() or not (m / "src").exists(): continue
    have, dirs = set(), []
    for f in m.glob("assets/*/atlases/gui.json"):
        try: src = json.loads(f.read_text())["sources"]
        except Exception: continue
        for s in src:
            t = s.get("type", "").split(":")[-1]
            if t == "single": have.add(s.get("sprite") or s["resource"]); have.add(s["resource"])
            elif t == "directory": dirs.append((s["source"], s["prefix"]))
    for f in m.glob("assets/*/textures/gui/sprites/**/*.png"):
        ns = f.relative_to(m).parts[1]; have.add(f"{ns}:{f.relative_to(m / 'assets' / ns / 'textures/gui/sprites').with_suffix('').as_posix()}")
    for src, pre in dirs:
        for f in m.glob(f"assets/*/textures/{src}/**/*.png"):
            ns = f.relative_to(m).parts[1]; have.add(f"{ns}:{pre}{f.relative_to(m / 'assets' / ns / 'textures' / src).with_suffix('').as_posix()}")
    code = "\n".join(p.read_text(encoding="utf-8", errors="replace") for p in m.glob("src/**/*.rs")); pics = {}
    for f in m.glob("assets/*/textures/**/*.png"):
        ns = f.relative_to(m).parts[1]; pics[f"{ns}:{f.relative_to(m / 'assets' / ns / 'textures').with_suffix('').as_posix()}"] = 1
    miss = sorted(i for i in set(re.findall(r'"([a-z0-9_]+:(?:gui|screens?|container)[a-z0-9_/.-]*)"', code)) if i in pics and i not in have)
    fm = sorted(set(re.findall(r'"([a-z0-9_]+:gui/[a-z0-9_/]*\{[^"]*)"', code)))
    if miss or (fm and not dirs and len(have) < 5): tot += 1; print(f"{m.name}: {len(miss)} pictures drawn but not in the atlas {miss[:3]} {'; built names ' + str(fm[:2]) if fm else ''}")
print(tot, "mods")
