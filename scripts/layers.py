#!/usr/bin/env python3
"""layers.py: layers of the block texture array per package (one per animation frame), biggest first; limit 32,768 for the whole pack. Reads atm10-next + pending."""
import collections, io, pathlib, re, struct, zipfile
H = pathlib.Path.home(); I = H / ".local/share/horizon/instances/atm10-next"; n = collections.Counter(); anim = collections.Counter(); seen = {}
P = {p.name: p for p in I.glob("horizon-*mods/*.hmod")}; P.update({p.name: p for p in (H / "horizon/pending").glob("*.hmod")})
for name, p in sorted(P.items()):
    with zipfile.ZipFile(p) as z:
        names = set(z.namelist())
        for f in names:
            m = re.fullmatch(r"assets/([^/]+)/textures/block/(.+)\.png", f)
            if not m or f in seen: continue
            seen[f] = 1; w, h = struct.unpack(">II", z.open(f).read(24)[16:24]); frames = max(1, h // w) if f + ".mcmeta" in names and w else 1
            n[name[:-5]] += frames; anim[name[:-5]] += frames - 1
print(sum(n.values()), "layers (files under textures/block; the game adds a few hundred of vanilla's and of models that point elsewhere)")
for k, v in n.most_common(40): print(f"{v:6} {anim[k]:6} of them animation frames  {k}")
