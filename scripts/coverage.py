#!/usr/bin/env python3
"""coverage.py [mod ids...] [--lists DIR]: per original ATM10 mod, how many of its items/blocks/creatures exist in our pack, and how many craftable things can be crafted.

Original ids: named in the jar's en_us.json AND with an item model / blockstate file (data and assets only, no code).
Sky: --jars DIR,DIR (the original jars) --ask FILE writes all original ids for the running game; --jars … --known FILE takes its answer instead of our files.
Ours: item ids of the newest build of atm10 (.horizon-cache) + definitions in ~/horizon/pending. Recipes: result ids of recipe JSON.
"""
import collections, glob, io, json, os, pathlib, re, sys, zipfile
H = pathlib.Path.home(); I = H / ".local/share/horizon/instances"; A = sys.argv[1:]; OUT = pathlib.Path(A[A.index("--lists") + 1]) if "--lists" in A else None
opt = lambda k: A[A.index(k) + 1] if k in A else None
WANT = {a for i, a in enumerate(A) if not a.startswith("--") and (i == 0 or not A[i - 1].startswith("--"))}
def load(b):
    try: return json.loads(re.sub(rb"^\s*//.*$", b"", b, flags=re.M), strict=False)
    except Exception: return None
def results(r, out):
    if not isinstance(r, (dict, list)): return
    if isinstance(r, list):
        for x in r: results(x, out)
        return
    for k, v in r.items():
        if k in ("result", "results", "output", "outputs", "item_output", "primary", "secondary", "item_outputs", "mainOutput", "byproducts"):
            for x in v if isinstance(v, list) else [v]:
                if isinstance(x, str): out.add(x.split("[")[0])
                elif isinstance(x, dict):
                    for q in ("id", "item"):
                        if isinstance(x.get(q), str): out.add(x[q])
                    results(x, out)
        elif isinstance(v, (dict, list)) and k in ("recipe", "recipes", "value"): results(v, out)
def scan(z, ids, made, orig):
    names = z.namelist(); lang = {}; model = collections.defaultdict(set)
    for n in names:
        if m := re.fullmatch(r"assets/([^/]+)/lang/en_us\.json", n): lang.update(load(z.read(n)) or {})
        elif m := re.fullmatch(r"assets/([^/]+)/(?:models/item|blockstates|items)/([^/]+)\.json", n): model[m[1]].add(m[2])
        elif m := re.fullmatch(r"data/([^/]+)/recipes?/(.+)\.json", n): results(load(z.read(n)), made)
        elif m := re.fullmatch(r"data/([^/]+)/horizon/(?:item|block)/(.+)\.json", n): ids.add(f"{m[1]}:{m[2]}")
        elif n.endswith(".jar") and n.startswith("META-INF/"): scan(zipfile.ZipFile(io.BytesIO(z.read(n))), ids, made, orig)
    if orig:
        for k in lang:
            if (m := re.fullmatch(r"(item|block)\.([a-z0-9_]+)\.([a-z0-9_]+)", k)) and m[3] in model[m[2]]: ids.add(f"{m[2]}:{m[3]}")
O, OM, U, UM = set(), set(), set(), set(); own = collections.defaultdict(set)
for j in sorted(j for d in (opt("--jars") or str(I / "atm10-java/mods")).split(",") for j in pathlib.Path(d).glob("**/*.jar")):
    a = set(); scan(zipfile.ZipFile(j), a, OM, True); O |= a
if opt("--ask"): json.dump(sorted(O), open(opt("--ask"), "w")); sys.exit(print(len(O), "original ids"))
for p in [*pathlib.Path(opt("--packages")).glob("*.hmod")] if opt("--packages") else [*(I / "atm10-next").glob("horizon-*mods/*.hmod"), *(H / "horizon/pending").glob("*.hmod")]: scan(zipfile.ZipFile(p), U, UM, False)
for i in ("atm10", "atm10-next"):
    c = glob.glob(str(I / i / ".horizon-cache/mod-content/*/items.json"))
    if c: U |= set(json.load(open(max(c, key=os.path.getmtime))))
g = pathlib.Path(__file__).parent.parent / "tracker/coverage/in-game.json"
if g.exists(): U |= set(json.loads(g.read_text()))  # made in code: the running game knows them (coverage_ask.py)
if opt("--known"): U = set(json.load(open(opt("--known"))))
rows = []
for ns in sorted({x.split(":")[0] for x in O}):
    if ns == "minecraft" or (WANT and ns not in WANT): continue
    o = {x for x in O if x.split(":")[0] == ns}; miss = sorted(o - U); nomake = sorted((o & U & OM) - UM)
    rows.append((ns, len(o), len(miss), len(o & OM), len(nomake)))
    if OUT and (miss or nomake):
        OUT.mkdir(parents=True, exist_ok=True); (OUT / f"{ns}.md").write_text(f"# {ns}: {len(miss)} of {len(o)} ids missing, {len(nomake)} exist without the recipe the original has\n\n## Missing ids\n" + "\n".join(miss) + "\n\n## Exist, but nothing makes them (the original has a recipe)\n" + "\n".join(nomake) + "\n")
t = [sum(r[i] for r in rows) for i in range(1, 5)]
print(f"{len(rows)} mods: {t[0]} original items/blocks, {t[1]} missing ({100 * t[1] / t[0]:.1f}%); {t[2]} craftable in the original, {t[3]} of those exist here without any recipe")
for r in sorted(rows, key=lambda r: -(r[2] + r[4] / 3))[:int(os.environ.get("TOP", 70))]: print(f"{r[0]:32} ids {r[1]:5} missing {r[2]:5}  no recipe {r[4]:4}")
