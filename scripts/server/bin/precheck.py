#!/usr/bin/env python3
"""precheck.py [--fix]: look for content mistakes that stop the game at the start, in all atm10-next packages and ~/horizon/pending.
Checks: block `sounds` naming something that is not a vanilla block; content JSON that does not parse; ids declared by two packages."""
import collections, glob, json, os, re, sys, zipfile
H = os.path.expanduser("~"); FIX = "--fix" in sys.argv; T = H + "/.local/share/horizon/instances/atm10-next/"
B = max(glob.glob(H + "/.local/share/horizon-launcher/versions/nightly-*fe2aeab/.local/horizon-client/*/assets/minecraft/blockstates") + glob.glob(H + "/.local/share/horizon-launcher/versions/*/.local/horizon-client/26.4.1/assets/minecraft/blockstates"), key=len)
V = {f[:-5] for f in os.listdir(B)}; print(len(V), "vanilla blocks")
G = {"wool": "white_wool", "wood": "oak_planks", "grass": "short_grass", "metal": "iron_block", "iron": "iron_block", "gravel": "gravel", "crop": "wheat", "glass": "glass", "snow": "snow_block", "sand": "sand", "plant": "short_grass", "empty": "stone", "lantern": "lantern", "copper": "copper_block", "froglight": "ochre_froglight", "bamboo_wood": "bamboo_planks", "cherry_wood": "cherry_planks", "nether_wood": "crimson_planks", "slime": "slime_block", "honey": "honey_block", "amethyst": "amethyst_block", "coral": "tube_coral_block", "deepslate": "deepslate", "leaves": "oak_leaves", "chain": "iron_chain", "nether_ore": "nether_gold_ore", "netherite": "netherite_block", "bone": "bone_block", "ladder": "ladder", "nylium": "crimson_nylium", "roots": "crimson_roots", "fungus": "crimson_fungus", "stem": "crimson_stem", "vine": "vine", "vines": "vine", "wart": "nether_wart", "wart_block": "nether_wart_block", "polished_deepslate": "polished_deepslate"}
REP = json.load(open(H + "/.local/share/horizon-launcher/versions/nightly-2026-12-23-fe2aeab/.local/datagen/out/reports/blocks.json"))
PROPS = {k: v.get("properties", {}) for k, v in REP.items()}; notes = []; spaces = collections.defaultdict(set)
OFF = {l.split(":")[0][4:] for l in open(T + "horizon-mods.txt") if l.strip().endswith(":false")} | {"occultism", "appleskin_hzn"}
def block(m, n, d):
    """declared state properties the template already has, defaults that are no value; True when repaired"""
    t = PROPS.get(d.get("template") or "", {}); sp = d.get("state_properties") or {}; ds = d.get("default_state") or {}; ch = False
    for k in [k for k in sp if k in t]:
        v = sp[k].get("values") or ["true", "false"]
        if set(map(str, v)) <= set(t[k]): notes.append(("dropped, the template has it", m, n, k)); del sp[k]; ds.pop(k, None); ch = True
        else: notes.append(("CLASH with the template", m, n, k, v, t[k]))
    for k in list(ds):
        if k not in sp:
            if k in t: continue
            notes.append(("default for no property: dropped", m, n, k)); del ds[k]; ch = True; continue
        v = sp[k]; vals = v.get("values") or (["true", "false"] if v.get("type") in ("boolean", "bool") else [str(i) for i in range(v.get("min", 0), v.get("max", 15) + 1)])
        if str(ds[k]) not in map(str, vals): notes.append(("BAD DEFAULT", m, n, k, ds[k], vals))
    if ch:
        for a in ("state_properties", "default_state"):
            if a in d and not d[a]: del d[a]
    if d.get("template") and d["template"].startswith("minecraft:") and d["template"] not in PROPS: notes.append(("NO SUCH TEMPLATE", m, n, d["template"]))
    return ch
