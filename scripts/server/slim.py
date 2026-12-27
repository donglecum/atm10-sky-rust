#!/usr/bin/env python3
"""slim.py <full instance dir> <slim instance dir>: make the pack start fast.

A native mod is unpacked to loose files, and on Windows every file is copied and virus-checked (377,000 files, minutes).
This moves assets/ and data/ of each native mod into ONE archive, <instance>/jars/<sha512>.jar, named by a [[jar]] row (Horizon's
own mechanism: docs reference/manifest.md, "Original Java jar layers"). Kept loose: horizon definitions, code, files the code includes.
Only changed mods are rewritten. Content-only mods (horizon-mods/) are read as archives already and are copied as they are."""
import concurrent.futures as cf, multiprocessing, hashlib, io, json, pathlib, re, shutil, sys, zipfile
full, slim = map(pathlib.Path, sys.argv[1:3]); state_f = slim / "slim-state.json"; T = (1980, 1, 1, 0, 0, 0); RULE = 4
state = json.loads(state_f.read_text()) if state_f.exists() else {}
for d in ("horizon-native-mods", "horizon-mods", "jars"): (slim / d).mkdir(parents=True, exist_ok=True)
def no_code(names, code):
    """A native mod whose only code is an empty `impl Hooks for Mod {}`: content that needs no compiling (and then no loose files at all)."""
    return bool(re.search(r"impl\s+(?:mod_api::)?Hooks\s+for\s+\w+\s*\{\s*\}", code)) and len(re.findall(r"impl\b[^{;]*\bfor\b", code)) == len(re.findall(r"impl\s+(?:mod_api::)?Hooks\s+for\b", code)) and "extern" not in code and not any(n.endswith("build.rs") for n in names)
def unused_giants(z, names, code):
    """Pictures of 384,000 pixels and more (guide pages in full HD, title panoramas) that nothing in the package names: the game puts EVERY picture on one
    sheet of 16384x16384 and, when that is full, makes all model pictures of all mods coarse (2026-12-26: 249.8 of 268 million pixels)."""
    r = set(); text = None
    for n in names:
        m = re.match(r"assets/[^/]+/textures/(.+)\.png$", n)
        if not m: continue
        with z.open(n) as h: b = h.read(24)
        if int.from_bytes(b[16:20], "big") * int.from_bytes(b[20:24], "big") < 384000: continue
        if text is None: text = code + "\n".join(z.read(x).decode("utf-8", "replace") for x in names if x.endswith((".json", ".snbt", ".toml", ".gui", ".xml", ".mdx", ".md")) and x.split("/")[0] in ("assets", "data"))
        d, _, stem = m[1].rpartition("/")
        last = d.split("/")[-1] + "/"
        if m[1] not in text and last + stem not in text and last not in code and not re.search(rf"\b{re.escape(stem)}\b", code): r.add(n)
    return r
def as_content(z, names):
    """The same package without its code part: [native] table, Cargo files and src/ left out."""
    t = z.read("horizon-mod.toml").decode().replace("\r\n", "\n")
    if "[[native." in t or "[[jar]]" in t: return None
    t = re.sub(r"(?ms)^\[native\]\n.*?(?=^\[|\Z)", "", t); b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as o:
        for n in names:
            if n == "horizon-mod.toml": put(o, n, t)
            elif n.split("/")[0] in ("assets", "data") or n in ("icon.png", "LICENSE", "README.md", "NOTICE"): put(o, n, z.read(n))
    return b.getvalue()
