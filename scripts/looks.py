#!/usr/bin/env python3
"""looks.py [namespace...] [--lists DIR]: compares how our blocks, items and menus look with the original's files (assets only, no code).

Per namespace: block/item models whose shape or pictures differ (parents resolved), textures we lack or that differ, model kinds
the game cannot read by itself (obj, composite, custom loaders), and menu pictures (textures/gui) of the original that we do not ship.
Lists go to tracker/looks/<namespace>.md.
"""
import collections, hashlib, io, json, pathlib, re, sys, zipfile
H = pathlib.Path.home(); I = H / ".local/share/horizon/instances"; A = sys.argv[1:]
OUT = pathlib.Path(A[A.index("--lists") + 1]) if "--lists" in A else None
WANT = [a for i, a in enumerate(A) if not a.startswith("--") and (i == 0 or A[i - 1] != "--lists")]
def load(b):
    try: return json.loads(re.sub(rb"^\s*//.*$", b"", b, flags=re.M), strict=False)
    except Exception: return None
def read(z, into):
    for n in z.namelist():
        if n.startswith("assets/") and not n.endswith("/") and re.search(r"/(models|blockstates|items|textures)/", n): into.setdefault(n, (z, n))
        elif n.endswith(".jar") and n.startswith("META-INF/"): read(zipfile.ZipFile(io.BytesIO(z.read(n))), into)
    return into
def get(files, name):
    e = files.get(name); return e[0].read(e[1]) if e else None
def model(files, mid, seen=()):
    """parents resolved: elements, texture names, loader"""
    if ":" not in mid: mid = "minecraft:" + mid
    ns, p = mid.split(":", 1); d = load(get(files, f"assets/{ns}/models/{p}.json") or b"") or {}
    base = {"elements": None, "textures": {}, "loader": None, "root": mid}
    if d.get("parent") and mid not in seen and len(seen) < 12: base = model(files, d["parent"], (*seen, mid))
    base["textures"] = {**base["textures"], **{k: v if isinstance(v, str) else v.get("sprite", "") for k, v in (d.get("textures") or {}).items()}}
    if d.get("elements"): base["elements"] = d["elements"]
    if d.get("loader"): base["loader"] = d["loader"]
    if d.get("children"): base["children"] = d["children"]
    return base
def shape(m):
    tex = m["textures"]
    def pic(ref):
        for _ in range(9):
            if ref.startswith("#"): ref = tex.get(ref[1:], "?")
        return ref if ":" in ref or ref == "?" else "minecraft:" + ref
    if not m["elements"]: return ("root", m["root"], tuple(sorted({pic(v) for v in tex.values()})))
    boxes = []
    for e in m["elements"]:
        boxes.append((tuple(e["from"]), tuple(e["to"]), tuple(sorted((f, pic(v.get("texture", "?"))) for f, v in e.get("faces", {}).items()))))
    return ("boxes", len(boxes), tuple(sorted(boxes)))
def models_of(state):
    out = set()
    def walk(x):
        if isinstance(x, dict):
            for k, v in x.items():
                if k == "model" and isinstance(v, str): out.add(v)
                else: walk(v)
        elif isinstance(x, list): [walk(v) for v in x]
    walk(state); return out
orig, ours = {}, {}
for j in sorted((I / "atm10-java/mods").glob("*.jar")): read(zipfile.ZipFile(j), orig)
for d in (I / "atm10-java/kubejs/assets", ):
    pass
for p in [*(H / "horizon/pending").glob("*.hmod"), *(I / "atm10-next").glob("horizon-*mods/*.hmod")]: read(zipfile.ZipFile(p), ours)
ns_all = collections.defaultdict(lambda: collections.defaultdict(list))
for n in orig: ns_all[n.split("/")[1]]["files"].append(n)
have_ns = {n.split("/")[1] for n in ours}
used = set()
rows = []
for ns in sorted(ns_all):
    if ns in ("minecraft", "c", "neoforge") or (WANT and ns not in WANT) or ns not in have_ns: continue
    L = collections.defaultdict(list); total = collections.Counter()
    for n in sorted(ns_all[ns]["files"]):
        if m := re.fullmatch(r"assets/[^/]+/blockstates/(.+)\.json", n):
            total["blocks"] += 1; mine = load(get(ours, n) or b"")
            if mine is None: L["no blockstate"].append(m[1]); continue
            a = {x: model(orig, x) for x in models_of(load(get(orig, n) or b""))}; b = {x: model(ours, x) for x in models_of(mine)}
            special = sorted({x["loader"] for x in a.values() if x["loader"]})
            sa, sb = {shape(x) for x in a.values()}, {shape(x) for x in b.values()}
            if special: L["block with a special model kind"].append(f"{m[1]}: {', '.join(special)}; ours {len(b)} models")
            elif sa != sb:
                boxes = lambda s: sum(x[1] if x[0] == "boxes" else 1 for x in s)
                L["block model differs"].append(f"{m[1]}: original {len(sa)} models/{boxes(sa)} boxes, ours {len(sb)}/{boxes(sb)}, {len(sa & sb)} equal")
        elif m := re.fullmatch(r"assets/[^/]+/models/item/(.+)\.json", n):
            total["items"] += 1
            if n not in ours and f"assets/{ns}/items/{m[1]}.json" not in ours: L["no item model"].append(m[1])
        elif m := re.fullmatch(r"assets/[^/]+/textures/(.+)\.png", n):
            kind = "menu picture" if re.match(r"(gui|screens?|container)", m[1]) else "picture"; total[kind] += 1
            if n not in ours: L[f"{kind} missing"].append(m[1])
            elif hashlib.md5(get(orig, n)).digest() != hashlib.md5(get(ours, n)).digest(): L[f"{kind} differs"].append(m[1])
    c = {k: len(v) for k, v in L.items()}
    rows.append((ns, total, c))
    if OUT and L:
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / f"{ns}.md").write_text(f"# {ns}: looks against the original's files\n\n" + "\n".join(f"## {k} ({len(v)})\n" + "\n".join(v) + "\n" for k, v in sorted(L.items())))
print(f"{'namespace':28} blocks  differ special nostate | pictures miss differ | menu pictures missing differ")
for ns, t, c in sorted(rows, key=lambda r: -(r[2].get("menu picture missing", 0) * 3 + r[2].get("block model differs", 0) + r[2].get("block with a special model kind", 0))):
    print(f"{ns:28} {t['blocks']:6} {c.get('block model differs', 0):6} {c.get('block with a special model kind', 0):6} {c.get('no blockstate', 0):6}  | {t['picture']:6} {c.get('picture missing', 0):5} {c.get('picture differs', 0):5} | {t['menu picture']:5} {c.get('menu picture missing', 0):5} {c.get('menu picture differs', 0):5}")