own = collections.defaultdict(set); bad = collections.Counter()
for p in sorted(glob.glob(T + "horizon-*mods/*.hmod") + glob.glob(H + "/horizon/pending/*.hmod")):
    m = os.path.basename(p)[:-5]; ch = False
    with zipfile.ZipFile(p) as z: files = [(n, z.read(n)) for n in z.namelist() if not n.endswith("/")]
    if m not in OFF:
        mt = dict(files)["horizon-mod.toml"].decode(); idm = re.search(r'(?m)^id *= *"([^"]+)"', mt); nsm = re.search(r'(?m)^namespaces *= *\[([^\]]*)\]', mt)
        for x in {idm[1], *re.findall(r'"([^"]+)"', nsm[1] if nsm else "")}: spaces[x].add(m)
    for i, (n, b) in enumerate(files):
        if "/worldgen/configured_feature/" in n: files[i] = (n.replace("/configured_feature/", "/feature/"), b); ch = True; bad[m, "worldgen/configured_feature is called worldgen/feature now", "renamed"] += 1; continue
        k = re.match(r"data/([^/]+)/horizon/([a-z_]+)/(.+)\.json$", n)
        if not k: continue
        own[f"{k[2]} {k[1]}:{k[3]}"].add(m)
        try: d = json.loads(b)
        except ValueError as e: print("NOT JSON", m, n, e); continue
        if k[2] == "creative_tab" and set(d) - {"title", "icon", "items", "before", "after"}: print("BAD TAB", m, n, "unknown field", *(set(d) - {"title", "icon", "items", "before", "after"}))  # the engine leaves the whole mod out
        if k[2] != "block": continue
        c = [0]
        def walk(o):
            if isinstance(o, dict):
                s = o.get("sounds")
                if isinstance(s, str) and s.startswith("minecraft:") and s[10:] not in V:
                    new = G.get(s[10:]); bad[m, s, new] += 1
                    if new: o["sounds"] = "minecraft:" + new; c[0] = 1
                for v in o.values(): walk(v)
            elif isinstance(o, list): [walk(v) for v in o]
        walk(d)
        if block(m, n.split("/")[-1][:-5], d): c[0] = 1
        if c[0]: files[i] = (n, json.dumps(d, indent=2).encode()); ch = True
    if ch and FIX:
        with zipfile.ZipFile(p + ".t", "w", zipfile.ZIP_DEFLATED) as z:
            for n, b in files: z.writestr(zipfile.ZipInfo(n), b, zipfile.ZIP_DEFLATED)
        os.replace(p + ".t", p)
        s = H + "/hzn/" + m
        if os.path.isdir(s):
            for n, b in files:
                q = os.path.join(s, n)
                if "/horizon/block/" in n and os.path.isfile(q): open(q, "wb").write(b + b"\n")
for k, v in bad.most_common(): print("sounds", *k, v, "" if k[2] else "NO GUESS")
for k, v in own.items():
    if len(v) > 1: print("TWICE", k, v)
cnt = collections.Counter((x[0], x[1]) for x in notes)
for k, v in cnt.most_common(): print(*k, v, next(x[2:] for x in notes if (x[0], x[1]) == k))
for k, v in spaces.items():
    if len(v) > 1: print("NAMESPACE used by several:", k, v)

# loot tables: an entry naming an item or a tag nobody has stops the world from opening
IT = {"minecraft:" + k for k in PROPS}; TG = set(); LT = []
def ids_of(d, k): return {k}
for p in sorted(glob.glob(T + "horizon-*mods/*.hmod") + glob.glob(H + "/horizon/pending/*.hmod")):
    m = os.path.basename(p)[:-5]
    if m in OFF: continue
    with zipfile.ZipFile(p) as z:
        for n in z.namelist():
            if k := re.match(r"data/([^/]+)/horizon/(item|block)/(.+)\.json$", n):
                IT.add(f"{k[1]}:{k[3]}")
                if k[2] == "block":
                    try:
                        d = json.loads(z.read(n))
                        if d.get("item") is False or ("template" in d and "item" not in d and d.get("template", "").endswith("_plant")): IT.discard(f"{k[1]}:{k[3]}") if f"data/{k[1]}/horizon/item/{k[3]}.json" not in z.NameToInfo else None
                    except ValueError: pass
            elif k := re.match(r"data/([^/]+)/tags/item/(.+)\.json$", n): TG.add(f"{k[1]}:{k[2]}")
            elif re.match(r"data/([^/]+)/loot_table/(.+)\.json$", n):
                try: LT.append((m, n, json.loads(z.read(n))))
                except ValueError: print("NOT JSON", m, n)
