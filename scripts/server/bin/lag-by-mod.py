#!/usr/bin/env python3
"""lag-by-mod.py <folded stacks> <ticks> : attribute server tick samples to the innermost mod crate on the stack."""
import collections, re, sys, pathlib
ids = {}
for p in (pathlib.Path.home() / ".local/share/horizon/instances/atm10-next/horizon-native-mods").glob("*.hmod"): ids[p.stem] = p.stem
SYS = {"horizon_client","horizon_world","horizon_core","horizon_items","horizon_mod_runtime","mod_vocab","mod_api","core","alloc","std","hashbrown","horizon_client_render","serde_json"}
tot = collections.Counter(); leaf = collections.defaultdict(collections.Counter); entry = collections.Counter(); n = 0
for l in open(sys.argv[1]):
    st, _, c = l.rstrip().rpartition(" ")
    c = float(c); n += c; fr = st.split(";"); mod = None
    for i, f in reversed(list(enumerate(fr))):
        for m in re.findall(r"(?:^|[<& (])(?:mut )?([a-z][a-z0-9_]*)::", f):
            k = m.removeprefix("mod_").removeprefix("horizon_")
            if m not in SYS and (k in ids or m in ids or m.startswith("mod_")): mod = k; break
        if mod: tot[mod] += c; leaf[mod][re.sub(r"<|>", "", " > ".join(x.split(" as ")[0][-60:] for x in fr[i:i + 2]))] += c; break
    if not mod: tot["(game itself)"] += c; leaf["(game itself)"][fr[-1][-90:]] += c
T = float(sys.argv[2]); scale = float(sys.argv[3]) / n if len(sys.argv) > 3 else 1
for m, c in tot.most_common(28): print(f"{c*scale:7.2f} ms/tick {100*c/n:5.1f}%  {m:26} {'; '.join(f'{k[:95]} {100*v/c:.0f}%' for k, v in leaf[m].most_common(2))}")
