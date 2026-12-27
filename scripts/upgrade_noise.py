#!/usr/bin/env python3
"""upgrade_noise.py <.hmod or mod folder>...: worldgen/noise files from {firstOctave, amplitudes} to 26.3+'s format.
A direct copy of Horizon's own rule (crates/horizon-port-pack/src/upgrade/noise.rs); self-test: --test"""
import json, math, pathlib, re, sys, zipfile
def parity(a):
    n = len(a); amp = (0.5 ** -(n - 1)) / (0.5 ** -n - 1.0); o = []
    for m in a:
        if m: o.append(amp * m)
        amp *= 0.5
    t = math.fsum(abs(x) for x in o); dev = math.sqrt(sum((0.2702247831245211 * abs(x)) ** 2 for x in o))
    new = t * 0.3333333333333333 / (dev * math.sqrt(2)) if dev else 0.0
    if new == 0: return 1.0
    nz = [i for i, m in enumerate(a) if m]; span = nz[-1] - nz[0]
    return 0.5 * 0.3333333333333333 / (0.1 * (1.0 + 1.0 / (span + 1))) / new
def up(v):
    if "firstOctave" not in v or "amplitudes" not in v: return v
    a = [float(x) for x in v["amplitudes"]]
    if not a: return {"base_octave": 0, "amplitude_modifiers": [0.0]}
    if len(a) > 32 or min(a) < 0: return v
    o = {}; b = parity(a)
    if b != 1.0: o["base_amplitude"] = b
    o["base_octave"] = v["firstOctave"]
    if len(a) != 1: o["octave_count"] = len(a)
    if any(x != 1.0 for x in a): o["amplitude_modifiers"] = a
    return o
if sys.argv[1:] == ["--test"]:
    assert math.isclose(up({"firstOctave": -7, "amplitudes": [1, 2, 1, 0, 0, 0]})["base_amplitude"], 0.9147152149950137, rel_tol=1e-13)
    assert math.isclose(up({"firstOctave": -3, "amplitudes": [1]})["base_amplitude"], 0.955388882960065, rel_tol=1e-13); print("ok"); sys.exit()
hit = lambda n: n.startswith("data/") and "/worldgen/noise/" in n and n.endswith(".json")
# `shifted_noise` is gone: `noise` itself takes shift_x, shift_y and shift_z (density.rs)
dens = lambda n: re.match(r"data/[^/]+/(worldgen/(noise_settings|density_function)|dimension)/.+\.json$", n)
for p in map(pathlib.Path, sys.argv[1:]):
    c = 0
    if p.is_dir():
        for f in p.glob("data/*/worldgen/noise/**/*.json"):
            old = json.loads(f.read_text()); new = up(old)
            if new != old: f.write_text(json.dumps(new, indent=2) + "\n"); c += 1
        for f in p.glob("data/*/**/*.json"):
            if dens(f.relative_to(p).as_posix()) and '"minecraft:shifted_noise"' in (t := f.read_text()): f.write_text(t.replace('"minecraft:shifted_noise"', '"minecraft:noise"')); c += 1
    else:
        with zipfile.ZipFile(p) as z: files = [(n, z.read(n)) for n in z.namelist() if not n.endswith("/")]
        out = []
        for n, b in files:
            if hit(n):
                old = json.loads(b); new = up(old)
                if new != old: b = json.dumps(new, indent=2).encode(); c += 1
            elif dens(n) and b'"minecraft:shifted_noise"' in b: b = b.replace(b'"minecraft:shifted_noise"', b'"minecraft:noise"'); c += 1
            out.append((n, b))
        if c:
            with zipfile.ZipFile(p.with_suffix(".tmp"), "w", zipfile.ZIP_DEFLATED) as z:
                for n, b in out: z.writestr(zipfile.ZipInfo(n), b, zipfile.ZIP_DEFLATED)
            p.with_suffix(".tmp").replace(p)
    if c: print(p.name, c, "noises upgraded")