JAR = H + "/.local/share/horizon-launcher/minecraft/versions/26.4.1/26.4.1.jar"
with zipfile.ZipFile(JAR) as z:
    for n in z.namelist():
        if k := re.match(r"assets/minecraft/items/(.+)\.json$", n): IT.add("minecraft:" + k[1])
        if k := re.match(r"data/minecraft/tags/item/(.+)\.json$", n): TG.add("minecraft:" + k[1])
def entries(o):
    if isinstance(o, list):
        for x in o: yield from entries(x)
    elif isinstance(o, dict):
        if str(o.get("type", "")).split(":")[-1] in ("item", "tag") and ("name" in o or "items" in o): yield o
        for k, v in o.items():
            if k in ("pools", "entries", "children"): yield from entries(v)
# the items the last built game really had, those made in code too
c = glob.glob(H + "/.local/share/horizon/instances/atm10/.horizon-cache/mod-content/*/items.json")
if c: IT |= set(json.load(open(max(c, key=os.path.getmtime))))
miss = collections.Counter(); ex = {}
for m, n, d in LT:
    for e in entries(d):
        t = e["type"].split(":")[-1]; r = str(e.get("name") if t == "item" else e.get("items", "?" + str(e.get("name"))))
        r = r if ":" in r else "minecraft:" + r
        if (t == "item" and r not in IT) or (t == "tag" and (not r.startswith("#") or r[1:] not in TG)): miss[m, t, r] += 1; ex[m, t, r] = n
# one loot table with an unknown item keeps EVERY world from opening ("Failed to load datapacks"): give the item meant (x_wall -> x, x_active -> x) or leave the file out
if miss:
    fixes = collections.defaultdict(dict)
    for (m, t, r) in miss: fixes[m][r] = next((b for b in (re.sub(r"_wall$|_active$", "", r), re.sub(r"wall_", "", r)) if b != r and b in IT), None) if t == "item" else None
    for m, fx in fixes.items():
        for p in glob.glob(T + f"horizon-*mods/{m}.hmod") + glob.glob(H + f"/horizon/pending/{m}.hmod"):
            if not FIX:
                if "/pending/" not in p: [print("LOOT names nothing:", m, r) for r in fx]
                continue
            with zipfile.ZipFile(p) as z: fl = [(n, z.read(n)) for n in z.namelist() if not n.endswith("/")]
            out = []; ch = False
            for n, b in fl:
                if "/loot_table/" in n and n.endswith(".json"):
                    s = b.decode("utf-8", "replace"); hit = [r for r in fx if f'"{r}"' in s or (r.startswith("minecraft:") and f'"{r[10:]}"' in s) or (r.startswith("?") and f'"{r[1:]}"' in s)]
                    if any(fx[r] is None for r in hit): print("LOOT left out:", m, n, hit); ch = True; continue
                    for r in hit: s = s.replace(f'"{r}"', f'"{fx[r]}"'); print("LOOT repaired:", m, n, r, "->", fx[r]); ch = True
                    b = s.encode()
                out.append((n, b))
            if not ch: continue
            with zipfile.ZipFile(p + ".tmp", "w", zipfile.ZIP_DEFLATED) as o: [o.writestr(zipfile.ZipInfo(n), b, zipfile.ZIP_DEFLATED) for n, b in out]
            os.replace(p + ".tmp", p)
# an item that places a block (`block`) needs that block: "X: block Y is not a block" stops the game
have = {k.split(" ")[1] for k in own if k.startswith("block ")}
for p in sorted(glob.glob(T + "horizon-*mods/*.hmod")):
    if os.path.basename(p)[:-5] in OFF: continue
    with zipfile.ZipFile(p) as z:
        for n in z.namelist():
            if re.match(r"data/[^/]+/horizon/item/.+\.json$", n):
                b = json.loads(z.read(n)).get("block")
                if isinstance(b, str) and not b.startswith("minecraft:") and b not in have: print("NO SUCH BLOCK for item", os.path.basename(p)[:-5], n.split("/")[-1], b)
