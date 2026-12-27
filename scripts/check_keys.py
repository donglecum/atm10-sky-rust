#!/usr/bin/env python3
"""check_keys.py <mod folder>...: ids of the mod's own namespaces its code names (item_key/block_key, lists of ids) that nothing declares any more: "requested unknown item" stops the game.
Certain ones (inside item_key(...)/block_key(...)) first, others (any "ns:id" literal outside tests) after 'maybe'."""
import json, pathlib, re, sys
bad = 0
for m in [a for a in sys.argv[1:] if not a.startswith('--')]:
    m = pathlib.Path(m); man = (m / "horizon-mod.toml")
    if not man.exists() or not (m / "src").exists(): continue
    items, blocks = set(), set()
    for f in m.glob("data/*/horizon/item/**/*.json"): items.add(f"{f.relative_to(m).parts[1]}:{f.relative_to(m / 'data' / f.relative_to(m).parts[1] / 'horizon/item').with_suffix('').as_posix()}")
    for f in m.glob("data/*/horizon/block/**/*.json"):
        i = f"{f.relative_to(m).parts[1]}:{f.relative_to(m / 'data' / f.relative_to(m).parts[1] / 'horizon/block').with_suffix('').as_posix()}"; blocks.add(i)
        try:
            if json.loads(f.read_text()).get("item", True): items.add(i)
        except Exception: pass
    ns = {i.split(":")[0] for i in items | blocks}; src = "\n".join(re.sub(r"(?s)#\[cfg\(test\)\]\s*(pub\s*(\(crate\)\s*)?)?mod\s+\w+\s*\{.*", "", p.read_text(encoding="utf-8", errors="replace")) for p in m.glob("src/**/*.rs") if "test" not in p.stem)
    const = dict(re.findall(r'const (\w+): &str = "([a-z0-9_]+:[a-z0-9_/]+)"', src)); fl = {f"{a}" for a in re.findall(r'declare_world_fluid\(\s*"([^"]+)"', src)} | {f.stem for f in m.glob('data/*/horizon/fluid/**/*.json')}
    for kind, have in (("item", items), ("block", blocks)):
        for a in sorted(set(re.findall(rf'{kind}_key\(\s*(?:"([^"{{}}]+)"|(?:\w+::)*([A-Z_0-9]+))\s*\)', src))):
            i = a[0] or const.get(a[1], ""); i = i if ":" in i or not i else f"{m.name}:{i}"
            if i and i.split(":")[0] in ns and i not in have and i.split(":")[1].replace("_bucket", "") not in fl and f'"{i.split(":")[1]}"' not in re.sub(rf'{kind}_key\([^)]*\)', "", src): print(f"{m.name}: code asks for {kind} {i}, nothing declares it"); bad += 1
    # for id in [STAFF, LEVITY] { ... item_key(id) }
    for var, ids, body in re.findall(r'(?s)for &?(\w+) in &?\[([A-Z_0-9,\s"a-z:/]+)\]\s*\{(.{0,400})', src):
        for kind, have in (("item", items), ("block", blocks)):
            if not re.search(rf'{kind}_key\(\s*&?{var}\s*\)', body): continue
            for w in [x.strip() for x in ids.split(",") if x.strip()]:
                i = w.strip('"') if w.startswith('"') else const.get(w, "")
                if i.split(":")[0] in ns and i not in have and i.split(":")[1].replace("_bucket", "") not in fl: print(f"{m.name}: code asks for {kind} {i} (in a list), nothing declares it"); bad += 1
    if "--lists" in sys.argv:  # lists of ids where most are declared and some are not
        fluids = {f"{n}:{x}" for n in ns for x in fl}
        for name, v in re.findall(r'(?s)(?:const|static) (\w+): (?:&(?:\'static )?)?\[&(?:\'static )?str(?:; \w+)?\] = &?\[(.*?)\];', src):
            ids = [i for i in re.findall(r'"([a-z0-9_]+:[a-z0-9_/]+)"', v) if i.split(":")[0] in ns]; known = [i for i in ids if i in items | blocks | fluids]
            for i in ids:
                if len(known) * 2 >= len(ids) and i not in items | blocks | fluids: print(f"{m.name}: list {name} names {i}, nothing declares it"); bad += 1
sys.exit(1 if bad else 0)
