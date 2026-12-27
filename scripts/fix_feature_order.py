#!/usr/bin/env python3
"""fix_feature_order.py [--apply]: find and repair biome feature order conflicts ("feature order cycle found" at world start).

Every biome lists its features in an order, and all biomes of a world must agree with each other. Vanilla wins: when a mod's
biome has two vanilla features the other way round, the two are swapped. Looks at all atm10-next packages, ~/horizon/pending
and the matching source folders (~/hzn/<id>). Prints whatever cycle is left over."""
import collections, glob, json, os, re, sys, zipfile
H = os.path.expanduser("~"); T = H + "/.local/share/horizon/instances/atm10-next/"; APPLY = "--apply" in sys.argv
JAR = H + "/.local/share/horizon-launcher/versions/nightly-2026-12-23-fe2aeab/.local/minecraft/26.4.1/jars/server-game.jar"
PAT = re.compile(r"(?:^|/)data/([^/]+)/worldgen/biome/(.+)\.json$")
full = lambda x: x if isinstance(x, str) and ":" in x else "minecraft:" + x if isinstance(x, str) else json.dumps(x, sort_keys=True)
def steps(d): return [[s] if isinstance(s, str) else s for s in d.get("features", [])]
OFF = {l.split(":")[0][4:] for l in open(T + "horizon-mods.txt") if l.strip().endswith(":false")}
biomes, van = {}, {}
with zipfile.ZipFile(JAR) as z:
    for n in z.namelist():
        if m := PAT.search(n): van[f"{m[1]}:{m[2]}"] = biomes[f"{m[1]}:{m[2]}"] = json.loads(z.read(n))
before = collections.defaultdict(set)                                     # step -> vanilla pairs in vanilla order
for d in van.values():
    for i, s in enumerate(steps(d)):
        s = list(map(full, s)); before[i] |= {(a, b) for k, a in enumerate(s) for b in s[k + 1:]}
def repair(d):
    ch = 0
    for i, s in enumerate(d.get("features", [])):
        if not isinstance(s, list): continue
        for _ in range(len(s) ** 2):
            hit = next(((a, b) for a in range(len(s)) for b in range(a + 1, len(s)) if (full(s[b]), full(s[a])) in before[i] and (full(s[a]), full(s[b])) not in before[i]), None)
            if not hit: break
            s[hit[0]], s[hit[1]] = s[hit[1]], s[hit[0]]; ch += 1
    return ch
pk = {}
for p in sorted(glob.glob(T + "horizon-*mods/*.hmod")) + sorted(glob.glob(H + "/horizon/pending/*.hmod")): pk[os.path.basename(p)] = pk.get(os.path.basename(p), []) + [p]
for name, ps in pk.items():
    if name[:-5] in OFF: continue
    for p in ps:
        with zipfile.ZipFile(p) as z: files = [(n, z.read(n)) for n in z.namelist() if not n.endswith("/")]
        n_ch = 0
        for i, (n, b) in enumerate(files):
            if m := PAT.search(n):
                if n.startswith("tags/"): continue
                d = json.loads(b); c = repair(d); biomes[f"{m[1]}:{m[2]}"] = d
                if c:
                    n_ch += 1; files[i] = (n, json.dumps(d, indent=2).encode())
                    for q in glob.glob(f"{H}/hzn/{name[:-5]}/{n}") + glob.glob(f"{H}/hzn/{name[:-5]}/content/carry/{n}"):
                        if APPLY: open(q, "wb").write(files[i][1] + b"\n")
        if n_ch:
            print(name, n_ch, "biomes", "repaired" if APPLY else "need repair")
            if APPLY:
                with zipfile.ZipFile(p + ".t", "w", zipfile.ZIP_DEFLATED) as z:
                    for n, b in files: z.writestr(zipfile.ZipInfo(n), b, zipfile.ZIP_DEFLATED)
                os.replace(p + ".t", p)
# what is left (strongly connected groups over all biomes)
sys.setrecursionlimit(10 ** 6); g = collections.defaultdict(dict)
for name, d in sorted(biomes.items()):
    prev = None
    for i, s in enumerate(steps(d)):
        for x in s:
            k = (i, full(x)); g[k]
            if prev: g[prev].setdefault(k, name)
            prev = k
idx, low, st, on, left = {}, {}, [], set(), 0
def visit(u):
    global left
    idx[u] = low[u] = len(idx); st.append(u); on.add(u)
    for w in list(g[u]):
        if w not in idx: visit(w); low[u] = min(low[u], low[w])
        elif w in on: low[u] = min(low[u], idx[w])
    if low[u] == idx[u]:
        c = []
        while True:
            w = st.pop(); on.discard(w); c.append(w)
            if w == u: break
        if len(c) > 1 or u in g[u]:
            left += 1; print("CYCLE", *[f"\n   {a} -> {b}  in {g[a][b]}" for a in c for b in g[a] if b in c][:30])
for u in list(g):
    if u not in idx: visit(u)
print(len(biomes), "biomes,", left, "cycles left"); sys.exit(1 if left else 0)
