#!/usr/bin/env python3
"""unstaged.py [pack folder]: mods whose committed src/ is not what the next pack build would use (pending, else the pack folder).
behind N = the package is commit N back, so staging HEAD loses nothing; NO COMMIT = the package holds code no commit has: compare by hand."""
import collections, concurrent.futures as cf, glob, hashlib, os, re, subprocess, sys, time, zipfile
H = os.path.expanduser("~"); PACK = sys.argv[1] if len(sys.argv) > 1 else H + "/horizon/work/sky-combined/full/horizon-native-mods"
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "mods-src")
def git(d, *a): return subprocess.run(["git", "-C", d, *a], capture_output=True, text=True).stdout
def tree(d, rev):  # path below the mod folder -> blob
    out = {}
    for line in git(d, "ls-tree", "-r", rev, "--", "src").splitlines():
        meta, path = line.split("\t", 1)
        if path.endswith(".rs"): out[path] = meta.split()[2]
    return out
def blob(b): return hashlib.sha1(b"blob %d\0" % len(b) + b).hexdigest()
def one(mod, dirs):
    f = next((p for p in (f"{H}/horizon/pending/{mod}.hmod", f"{PACK}/{mod}.hmod") if os.path.exists(p)), None)
    if not f: return None
    z = zipfile.ZipFile(f); have = {}
    for n in z.namelist():
        if n.startswith("src/") and n.endswith(".rs"): b = z.read(n); have[n] = {blob(b), blob(b.replace(b"\r\n", b"\n"))}
    best = None
    for d in dirs:
        def off(rev): t = tree(d, rev); return [p for p in t if t[p] not in have.get(p, ())]
        first = off("HEAD")
        if not first: return None
        revs = git(d, "log", "--format=%H", "-60", "--", "src").split(); back = next((i for i, r in enumerate(revs) if i and not off(r)), None)
        row = (back is None, len(first), mod, "pending" if "/pending/" in f else "pack", time.strftime("%m-%d %H:%M", time.localtime(os.path.getmtime(f))), back, d, git(d, "log", "-1", "--format=%ci %h %s", "--", "src").strip())
        best = min(best, row) if best else row
    return best
mods = collections.defaultdict(list)
for toml in glob.glob(ROOT + "/*/horizon-mod.toml") + glob.glob(ROOT + "/*/*/horizon-mod.toml"):
    d = os.path.dirname(toml)
    if os.path.basename(os.path.dirname(d)) not in ("mods-src", "_upstream"): continue  # old copies (_rebuild, _relink2) hid newer commits
    m = re.search(r'^id\s*=\s*"([^"]+)"', open(toml, encoding="utf-8").read(), re.M)
    if m: mods[m[1]].append(d)
with cf.ThreadPoolExecutor(6) as ex: rows = sorted(r for r in ex.map(lambda kv: one(*kv), mods.items()) if r)
print(len(mods), "mods with source,", len(rows), "differ")
for no, n, mod, where, when, back, d, last in rows: print(f"{mod:24s} {where:7s} {when} {'NO COMMIT' if no else f'behind {back}':9s} {n:3d} files | {last[:16]} {last[26:104]}")
