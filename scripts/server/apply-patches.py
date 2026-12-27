#!/usr/bin/env python3
"""apply-patches.py <instance>: put our patched registry natives (mods-src/_relink2, D-015/D-017) into the instance.
Replaces only files the package already has; refuses when the package is another version than the one patched."""
import pathlib, re, sys, zipfile
root = pathlib.Path(__file__).resolve().parents[2] / "mods-src/_relink2"
inst = pathlib.Path.home() / ".local/share/horizon/instances" / sys.argv[1] / "horizon-native-mods"
ver = lambda b: re.search(rb'^version\s*=\s*"([^"]+)"', b, re.M).group(1).decode()
for m in sorted(p for p in root.iterdir() if (p / "horizon-mod.toml").is_file()):
    pkg = inst / f"{m.name}.hmod"
    if not pkg.exists(): print(m.name, "not installed"); continue
    with zipfile.ZipFile(pkg) as z: files = [(n, z.read(n)) for n in z.namelist()]
    old, new = ver(dict(files)["horizon-mod.toml"]), ver((m / "horizon-mod.toml").read_bytes())
    if old == new: print(m.name, new, "already patched"); continue
    if new.split("+")[0] != old: print(m.name, f"SKIPPED: installed {old}, patch is for {new}: review the patch again"); continue
    with zipfile.ZipFile(pkg.with_suffix(".tmp"), "w", zipfile.ZIP_DEFLATED) as z:
        for n, b in files:
            p = m / n
            z.writestr(zipfile.ZipInfo(n), p.read_bytes().replace(b"\r\n", b"\n") if p.is_file() and not n.startswith("assets/") else b, zipfile.ZIP_DEFLATED)
    pkg.with_suffix(".tmp").replace(pkg); print(m.name, old, "->", new)
