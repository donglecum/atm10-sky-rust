#!/usr/bin/env python3
"""config.py <instance>...: Sky's settings files (~/horizon/work/sky/config) for every mod of ours into the instances' config folder; a file that was
there and differs is kept once in ~/horizon/replaced/config-<instance>/. Without them our mods run with ATM10's or the original's own values."""
import filecmp, os, shutil, sys
H = os.path.expanduser("~"); S = H + "/horizon/work/sky/config"; I = H + "/.local/share/horizon/instances/"; n = 0; skip = set()
ids = {l.strip()[4:].rsplit(":", 1)[0] for l in open(I + "atm10-next/horizon-mods.txt") if l.startswith("mod.")} | {
    "ae2", "appleskin", "brandon3055", "create", "enchdesc", "extremereactors", "ftbultimine", "jade", "jei", "occultism",
}
for r, _, fs in os.walk(S):
    for f in fs:
        p = os.path.join(r, f); rel = os.path.relpath(p, S); top = rel.split("/")[0].lower()
        if not any(top == i or top.startswith((i + "-", i + ".")) for i in ids): skip.add(top); continue
        for inst in sys.argv[1:]:
            t = I + inst + "/config/" + rel
            if os.path.exists(t):
                if filecmp.cmp(p, t, False): continue
                b = f"{H}/horizon/replaced/config-{inst}/{rel}"; os.makedirs(os.path.dirname(b), exist_ok=True); os.path.exists(b) or shutil.copy2(t, b)
            os.makedirs(os.path.dirname(t), exist_ok=True); shutil.copy2(p, t); n += 1
print(n, "files copied; no mod of ours for:", " ".join(sorted(skip)))
