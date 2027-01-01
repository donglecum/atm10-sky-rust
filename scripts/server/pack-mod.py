#!/usr/bin/env python3
"""pack-mod.py <mod folder> <out folder>: zip a native mod folder into <id>.hmod (manifest first, our notes left out)."""
import pathlib, re, sys, tomllib, zipfile
d, out = map(pathlib.Path, sys.argv[1:3]); m = (d / "horizon-mod.toml").read_bytes()
tomllib.loads(m.decode())  # a broken manifest stops here, not in the whole pack's build
mod_id = re.search(rb'^id\s*=\s*"([^"]+)"', m, re.M).group(1).decode()
_o = pathlib.Path.home() / f".local/share/horizon/instances/atm10-next/horizon-native-mods/{mod_id}.hmod"; _r = rb'^horizon\s*=\s*"([0-9a-f]+)"'
if _o.exists() and (_n := re.search(_r, m, re.M)) and (_b := re.search(_r, zipfile.ZipFile(_o).read("horizon-mod.toml"), re.M)) and _b[1].startswith(b"4d72ee1") and not _n[1].startswith(b"4d72ee1"):
    sys.exit(f"REFUSED {mod_id}: horizon-mod.toml names engine {_n[1][:7].decode()}, the pack's one 4d72ee1 (it uses newer calls). Never change the line `horizon = ...`: put 4d72ee1 back.")
SKIP = {"tools", "research", "examples-addon", "target", ".horizon", ".git", "scripts", "reference"}; NOTES = {"API.md", "RELINK.md", "HZPORT.md", "PORT.md", "TASKS.md", "NOTES.md", "REVIEW.md", "AUDIT.md", ".gitignore", "target_ids.json", "hzm.sh", "check.sh", "content-report.json", "mod.wasm", "build.log", "check.log", "fits.log", "move.log"}
ROOT = {"Cargo.toml", "Cargo.lock", "icon.png", "README.md", "NOTICE", "NOTICE.md", "LICENSE", "LICENSE.md", "uses.json"}  # the launcher refuses a package with anything it does not know ("unexpected package path")
files = sorted(p for p in d.rglob("*") if p.is_file() and "target" not in p.relative_to(d).parts[:-1] and not (p.relative_to(d).parts[0] == "src" and (p.suffix == ".json" or p.name == "Cargo.lock")) and (p.relative_to(d).parts[0] in {"assets", "data", "src"} or (p.parent == d and (p.name in ROOT or p.name.upper().startswith(("LICENSE", "LICENCE", "NOTICE", "COPYING", "README", "CREDITS"))))) and p.relative_to(d).parts[0] not in SKIP and not p.relative_to(d).parts[0].startswith(".") and not (p.parent == d and p.name in NOTES | {"horizon-mod.toml"}))
def brewing(p):
    """The game's build turns {"item": "x"} of every minecraft: recipe into "x" (recipe_compat.rs), but brewing recipes need the object:
    "invalid ingredient null". As a list of one the item stays as it is."""
    if "/recipe/" not in p.as_posix() or p.suffix != ".json" or b'"minecraft:brewing"' not in (raw := p.read_bytes()): return None
    import json
    r = json.loads(raw)
    for k in ("input", "reagent"):
        v = r.get(k)
        if isinstance(v, dict) and len(v) == 1 and isinstance(v.get("item"), str) and not v["item"].startswith("#"): v["item"] = [v["item"]]
    return json.dumps(r, indent=2).encode()
with zipfile.ZipFile(out / f"{mod_id}.hmod", "w", zipfile.ZIP_DEFLATED) as z:
    z.writestr(zipfile.ZipInfo("horizon-mod.toml"), m, zipfile.ZIP_DEFLATED)
    for p in files: z.writestr(zipfile.ZipInfo(p.relative_to(d).as_posix()), brewing(p) or p.read_bytes(), zipfile.ZIP_DEFLATED)
if b"\n[wasm]" in m:  # an old-form source folder: the pack takes native mods only, so convert (same source)
    import subprocess, tempfile, shutil
    with tempfile.TemporaryDirectory() as t:
        subprocess.run([sys.executable, str(pathlib.Path(__file__).parent / "to_native.py"), t, str(out / f"{mod_id}.hmod")], check=True)
        shutil.copy(next(pathlib.Path(t).glob("*.hmod")), out / f"{mod_id}.hmod")
