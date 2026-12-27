#!/usr/bin/env python3
"""fix_loot.py [--apply] <package or mod folder>...: loot tables and item modifiers still written the 1.21.1 way ("conditions"/"functions" lists)
-> today's shape, with Horizon's own converter (~/horizon/tools-src/loot-upgrade). The game does not refuse the old keys, it ignores them:
no kept contents, wrong counts, no mob drop rules. Lists what is left over and types the game does not know."""
import collections, json, pathlib, re, subprocess, sys, zipfile
APPLY = "--apply" in sys.argv; TOOL = pathlib.Path.home() / "horizon/tools-src/loot-upgrade/target/release/loot-upgrade"
WANT = re.compile(r"(^|/)data/[^/]+/(loot_table|item_modifier)/.*\.json$|(^|/)datapack/data/[^/]+/loot_table/.*\.json$")
def old(o):
    if isinstance(o, list): return any(map(old, o))
    if not isinstance(o, dict): return False
    if isinstance(o.get("conditions"), list) or isinstance(o.get("function"), str): return True
    if str(o.get("type", "")).split(":")[-1] == "tag" and isinstance(o.get("name"), str) and "items" not in o: return True
    if isinstance(o.get("functions"), list) and str(o.get("type", "")).split(":")[-1] != "sequence": return True
    if isinstance(o.get("condition"), str) and not {"type", "rolls", "pools"} & o.keys(): return True
    return any(old(v) for v in o.values())
def bare(o):
    """converter leftovers: old names in lists that were half moved by hand ({"condition": {"condition": ..}}, {"modifier": [{"function": ..}]})"""
    if isinstance(o, list): return [bare(x) for x in o]
    if not isinstance(o, dict): return o
    o = {k: bare(v) for k, v in o.items()}
    if "type" not in o:
        if isinstance(o.get("function"), str): o = {"type": o.pop("function"), **o}
        elif isinstance(o.get("condition"), str) and not {"rolls", "pools"} & o.keys(): o = {"type": o.pop("condition"), **o}
    if str(o.get("type", "")).split(":")[-1] == "tag" and isinstance(o.get("name"), str) and "items" not in o: o["items"] = "#" + o.pop("name").lstrip("#")  # 26.4: tag entries name their items as a holder set
    if isinstance(o.get("conditions"), list) and str(o.get("type", "")) and "pools" not in o:  # a function the converter skipped because its table already said "modifier"
        c = [{"type": "minecraft:match_block", "blocks": x["block"], **({"state": x["properties"]} if "properties" in x else {})} if str(x.get("type")).endswith("block_state_property") else x for x in o.pop("conditions")]
        o["condition"] = c[0] if len(c) == 1 else {"type": "minecraft:all_of", "terms": c}
    return o
kinds = collections.Counter()
def types(o, role=None):
    if isinstance(o, list): [types(x, role) for x in o]
    elif isinstance(o, dict):
        if role and isinstance(o.get("type"), str): kinds[role + " " + o["type"]] += 1
        for k, v in o.items(): types(v, "function" if k in ("modifier", "functions") else "condition" if k in ("condition", "term", "terms") else None)
for a in [x for x in sys.argv[1:] if x != "--apply"]:
    p = pathlib.Path(a); pkg = p.suffix == ".hmod"
    if pkg:
        with zipfile.ZipFile(p) as z: files = [(n, z.read(n)) for n in z.namelist() if not n.endswith("/")]
    else: files = [(str(f.relative_to(p)), f.read_bytes()) for f in p.rglob("*.json") if f.is_file() and f.relative_to(p).parts[0] not in ("target", ".git", ".horizon", "reference")]
    todo = []
    for i, (n, b) in enumerate(files):
        if WANT.search(n):
            try: d = json.loads(b)
            except ValueError: print("UNREADABLE", p.name, n); continue
            if old(d): todo.append((i, n, d))
    if not todo: continue
    new = [bare(d) for d in json.loads(subprocess.run([TOOL], input=json.dumps([bare(d) if n.find("/item_modifier/") >= 0 else d for _, n, d in todo]).encode(), stdout=subprocess.PIPE, check=True).stdout)]
    rest = [n for (_, n, _), d in zip(todo, new) if old(d)]
    print(p.name, len(todo), "converted", *(["LEFT:", len(rest), rest[:3]] if rest else []))
    for d in new: types(d)
    if APPLY:
        for (i, n, _), d in zip(todo, new):
            files[i] = (n, json.dumps(d, indent=2).encode() + b"\n")
            if not pkg: (p / n).write_bytes(files[i][1])
        if pkg:
            t = p.with_suffix(".tmp")
            with zipfile.ZipFile(t, "w", zipfile.ZIP_DEFLATED) as z:
                for n, b in files: z.writestr(zipfile.ZipInfo(n), b, zipfile.ZIP_DEFLATED)
            t.replace(p)
print("types used by converted files:", *(f"{k} x{v}" for k, v in kinds.most_common()), sep="\n  ")
