#!/usr/bin/env python3
"""fix_tag_refs.py [--apply]: read "Couldn't load tag X as it is missing following references: .." from the newest complete start log
and mark those entries optional ({"id": .., "required": false}) in the installed atm10-next packages and our sources. One missing
required entry empties the whole tag: ae2:fluix_researcher in minecraft:acquirable_job_site left every villager without a job."""
import collections, glob, json, os, re, sys, zipfile
H = os.path.expanduser("~"); A = "--apply" in sys.argv; miss = collections.defaultdict(set)
logs = sorted(glob.glob(H + "/.local/share/horizon-launcher/run-records/*/stderr.log"), key=os.path.getmtime, reverse=True)
log = next(open(l, errors="replace").read() for l in logs if "resources loaded in" in open(l, errors="replace").read())
for m in re.finditer(r"Couldn't load tag (\S+) as it is missing following references: ([^\n]*)", log): miss[m[1]] |= {x.strip() for x in m[2].split(",") if ":" in x}
print(len(miss), "tags with missing entries")
def fix(d, bad):
    c = 0
    for i, v in enumerate(d.get("values", [])):
        k = v if isinstance(v, str) else v.get("id")
        if k and (k if ":" in k else "minecraft:" + k) in bad and not (isinstance(v, dict) and v.get("required") is False): d["values"][i] = {"id": k, "required": False}; c += 1
    return c
def one(n, b):
    m = re.search(r"(?:^|/)data/([^/]+)/tags/(.+)\.json$", n)
    if not m: return None
    rest = m[2].split("/")
    bad = set().union(*(miss.get(f"{m[1]}:{'/'.join(rest[i:])}", set()) for i in range(1, len(rest))))
    if not bad: return None
    d = json.loads(b); return json.dumps(d, indent=2).encode() + b"\n" if fix(d, bad) else None
for p in glob.glob(H + "/.local/share/horizon/instances/atm10-next/horizon-*mods/*.hmod"):
    with zipfile.ZipFile(p) as z:
        ch = {n: r for n in z.namelist() if "/tags/" in n and (r := one(n, z.read(n)))}
        if not ch: continue
        f = [(n, ch.get(n) or z.read(n)) for n in z.namelist() if not n.endswith("/")]
    mid = os.path.basename(p)[:-5]; print(mid, sorted(ch))
    if A:
        with zipfile.ZipFile(p + ".t", "w", zipfile.ZIP_DEFLATED) as z:
            for n, b in f: z.writestr(zipfile.ZipInfo(n), b, zipfile.ZIP_DEFLATED)
        os.replace(p + ".t", p)
        for s in ("", "_upstream/"):
            for n, b in ch.items():
                q = f"{H}/hzn/{s}{mid}/{n}"
                if os.path.exists(q): open(q, "wb").write(b)
