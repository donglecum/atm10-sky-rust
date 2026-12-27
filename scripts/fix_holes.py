#!/usr/bin/env python3
"""fix_holes.py <list from check_holes.py> [--skip a,b] [--apply]: sets "occludes": false for the listed blocks, in the mod's source (committed there, only these files)
and in a copy of the package in ~/horizon/pending (install-pending puts it into the pack and keeps the old one). Skips mods that already wait in pending."""
import json, pathlib, re, subprocess, sys, zipfile
A = sys.argv[1:]; H = pathlib.Path.home(); S = pathlib.Path(__file__).resolve().parent.parent / "mods-src"; T = H / ".local/share/horizon/instances/atm10-next"; P = H / "horizon/pending"
SKIP = set(A[A.index("--skip") + 1].split(",")) if "--skip" in A else set(); GO = "--apply" in A
def put(b):
    t = b.decode("utf-8-sig"); d = json.loads(t, strict=False)
    if (d.get("properties") or {}).get("occludes") is False: return b
    if (d.get("properties") or {}).get("occludes") is True:
        r = re.sub(r'"occludes"\s*:\s*true', '"occludes": false', t, count=1); w = json.loads(r, strict=False); d["properties"]["occludes"] = False; assert w == d; return r.encode()
    if "properties" not in d: r = re.sub(r"\{", '{\n  "properties": {"occludes": false},', t, count=1)
    else: r = re.sub(r'("properties"\s*:\s*\{)(\s*)(\}?)', lambda m: m[1] + '"occludes": false' + ("}" if m[3] else "," + m[2]), t, count=1)
    w = json.loads(r, strict=False); assert w["properties"].pop("occludes") is False
    if "properties" not in d: w.pop("properties")
    assert w == d, "more than one thing changed"
    return r.encode()
for l in open(A[0]):
    m = re.match(r"(\S+) \(\d+\): (.*)", l)
    if not m or m[1] in SKIP: continue
    mod = m[1]; want = {f"data/{i.split(':')[0]}/horizon/block/{i.split(':', 1)[1]}.json" for i in m[2].split()}
    if (P / f"{mod}.hmod").exists(): print(mod, "waits in pending: left alone"); continue
    pk = next(p for p in T.glob(f"horizon-*mods/{mod}.hmod"))
    src = [d for d in (S / mod, S / "_upstream" / mod, S / mod.removesuffix("_horizon"), S / "_upstream" / mod.removesuffix("_horizon")) if (d / "horizon-mod.toml").exists() and (d / ".git").exists()]
    done = []
    if src:
        for w in sorted(want):
            f = src[0] / w
            if not f.exists() or subprocess.run(["git", "status", "--porcelain", "--", w], cwd=src[0], capture_output=True, text=True).stdout.strip(): continue
            n = put(f.read_bytes())
            if n != f.read_bytes(): done.append(w); GO and f.write_bytes(n)
        if done and GO:
            g = lambda *a: subprocess.run(["git", *a], cwd=src[0], capture_output=True, text=True)
            an, ae = g("log", "-1", "--format=%an").stdout.strip(), g("log", "-1", "--format=%ae").stdout.strip()
            r = g("-c", f"user.name={an}", "-c", f"user.email={ae}", "commit", "-qm", "Blocks that are no full cube no longer hide the floor under them\n\nCo-Authored-By: Claude Code <noreply@anthropic.com>", "--", *done)
            if r.returncode: print("COMMIT", mod, r.stderr[:200])
    n = 0
    with zipfile.ZipFile(pk) as z:
        out = [(i, put(z.read(i)) if i.filename in want else z.read(i)) for i in z.infolist()]
        n = sum(1 for i, b in out if i.filename in want and b != z.read(i))
    if GO:
        tmp = P / f".{mod}.tmp"
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as o:
            for i, b in out: o.writestr(i, b)
        tmp.rename(P / f"{mod}.hmod")
    print(f"{mod}: package {n}, source {len(done)}{'' if src else ' (no source here)'}")