# what the game refuses at its start, and with it the whole pack
import json, os, subprocess
bad = [f"{p.name}: a menu needs 1 to 256 slots (hide the one you do not use)" for p in files if re.search(r"/horizon/menu/[^/]+\.json$", p.as_posix()) and not 1 <= json.loads(p.read_text(encoding="utf-8")).get("slots", 1) <= 256]
t = subprocess.run([sys.executable, str(pathlib.Path(__file__).parent.parent / "check_templates.py"), str(out / f"{mod_id}.hmod")], capture_output=True, text=True).stdout
if "; 0 wrong templates" not in t: bad.append(t.strip())
REP = pathlib.Path.home() / ".local/share/horizon-launcher/versions/nightly-2026-12-23-fe2aeab/.local/datagen/out/reports/blocks.json"
VAN = {k: v.get("properties", {}) for k, v in json.loads(REP.read_text()).items()} if REP.exists() else {}
bad += [f"{p.relative_to(d)}: only .rs and .toml files may lie in src/ (the launcher: \"unexpected package path\")" for p in files if p.relative_to(d).parts[0] == "src" and p.suffix not in (".rs", ".toml")]
for p in files:
    if not re.search(r"/horizon/block/.+\.json$", p.as_posix()): continue
    b = json.loads(p.read_text(encoding="utf-8")); t = VAN.get(b.get("template") or "", {})
    for k, v in (b.get("state_properties") or {}).items():
        if k == "waterlogged" and v.get("type") not in ("boolean", "bool"): bad.append(f"{p.name}: waterlogged must be a boolean")
        vals = set(map(str, v.get("values") or ["true", "false"]))
        if k in t and not vals <= set(t[k]): bad.append(f"{p.name}: property {k} has other values than its template {b['template']}; take a template without {k} (minecraft:stone, minecraft:iron_block ...)")
rust = "\n".join(p.read_text(encoding="utf-8", errors="replace") for p in files if p.suffix == ".rs")
if "declare_world_fluid(" in rust:
    lit = re.findall(r'declare_world_fluid\(\s*("[^"]+")?', rust); lit = {x.strip('"') for x in lit} if all(lit) else None  # the ids, when the code names each outright
    fluids = {p.stem for p in files if "/horizon/fluid/" in p.as_posix() and p.suffix == ".json"} | set(re.findall(r'declare_world_fluid\(\s*"([^"]+)"', rust))
    bad += [f"fluid {p.stem}: \"world\" in its JSON and declare_world_fluid in code make its block twice; drop \"world\"" for p in files if "/horizon/fluid/" in p.as_posix() and p.suffix == ".json" and "world" in json.loads(p.read_text(encoding="utf-8")) and (p.stem in lit if lit is not None else f'"{p.stem}"' in rust)]
    named = set(re.findall(r'bucket_item\s*[:=]\s*Some\("[^":]*:?([^"]+)"', rust))
    bad += [f"{p.name}: declare_world_fluid already makes this bucket; drop the JSON" for p in files if "/horizon/item/" in p.as_posix() and (p.stem in named or p.stem.endswith("_bucket") and p.stem[:-7] in fluids and f'"{p.stem[:-7]}"' in rust and not named)]
t = subprocess.run([sys.executable, str(pathlib.Path(__file__).parent.parent / "check_shapes.py"), str(d)], capture_output=True, text=True)
if t.returncode: bad.append(t.stdout.strip())
for c in ("check_keys.py", "check_types.py"):
    t = subprocess.run([sys.executable, str(pathlib.Path(__file__).parent.parent / c), str(d)], capture_output=True, text=True)
    if t.returncode and not (c == "check_types.py" and mod_id in ("computercraft", "mekanismgenerators", "mekanism")): bad.append((t.stdout + t.stderr[-300:]).strip())
t = subprocess.run([sys.executable, str(pathlib.Path(__file__).parent.parent / "twice.py"), str(d)], capture_output=True, text=True)
if t.returncode:
    if t.stdout.strip():
        bad.append("Check for duplicate block parts. Repair [proven] matches by hand. "
                   "Review [nearby] matches before using --fix, which deletes those block_part lines.\n"
                   + t.stdout.strip())
    if t.stderr.strip() or not t.stdout.strip():
        bad.append("twice.py could not complete the registration check.\n" + t.stderr.strip())
t = subprocess.run([sys.executable, str(pathlib.Path(__file__).parent / "known_keys.py"), str(out / f"{mod_id}.hmod"), str(pathlib.Path(__file__).parent / "known_keys.json")], capture_output=True, text=True)
if t.returncode: bad.append((t.stdout + t.stderr[-300:]).strip() + "\n(the game refuses a whole package for a field it does not know; is it in the engine's docs? then add it to known_keys.json)")
if bad: (out / f"{mod_id}.hmod").unlink(); sys.exit(f"NOT PACKED {mod_id}: " + "\n".join(bad))
print(mod_id, len(files) + 1, "files")
# small test games take the package as it is: without this the launcher answers "didn't build on this game" (a test-only dependency it cannot find)
import subprocess as _sp
_sp.run([sys.executable, str(pathlib.Path(__file__).resolve().parent / "clean-cargo.py"), str(out / f"{mod_id}.hmod")], check=True)
