#!/usr/bin/env python3
"""check_float_ints.py: recipe numbers written as `1.0` whose key the mod's code reads with as_i64/as_u64: serde_json answers None for them and the recipe
is dropped without a word (Ex Deorum's hammer). Hints: read the place. Sky's recipes for the type (skypack) count too."""
import collections, glob, json, os, re
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../mods-src/"); F = collections.defaultdict(lambda: collections.defaultdict(list))
def go(v, t, f, k=""):
    if isinstance(v, dict): [go(x, t, f, q) for q, x in v.items() if q not in ("neoforge:conditions", "conditions")]
    elif isinstance(v, list): [go(x, t, f, k) for x in v]
    elif isinstance(v, float) and v == int(v): F[t][k].append(f)
mods = [d for d in glob.glob(R + "*/") + glob.glob(R + "_upstream/*/") if os.path.isdir(d + "src") and "/_jars" not in d]
for f in glob.glob(R + "skypack/data/**/recipe/**/*.json", recursive=True) + [f for d in mods for f in glob.glob(d + "data/*/recipe/**/*.json", recursive=True)]:
    try: d = json.load(open(f))
    except ValueError: continue
    if isinstance(d, dict) and not str(d.get("type", "minecraft:")).startswith(("minecraft:", "neoforge:")): go(d, d["type"], f)
n = 0
for d in mods:
    t = "\n".join(open(f, errors="ignore").read() for f in glob.glob(d + "src/**/*.rs", recursive=True))
    for ty, ks in sorted(F.items()):
        if f'"{ty}"' not in t: continue
        for k, fs in ks.items():
            m = re.search(rf'"{re.escape(k)}"\)[^;\n]{{0,90}}as_[iu]64\(\)[^;\n]*', t)
            if m and "as_f64" not in m[0]: n += 1; print(f"{os.path.relpath(d, R)} {ty}: \"{k}\" is written with a point in {len(fs)} files ({os.path.relpath(fs[0], R)}): {m[0][:110]}")
print(n, "places")
