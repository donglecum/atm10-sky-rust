#!/usr/bin/env python3
"""tick-by-mod.py <client.folded> <seconds>: the client tick's time per mod crate and per game function, in ms per tick (20 a second)."""
import collections, re, sys
rows = []; tot = 0
for l in open(sys.argv[1]):
    s, _, k = l.rstrip().rpartition(" "); f = [x.split("::{closure")[0] for x in s.split(";")]; rows.append((f, float(k))); tot += float(k)
sec = float(sys.argv[2]); ms = sec * 1000 / tot if tot else 0  # one sample in ms when the thread is always busy
names = collections.Counter()
for f, k in rows:
    for x in set(f): names[x] += k
roots = [n for n in names if re.search(r"Game::(tick|client_tick|run_ticks|tick_client|tick_once|advance_ticks)$", n)]
print("tick roots:", [(r, round(names[r] * ms / sec / 20, 2)) for r in roots][:8])
inside = [(f, k) for f, k in rows if any(r in f for r in roots)]; T = sum(k for _, k in inside)
print(f"samples {tot:.0f}, in ticks {T:.0f} = {T*ms/sec/20:.2f} ms per tick")
mod = collections.Counter(); fn = collections.Counter(); direct = collections.Counter()
for f, k in inside:
    m = next((x.split("::")[0] for x in reversed(f) if not re.match(r"(horizon_|core|alloc|std|mod_api|mod_vocab|<|hashbrown|serde|render$|client$|__|\[|parking|indexmap|smallvec|rayon)", x)), "(game)"); mod[m] += k
    for x in set(f): fn[x] += k
    i = max(j for j, x in enumerate(f) if x in roots); direct[f[i + 1] if i + 1 < len(f) else "(self)"] += k
c = lambda k: round(k * ms / sec / 20, 3)
print("== by mod:", ", ".join(f"{m} {c(k)}" for m, k in mod.most_common(30)))
print("== steps of the tick:"); [print(f"  {c(k):7.3f} {n[-110:]}") for n, k in direct.most_common(22)]
print("== functions (total):"); [print(f"  {c(k):7.3f} {n[-120:]}") for n, k in fn.most_common(60)]