def put(z, name, data): i = zipfile.ZipInfo(name, T); i.compress_type = zipfile.ZIP_STORED if name.endswith((".png", ".ogg")) else zipfile.ZIP_DEFLATED; z.writestr(i, data)
def one(f):
    raw = f.read_bytes(); h = hashlib.sha256(raw).hexdigest(); old = state.get(f.stem)
    if old and old.get("rule") == RULE and old["full"] == h and (slim / ("horizon-mods" if old.get("content") else "horizon-native-mods") / f.name).exists() and (not old["jar"] or (slim / "jars" / old["jar"]).exists()): return f.stem, old, 0, False
    z = zipfile.ZipFile(io.BytesIO(raw)); names = [n for n in z.namelist() if not n.endswith("/")]
    code = "\n".join(z.read(n).decode("utf-8", "replace") for n in names if n.endswith(".rs"))
    big = unused_giants(z, names, code); names = [n for n in names if n not in big]
    if no_code(names, code) and (c := as_content(z, names)):
        (slim / "horizon-mods" / f.name).write_bytes(c); return f.stem, {"full": h, "jar": None, "loose": 0, "moved": len(names), "content": True, "rule": RULE}, len(names), True
    inc = {re.sub(r"^(\.\./)+", "", m) for m in re.findall(r'include_(?:str|bytes)!\(\s*(?:concat!\(\s*env!\("CARGO_MANIFEST_DIR"\)\s*,\s*)?"/?([^"]+)"', code)}
    def loose(n):
        p = n.split("/")
        return p[0] not in ("assets", "data") or len(p) < 3 or p[2] == "horizon" or n in inc or p[1] == "horizon"
    move = sorted(n for n in names if not loose(n)); jar = None; toml = z.read("horizon-mod.toml").decode().replace("\r\n", "\n")
    if move:
        b = io.BytesIO()
        with zipfile.ZipFile(b, "w") as j:
            for n in move: put(j, n, z.read(n))
        d = b.getvalue(); s = hashlib.sha512(d).hexdigest(); jar = s + ".jar"; (slim / "jars" / jar).write_bytes(d)
        toml = toml.rstrip() + f'\n\n# Its textures, models, names, recipes... in one archive, so the game starts fast (scripts/server/slim.py).\n[[jar]]\nid = "{f.stem}_files"\nversion = "1"\nsha512 = "{s}"\n'
    # atm10_turbo's `packed_files` mixin reads these from the one archive (the package id is the folder the game looks in)
    own = [n for n in names if loose(n) and n.split("/")[0] in ("assets", "data")]; pid = re.search(r'(?m)^id\s*=\s*"([^"]+)"', toml)[1]
    o = io.BytesIO()
    with zipfile.ZipFile(o, "w") as w:
        for n in names:
            if n == "horizon-mod.toml": put(w, n, toml)
            elif loose(n) and (not own or n in inc or n.split("/")[0] not in ("assets", "data")): put(w, n, z.read(n))
        if own:
            b2 = io.BytesIO()
            with zipfile.ZipFile(b2, "w") as q:
                for n in own: put(q, n, z.read(n))
            put(w, f"assets/{pid}/own_files.zip", b2.getvalue())
    (slim / "horizon-native-mods" / f.name).write_bytes(o.getvalue())
    return f.stem, {"full": h, "jar": jar, "loose": len(names) - len(move) - len(own) + 1, "moved": len(move), "rule": RULE}, len(move), True
src = sorted((full / "horizon-native-mods").glob("*.hmod")); new = {}; ch = []
with cf.ProcessPoolExecutor(6, mp_context=multiprocessing.get_context("fork")) as ex:
    for k, st, _, changed in ex.map(one, src): new[k] = st; ch += [k] if changed else []
for f in (slim / "horizon-native-mods").glob("*.hmod"):
    if f.stem not in new or new[f.stem].get("content"): f.unlink()
for f in (full / "horizon-mods").glob("*.hmod"): shutil.copy2(f, slim / "horizon-mods" / f.name)
have = {f.name for f in (full / "horizon-mods").glob("*.hmod")} | {k + ".hmod" for k, v in new.items() if v.get("content")}
for f in (slim / "horizon-mods").glob("*.hmod"):
    if f.name not in have: f.unlink()
used = {s["jar"] for s in new.values()}; mark = {s["jar"] for s in state.values() if s["jar"]} - used
for j in mark: (slim / "jars" / j).unlink(missing_ok=True)
state_f.write_text(json.dumps(new, indent=1))
print("no code, packed whole:", " ".join(k for k, v in new.items() if v.get("content")))
print(f"{len(ch)} mods changed; loose files {sum(s['loose'] for s in new.values())}, packed {sum(s['moved'] for s in new.values())}")
