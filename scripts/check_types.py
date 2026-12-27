#!/usr/bin/env python3
"""check_types.py <mod folder>...: a block given to two block entity types stops the game ("block X belongs to both block entity types").
Reads block_entity_type(..).blocks(..) and block_entity_type JSON; lists made at run time cannot be read (they are named with '?')."""
import json, pathlib, re, sys
bad = 0
for m in map(pathlib.Path, sys.argv[1:]):
    if not (m / "horizon-mod.toml").exists() or not (m / "src").exists(): continue
    mid = re.search(r'(?m)^id\s*=\s*"([^"]+)"', (m / "horizon-mod.toml").read_text())[1]; src = "\n".join(p.read_text(encoding="utf-8", errors="replace") for p in m.glob("src/**/*.rs")); src = re.sub(r"(?m)//.*$", "", src)
    one = {}; many = {}
    for n, v in re.findall(r'(?:const|static) (\w+): &(?:\'static )?str = "([^"]*)"', src): one.setdefault(n, v)
    for n, v in re.findall(r'(?s)(?:const|static) (\w+): (?:&(?:\'static )?)?\[&(?:\'static )?str(?:; \w+)?\] = &?\[(.*?)\];', src): many.setdefault(n, v)
    def items(t, deep=0):
        t = t.strip().lstrip("&"); out = []
        if deep > 5: return out
        if t.startswith("["): t = t[1:].rsplit("]", 1)[0]
        elif (k := re.fullmatch(r"(?:\w+::)*(\w+)", t)): return items("[" + many[k[1]] + "]", deep + 1) if k[1] in many else ["?" + k[1]] if k[1] not in one else [one[k[1]]]
        for q in t.split(","):
            q = q.strip()
            if not q: continue
            if (k := re.fullmatch(r'"([^"]*)"', q)): out.append(k[1])
            elif (k := re.fullmatch(r"&?(?:\w+::)*(\w+)", q)) and k[1] in one: out.append(one[k[1]])
            else: out.append("?" + q[:30])
        return out
    own = {}
    for t, b in re.findall(r'(?s)block_entity_type\(\s*([^()]*?)\s*\)\s*\.blocks\(\s*((?:&\s*)?\[.*?\]|[^()]*?)\s*,?\s*\)', src):
        for i in items(b):
            if i.startswith("?"): continue
            i = i if ":" in i else f"{mid}:{i}"; own.setdefault(i, set()).add(items(t)[0] if items(t) else t)
    have = {f"{f.relative_to(m).parts[1]}:{f.relative_to(m / 'data' / f.relative_to(m).parts[1] / 'horizon/block').with_suffix('').as_posix()}" for f in m.glob("data/*/horizon/block/**/*.json")}
    for i in sorted(own):
        if have and i not in have and not i.startswith("minecraft:") and i.split(":")[0] in {h.split(":")[0] for h in have} | {mid}: print(f"{m.name}: a block entity type names {i}, which is not a block of this mod"); bad += 1
    for i, t in sorted(own.items()):
        if len(t) > 1: print(f"{m.name}: {i} belongs to {sorted(t)}"); bad += 1
sys.exit(1 if bad else 0)
