#!/usr/bin/env python3
"""stale_in_pack.py <instance> [pending]: does the pack hold the code that was staged? Compares the Rust sources inside every staged
package with those inside the same package of the instance. Exit 1 if the pack holds another (older) version: on 2026-12-31 two packs
went out with a day-old ftbquests and skyblockbuilder, because pinned copies won over the staged ones."""
import glob, hashlib, os, sys, zipfile
I = sys.argv[1]; P = sys.argv[2] if len(sys.argv) > 2 else os.path.expanduser("~/horizon/pending")
# book_bundle: Sky's quest book differs from the base pack's; entity_rows and the two lines naming it are added while the pack is made
SKIP = {"src/book_bundle.rs", "src/entity_rows.rs"}
def src(p):
    with zipfile.ZipFile(p) as z: return {n: hashlib.sha1(b"\n".join(l for l in z.read(n).split(b"\n") if b"entity_rows" not in l)).hexdigest() for n in z.namelist() if n.startswith("src/") and n.endswith(".rs") and n not in SKIP}
def old(a, b): return sorted(n for n in a.keys() | b.keys() if a.get(n) != b.get(n))
have = {os.path.basename(p): p for d in ("horizon-mods", "horizon-native-mods") for p in glob.glob(f"{I}/{d}/*.hmod")}
bad = same = nosrc = 0; absent = []
for p in sorted(glob.glob(P + "/*.hmod")) + sorted(glob.glob(P + "/sky/*.hmod")):
    m = os.path.basename(p)
    if m.startswith("zz_"): continue  # written anew for every pack
    if m not in have: absent.append(m[:-5]); continue
    a, b = src(p), src(have[m])
    if not a or not b: nosrc += 1; continue
    if d := old(a, b): bad += 1; print("OLD IN THE PACK:", p[len(P) + 1:], f"{len(d)} files differ:", ", ".join(d[:4]))
    else: same += 1
print(f"{same} staged packages are in the pack as staged, {bad} are not, {nosrc} without sources; not in this pack: {len(absent)}"); sys.exit(bool(bad))
