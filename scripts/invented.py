#!/usr/bin/env python3
"""invented.py [--lists DIR]: recipes in our packages that standard ATM10 does not have.

shortcut: we craft/smelt it, the original makes it only in a machine or ritual.   differs: same kind of recipe, other ingredients than every original one.
Not reported: results that ATM10's kubejs scripts mention (own list `kubejs`), and results no original recipe makes (list `extra`).
"""
import collections, io, json, pathlib, re, sys, zipfile
H = pathlib.Path.home(); I = H / ".local/share/horizon/instances"; OUT = pathlib.Path(sys.argv[sys.argv.index("--lists") + 1]) if "--lists" in sys.argv else None
PLAIN = {"crafting_shaped", "crafting_shapeless", "smelting", "blasting", "smoking", "campfire_cooking", "stonecutting", "smithing_transform"}
def load(b):
    try: return json.loads(b, strict=False)
    except Exception: return None
def soft(i):
    """iron ingot by item or by tag is the same thing to a player."""
    t = i.lstrip("#").split(":")[-1]; m = re.fullmatch(r"(ingots|nuggets|gems|dusts|storage_blocks|rods|plates|gears|raw_materials|dyes|glass_blocks|glass_panes|chests|barrels|stones|cobblestones|obsidians|strings|leathers|feathers|slimeballs|gunpowders|eggs|bones|sands|ender_pearls|leather|slime_balls)(?:/(.+))?", t)
    if m: t = {"ingots": "{}_ingot", "nuggets": "{}_nugget", "dusts": "{}_dust", "storage_blocks": "{}_block", "raw_materials": "raw_{}", "dyes": "{}_dye", "rods": "{}_rod", "plates": "{}_plate", "gears": "{}_gear"}.get(m[1], "{}").format(m[2]) if m[2] and m[2] not in ("wooden", "normal", "colorless") else m[1].rstrip("s")
    return {"redstone_dust": "redstone", "glowstone_dust": "glowstone_dust", "lapi": "lapis_lazuli", "lapis": "lapis_lazuli", "wooden_rod": "stick", "blaze_rod": "blaze_rod", "slimeball": "slime_ball", "strings": "string", "obsidian/normal": "obsidian", "cobblestone/normal": "cobblestone", "glass_block": "glass", "leathers": "leather"}.get(t, t)
def ing(x):
    if isinstance(x, str): return (soft(x),)
    if isinstance(x, list): return tuple(sorted(i for y in x for i in ing(y)))
    if isinstance(x, dict):
        if "item" in x and isinstance(x["item"], str): return (soft(x["item"]),)
        if "tag" in x: return (soft(x["tag"]),)
        if "items" in x: return ing(x["items"])
        if "id" in x: return (soft(x["id"]),)
        if "base" in x: return ing(x["base"])
        if "children" in x: return ing(x["children"])
    return (json.dumps(x, sort_keys=True)[:80],)
def plain(r):
    if isinstance(r.get("recipe"), dict) and "type" in r["recipe"]: r = r["recipe"]  # a condition or a wrapper around an ordinary recipe
    t = str(r.get("type", "")).split(":")[-1]
    if "pattern" in r and "key" in r: t = "crafting_shaped"  # a mod's own shaped type (keeps energy, colours ...)
    elif t not in PLAIN and "ingredients" in r and re.search(r"shapeless|crafting|coloring|upgrade", t): t = "crafting_shapeless"
    elif t not in PLAIN or not str(r.get("type", "minecraft:")).startswith("minecraft:"): return None
    res = r.get("result"); res = res if isinstance(res, str) else (res or {}).get("id") or (res or {}).get("item")
    if t == "crafting_shaped": c = collections.Counter("".join(r.get("pattern", []))); need = sorted((ing(v), c[k]) for k, v in r.get("key", {}).items() if c[k])
    elif t == "crafting_shapeless": need = sorted(collections.Counter(ing(x) for x in r.get("ingredients", [])).items())
    elif t == "smithing_transform": need = [ing(r.get(k)) for k in ("template", "base", "addition")]
    else: need = [ing(r.get("ingredient"))]
    return res, ("craft" if t.startswith("craft") else "cut" if t == "stonecutting" else "smith" if t.startswith("smith") else "cook"), json.dumps(need)
sys.argv = [sys.argv[0]]; made = collections.defaultdict(set)  # result -> {(kind, needs)}; other machine recipes as ("machine", type)
def results(r, out):
    for k, v in (r.items() if isinstance(r, dict) else []):
        if re.search(r"result|output", k):
            for x in v if isinstance(v, list) else [v]:
                if isinstance(x, str): out.add(x.split("[")[0])
                elif isinstance(x, dict): out |= {x[q] for q in ("id", "item") if isinstance(x.get(q), str)}; results(x, out)
def scan(z, name):
    for n in z.namelist():
        if n.startswith("META-INF/") and n.endswith(".jar"): scan(zipfile.ZipFile(io.BytesIO(z.read(n))), name)
        elif re.fullmatch(r"data/[^/]+/recipes?/.+\.json", n):
            r = load(z.read(n))
            if not isinstance(r, dict): continue
            p = plain(r)
            if p: made[p[0]].add(p[1:])
            else:
                o = set(); results(r, o)
                for x in o: made[x].add(("machine", str(r.get("type"))))
for j in sorted((I / "atm10-java/mods").glob("*.jar")): scan(zipfile.ZipFile(j), j.name)
kj = "".join(f.read_text(errors="ignore") for f in (I / "atm10-java/kubejs").rglob("*.js"))
found = collections.defaultdict(lambda: collections.defaultdict(list))
for p in sorted((I / "atm10-next").glob("horizon-*mods/*.hmod")):
    z = zipfile.ZipFile(p)
    for n in z.namelist():
        if not re.fullmatch(r"data/[^/]+/recipe/.+\.json", n): continue
        r = load(z.read(n)); q = plain(r) if isinstance(r, dict) else None
        if not q or not q[0] or q[0].startswith("minecraft:"): continue
        o = made.get(q[0])
        if o and q[1:] in o: continue
        kind = "kubejs" if q[0] in kj else "extra" if not o else "shortcut" if not any(k == q[1] for k, _ in o) else "differs"
        found[p.stem][kind].append((n, q[0], q[2][:150], sorted({k if k != "machine" else v for k, v in o or ()})[:4]))
tot = collections.Counter()
for m, d in sorted(found.items(), key=lambda x: -len(x[1]["shortcut"]) * 3 - len(x[1]["differs"])):
    for k, v in d.items(): tot[k] += len(v)
    if OUT: OUT.mkdir(parents=True, exist_ok=True); (OUT / f"{m}.md").write_text(f"# {m}: recipes standard ATM10 does not have\n" + "".join(f"\n## {k} ({len(v)})\n" + "".join(f"- `{a}` -> {b}; ours {c}; original: {', '.join(e) or 'nothing makes it'}\n" for a, b, c, e in v) for k, v in d.items()))
print(dict(tot))
for m, d in sorted(found.items(), key=lambda x: -len(x[1]["shortcut"]) * 3 - len(x[1]["differs"]))[:60]: print(f"{m:34} shortcut {len(d['shortcut']):4} differs {len(d['differs']):4} extra {len(d['extra']):4} kubejs {len(d['kubejs']):4}")
