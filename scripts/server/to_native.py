#!/usr/bin/env python3
"""Turn our wasm .hmod packages into native ones (same source, `[native]` instead of `[wasm]`).

to_native.py <out folder> <wasm .hmod>...

Source under mods-src/<id>/src wins over the package's copy when that folder exists, except for ids
given with --package-src. The launcher compiles the result with `native-build`.
"""
import argparse, pathlib, re, zipfile

PIN = "fe2aeab55844548807f4d4569ef6d4eae54906b1"
MIXINS = "e59da9094f0c2fdda6c627fe9eff22dec6a906f0"  # the pin every registry native at PIN carries
ROOT = pathlib.Path(__file__).resolve().parents[2] / "mods-src"


def convert(package: pathlib.Path, out: pathlib.Path, package_src: set[str]) -> str:
    with zipfile.ZipFile(package) as z:
        files = {n: z.read(n) for n in z.namelist() if not n.endswith("/")}
    for text in ("horizon-mod.toml", "Cargo.toml"):
        files[text] = files[text].replace(b"\r\n", b"\n")
    manifest = files["horizon-mod.toml"].decode()
    mod_id = re.search(r'^id\s*=\s*"([^"]+)"', manifest, re.M).group(1)
    if "[wasm]" not in manifest:
        raise SystemExit(f"{package.name}: no [wasm] in its manifest, not a wasm mod")
    files.pop("mod.wasm", None)
    # Every [wasm...] table up to the next table or the end.
    manifest = re.sub(r"(?ms)^\[wasm[^\]]*\]\n.*?(?=^\[(?!wasm)|\Z)", "", manifest).rstrip()
    manifest += f'\n\n[native]\ngame = "26.4.1"\nhorizon = "{PIN}"\nmixins = "{MIXINS}"\n'
    files["horizon-mod.toml"] = manifest.encode()

    source = ROOT / mod_id / "src"
    note = "package source"
    if source.is_dir() and mod_id not in package_src:
        files = {n: b for n, b in files.items() if not n.startswith("src/")}
        for p in sorted(source.rglob("*")):
            if p.is_file():
                files["src/" + p.relative_to(source).as_posix()] = p.read_bytes()
        files["Cargo.toml"] = (source.parent / "Cargo.toml").read_bytes().replace(b"\r\n", b"\n")
        note = "mods-src"
    # Test-only dependencies: the launcher refuses their `testing` feature (E_NATIVE_FEATURES).
    cargo = re.sub(r"(?ms)^\[(?:dev-dependencies|workspace)[^\]]*\]\n.*?(?=^\[|\Z)", "", files["Cargo.toml"].decode())
    files["Cargo.toml"] = cargo.encode()
    # Only mods with registry dependencies carry a lock.
    deps = re.search(r"(?ms)^\[dependencies\]\n(.*?)(?=^\[|\Z)", files["Cargo.toml"].decode() + "\n")
    deps = deps.group(1) if deps else ""
    names = [l.split("=")[0].strip() for l in deps.splitlines() if "=" in l and not l.lstrip().startswith("#")]
    if names == ["horizon-mod-api"]:
        files.pop("Cargo.lock", None)

    with zipfile.ZipFile(out / f"{mod_id}.hmod", "w", zipfile.ZIP_DEFLATED) as z:
        for name in ["horizon-mod.toml", *sorted(n for n in files if n != "horizon-mod.toml")]:
            z.writestr(zipfile.ZipInfo(name), files[name], zipfile.ZIP_DEFLATED)
    return f"{mod_id}: {note}, dependencies {names}"


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("out", type=pathlib.Path)
    a.add_argument("packages", type=pathlib.Path, nargs="+")
    a.add_argument("--package-src", action="append", default=[])
    a = a.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    for p in a.packages:
        print(convert(p, a.out, set(a.package_src)))
