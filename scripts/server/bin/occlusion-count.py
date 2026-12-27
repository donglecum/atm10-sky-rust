#!/usr/bin/env python3
"""occlusion-count.py: which blocks make `core.light` slow (time ~ number of distinct partial face shapes squared).
Reads the newest merged occlusion.nbt of atm10-next, prints distinct occlusion shapes per block."""
import collections, glob, os, struct, sys
D = max(glob.glob(os.path.expanduser("~/.local/share/horizon/instances/atm10-next/.horizon-cache/mod-content/*/occlusion.nbt")), key=os.path.getmtime)
b = open(D, "rb").read(); p = 0
def s():
    global p; n = b[p] << 8 | b[p + 1]; v = b[p + 2:p + 2 + n]; p += 2 + n; return v.decode()
F = {1: ">b", 2: ">h", 3: ">i", 4: ">q", 5: ">f", 6: ">d"}; Z = {1: 1, 2: 2, 3: 4, 4: 8, 5: 4, 6: 8}
def val(t):
    global p
    if t in F: v = struct.unpack_from(F[t], b, p)[0]; p += Z[t]; return v
    if t == 8: return s()
    if t in (7, 11, 12):
        n = struct.unpack_from(">i", b, p)[0]; w = {7: 1, 11: 4, 12: 8}[t]; v = struct.unpack_from(f">{n}{'biq'[(7, 11, 12).index(t)]}", b, p + 4); p += 4 + n * w; return v
    if t == 9:
        k = b[p]; n = struct.unpack_from(">i", b, p + 1)[0]; p += 5
        if k in F: v = struct.unpack_from(f">{n}{F[k][1]}", b, p); p += n * Z[k]; return v
        return [val(k) for _ in range(n)]
    d = {}
    while True:
        k = b[p]; p += 1
        if k == 0: return d
        n = s(); d[n] = val(k)
t = b[0]; p = 1; s(); R = val(t)
def show(o, d=0):
    if d > 4: return "..."
    if isinstance(o, dict): return {k: show(v, d + 1) for k, v in list(o.items())[:4]} | {"#": len(o)}
    if isinstance(o, (list, tuple)): return [show(v, d + 1) for v in o[:3]] + [f"#{len(o)}"]
    return o
if __name__ == "__main__":
    print(D)
    import json
    K = os.path.dirname(D); rd = json.load(open(K + "/render-definitions.json")); cs = R["cached_shapes"]; SH = R["shapes"]
    canon = {}
    def geo(i):
        if i not in canon: q = SH[i]; canon[i] = hash((q["x"], q["y"], q["z"], q["occupied"]) if "occupied" in q else (q["x"], q["y"], q["z"], q["discrete_min"], q["discrete_max"]))
        return canon[i]
    per = collections.defaultdict(set); occ = {}; states = collections.Counter()
    for name, r in rd.items():
        if not r["can_occlude"]: continue
        for st in r["states"]: per[name].add(geo(cs[st]) if cs[st] >= 0 else None); states[name] += 1
    ns = collections.defaultdict(set)
    for n, v in per.items(): ns[n.split(":")[0]] |= v
    print("distinct shapes of light-blocking blocks:", len(set().union(*per.values())))
    for n, v in sorted(ns.items(), key=lambda x: -len(x[1]))[:15]: print(f"{len(v):6} {n}")
    for n, v in sorted(per.items(), key=lambda x: -len(x[1]))[:40]: print(f"{len(v):6} {states[n]:6} states {n}")
    # only states that also say "use my shape for light" take part in the slow comparison
    import mmap, re
    f = open(K + "/gameplay-facts.json", "rb"); m = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)
    so = [x[1] == b"t" for x in re.finditer(rb'"shape_occlusion":(t|f)', m)]
    print("\nstates", len(so), "using their shape for light", sum(so))
    def faces(i):
        q = SH[i]; ax = [q["x"], q["y"], q["z"]]; n = [len(a) - 1 for a in ax]; out = set()
        if "occupied" not in q: return {("box", geo(i))}
        oc = q["occupied"]
        if len(oc) != n[0] * n[1] * n[2]: return {("odd", geo(i))}
        for a in range(3):
            u, w = [k for k in range(3) if k != a]
            for side in (0, n[a] - 1):
                edge = ax[a][0] if side == 0 else ax[a][-1]
                if edge not in (0, 4607182418800017408): continue
                g = []
                for iu in range(n[u]):
                    for iw in range(n[w]):
                        k = [0, 0, 0]; k[a] = side; k[u] = iu; k[w] = iw
                        if oc[(k[0] * n[1] + k[1]) * n[2] + k[2]]: g.append((ax[u][iu], ax[u][iu + 1], ax[w][iw], ax[w][iw + 1]))
                if g: out.add((a, hash(tuple(g))))
        return out
    fc = {}; pf = collections.defaultdict(set)
    for name, r in rd.items():
        for st in r["states"]:
            if so[st] and cs[st] >= 0:
                i = cs[st]
                if i not in fc: fc[i] = faces(i)
                pf[name] |= fc[i]
    A = set().union(*pf.values()); print("distinct faces compared:", len(A), "->", len(A) ** 2, "comparisons")
    only = collections.defaultdict(set); own = collections.Counter()
    for n, v in pf.items(): only[n.split(":")[0]] |= v
    seen = collections.Counter(x for v in only.values() for x in v)
    for n, v in sorted(only.items(), key=lambda x: -sum(seen[y] == 1 for y in x[1]))[:20]: print(f"{len(v):5} faces, {sum(seen[y] == 1 for y in v):5} only here  {n}:", *[f"{k.split(':')[1]} ({len(q)})" for k, q in sorted(((k, q) for k, q in pf.items() if k.startswith(n + ":")), key=lambda x: -len(x[1]))[:6]])
    base = set().union(*(v for k, v in pf.items() if k.startswith("minecraft:")))
    json.dump(sorted(k for k, v in pf.items() if v - base), open(os.path.expanduser("~/horizon/work/light-shapes.json"), "w"))
