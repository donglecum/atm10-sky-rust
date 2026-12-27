#!/usr/bin/env python3
"""states.py [mod]: block states per package (limit 1,048,576 for the whole pack), and the blocks with the most; reads atm10-next + pending."""
import collections, json, pathlib, re, sys, zipfile
H = pathlib.Path.home(); I = H / ".local/share/horizon/instances/atm10-next"
VAN = {k: v.get("properties", {}) for k, v in json.loads((H / ".local/share/horizon-launcher/versions/nightly-2026-12-23-fe2aeab/.local/datagen/out/reports/blocks.json").read_text()).items()}
P = {p.name: p for p in I.glob("horizon-*mods/*.hmod")}; P.update({p.name: p for p in (H / "horizon/pending").glob("*.hmod")}); tot = collections.Counter(); per = []
for name, p in P.items():
    if len(sys.argv) > 1 and name[:-5] not in sys.argv[1:]: continue
    with zipfile.ZipFile(p) as z:
        for f in z.namelist():
            if not re.fullmatch(r"data/[^/]+/horizon/block/.+\.json", f): continue
            try: d = json.loads(z.read(f))
            except ValueError: continue
            pr = {k: len(v) for k, v in VAN.get(d.get("template") or "", {}).items()}
            for k, v in (d.get("state_properties") or {}).items(): pr[k] = len(v.get("values") or [0, 1]) if v.get("type") not in ("int", "integer") else v.get("max", 15) - v.get("min", 0) + 1
            n = 1
            for c in pr.values(): n *= c
            tot[name[:-5]] += n; per.append((n, name[:-5], f.split("/block/")[1][:-5], pr))
print(sum(tot.values()), "states by files"); [print(v, k) for k, v in tot.most_common(14)]
for n, m, b, pr in sorted(per, key=lambda r: -r[0])[:40]: print(n, m, b, pr)
