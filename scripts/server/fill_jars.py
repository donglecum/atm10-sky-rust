#!/usr/bin/env python3
"""fill_jars.py <instance> [<other instance> ...]: every picture archive a package borrows must lie in <instance>/jars.

A package's horizon-mod.toml names it as [[jar]] sha512 = "...". A missing one is linked from the other instances
(default: atm10, atm10-next, atm10-to-the-sky) after its sum is checked. Exit 1 when one is found nowhere:
the game would leave that mod out, or show it without pictures.
"""
import hashlib, os, sys, tomllib, zipfile
from pathlib import Path

inst = Path(sys.argv[1])
if not (inst / "horizon-native-mods").is_dir():
    sys.exit(f"fill_jars: {inst} has no horizon-native-mods folder")
root = Path.home() / ".local/share/horizon/instances"
others = [Path(a) for a in sys.argv[2:]] or [root / n for n in ("atm10", "atm10-next", "atm10-to-the-sky")]

wanted, read = {}, 0
for folder in ("horizon-native-mods", "horizon-mods"):
    for f in sorted((inst / folder).glob("*.hmod")):
        try:
            with zipfile.ZipFile(f) as z:
                m = tomllib.loads(z.read("horizon-mod.toml").decode())
        except KeyError:
            continue
        read += 1
        jars = m.get("jar", [])
        for j in jars if isinstance(jars, list) else [jars]:
            if j.get("sha512"):
                wanted.setdefault(j["sha512"].lower(), []).append(f.stem)

jars, filled, lost = inst / "jars", 0, []
jars.mkdir(exist_ok=True)
for sha, users in sorted(wanted.items(), key=lambda x: x[1]):
    if (jars / f"{sha}.jar").exists():
        continue
    for o in others:
        src = o / "jars" / f"{sha}.jar"
        if src.is_file() and hashlib.sha512(src.read_bytes()).hexdigest() == sha:
            try:
                os.link(src, jars / src.name)
            except OSError:
                (jars / src.name).write_bytes(src.read_bytes())
            filled += 1
            print(f"fill_jars: {', '.join(users)}: archive {sha[:8]} taken from {o.name}")
            break
    else:
        lost.append(f"{', '.join(users)} ({sha[:8]})")
print(f"fill_jars: {read} packages, {len(wanted)} archives, {filled} filled in, {len(lost)} missing")
if lost:
    sys.exit("fill_jars: NOT FOUND: " + "; ".join(lost))
