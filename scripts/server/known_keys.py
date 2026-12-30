#!/usr/bin/env python3
"""known_keys.py <instance> --learn <file>   |   known_keys.py <package.hmod> <file>
The game refuses a whole package for one field it does not know. --learn writes down every field the packages of an instance that OPENED use
(per kind of file, two levels deep); the second form names fields of a package nobody has used before (exit 1)."""
import collections, io, json, pathlib, re, sys, zipfile
KIND = re.compile(r"data/[^/]+/horizon/([^/]+)/.+\.json$")
def fields(data):
    z = zipfile.ZipFile(io.BytesIO(data))
    for n in z.namelist():
        if n.endswith("own_files.zip"): yield from fields(z.read(n))
        elif m := KIND.match(n):
            d = json.loads(z.read(n))
            for k, v in d.items() if isinstance(d, dict) else ():
                yield m[1], k, n
                if isinstance(v, dict): yield from ((m[1], f"{k}.{s}", n) for s in v)
def main():
    if "--learn" in sys.argv:
        c = collections.defaultdict(set); i = pathlib.Path(sys.argv[1])
        for f in (*i.glob("horizon-mods/*.hmod"), *i.glob("horizon-native-mods/*.hmod")):
            for kind, k, _ in fields(f.read_bytes()): c[kind].add(k)
        for kind, l in c.items():  # a free list of names (states, slots ...) is no list of fields
            n = collections.Counter(k.split(".")[0] for k in l if "." in k)
            for k in [k for k in l if "." in k and n[k.split(".")[0]] > 40]: l.discard(k); l.add(k.split(".")[0] + ".*")
        json.dump({k: sorted(v) for k, v in sorted(c.items())}, open(sys.argv[3], "w"), indent=0); print({k: len(v) for k, v in c.items()}); return
    c = json.load(open(sys.argv[2])); new = {}
    for kind, k, n in fields(pathlib.Path(sys.argv[1]).read_bytes()):
        l = c.get(kind, ()); top = k.split(".")[0]
        if k not in l and top + ".*" not in l and top not in ("state_properties", "values"): new.setdefault((kind, k), n)
    for (kind, k), n in new.items(): print(f"field never used before in {kind}: {k} ({n})")
    sys.exit(bool(new))
main()
