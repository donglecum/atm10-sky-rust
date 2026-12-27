#!/usr/bin/env python3
"""start-report.py <trace.jsonl> [min seconds]: the start's steps by time, as a tree per thread (self time shown)."""
import json, sys, collections
M = float(sys.argv[2]) if len(sys.argv) > 2 else 1.5; T = collections.defaultdict(list); names = {}
for l in open(sys.argv[1], errors="replace"):
    l = l.strip().rstrip(",")
    try: e = json.loads(l)
    except ValueError: continue
    if e.get("ph") == "M": names[e.get("tid")] = e.get("args", {}).get("name")
    elif e.get("ph") == "X": T[e.get("tid")].append((e["ts"] / 1e6, e.get("dur", 0) / 1e6, e["name"]))
    elif e.get("ph") == "i": print(f"mark {e['ts']/1e6:7.1f}s {e['name']} {str(e.get('args',''))[:90]}")
for t, ev in T.items():
    ev = sorted((x for x in ev if x[1] >= M), key=lambda x: (x[0], -x[1]))
    if not ev: continue
    print(f"== {names.get(t, t)}"); st = []
    for s, d, n in ev:
        while st and s >= st[-1] - 1e-6: st.pop()
        print(f"{s:7.1f}s {'  ' * len(st)}{d:6.1f}s {n}"); st.append(s + d)
