#!/usr/bin/env python3
"""frame-by.py <client.folded> [min %]: tree of the render thread's inclusive time (functions above min % of all samples)."""
import sys, collections
M = float(sys.argv[2]) if len(sys.argv) > 2 else 1.5; n = 0
class N(dict): c = 0.0
R = N()
for l in open(sys.argv[1]):
    s, _, k = l.rstrip().rpartition(" "); k = float(k); n += k; d = R; seen = set()
    for f in s.split(";"):
        f = f.split("::{closure")[0]
        if f in seen: continue
        seen.add(f); d = d.setdefault(f, N()); d.c += k
def show(d, i):
    for f, x in sorted(d.items(), key=lambda q: -q[1].c):
        if 100 * x.c / n < M: break
        kids = sum(y.c for y in x.values()); one = [y for y in x.values() if y.c > .97 * x.c]
        if not one: print(f"{'  ' * i}{100 * x.c / n:5.1f}% {f[-110:]}  (self {100 * (x.c - kids) / n:.1f})")
        show(x, i + (0 if one else 1))
print("samples", n); show(R, 0)
