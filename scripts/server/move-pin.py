#!/usr/bin/env python3
"""move-pin.py <instance> <horizon-sha> [mod ids...]: rebuild the native mods a new Horizon build leaves out.

Works in ~/horizon/next-src/<sha7>/<id> (source taken from the instance's package). Existing work folders are kept, so
hand fixes there survive a rerun. Prints a pass/fail list; compiler output in <id>/move.log; passes copied to _built/."""
import concurrent.futures as cf, os, pathlib, re, shutil, subprocess, sys, zipfile
H = pathlib.Path.home(); inst, sha = sys.argv[1:3]; short = sha[:7]
src = H / f".local/share/horizon/instances/{inst}/horizon-native-mods"; work = H / f"horizon/next-src/{short}"; built = work / "_built"
tool = H / f"horizon/tools/{short}/bin/cargo-horizon-mod"; built.mkdir(parents=True, exist_ok=True)
ids = sys.argv[3:] or re.findall(r"^(\w+) was left out of this build", (H / f"horizon/nb-{inst}.log").read_text(), re.M)
env = {**os.environ, "PATH": f"{H}/.cargo/bin:" + os.environ["PATH"], "CARGO_BUILD_JOBS": "3"}
def one(m):
    d = work / m
    if not d.exists():
        d.mkdir()
        with zipfile.ZipFile(src / f"{m}.hmod") as z:
            for n in z.namelist():
                if n.startswith("/") or ".." in n.split("/"): return m, False, "unsafe path in package"
            z.extractall(d)
    for f in ("horizon-mod.toml", "Cargo.toml"):
        s = (d / f).read_text()
        s = re.sub(r'(?m)^(horizon|sdk) = "[0-9a-f]{40}"', rf'\1 = "{sha}"', s); (d / f).write_text(s)
    try: r = subprocess.run([str(tool), "horizon-mod", "build"], cwd=d, env=env, capture_output=True, text=True, timeout=1500)
    except subprocess.TimeoutExpired: return m, False, "timeout"
    log = r.stdout + r.stderr; (d / "move.log").write_text(log)
    out = d / f"target/horizon-mod/{m}.hmod"
    if r.returncode == 0 and out.exists(): shutil.copy(out, built / out.name); return m, True, ""
    return m, False, f"{len(re.findall(r'^error(?!: could not)', log, re.M))} errors: " + "; ".join(dict.fromkeys(re.findall(r"^error[^\n]*", log, re.M)))[:260]
bad = []
with cf.ThreadPoolExecutor(4) as ex:
    for m, ok, why in ex.map(one, ids):
        if not ok: bad.append(m); print("FAIL", m, why, flush=True)
print(f"{len(ids)-len(bad)} of {len(ids)} rebuilt; failed {len(bad)}: {' '.join(bad)}")
