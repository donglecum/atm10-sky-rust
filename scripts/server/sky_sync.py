#!/usr/bin/env python3
"""sky_sync.py [slim_src] [sky_dst]: populate the dedicated `atm10-to-the-sky` Horizon instance
from the slimmed `atm10` packages, keeping ONLY mods that belong to ATM10 To the Sky
(from ~/horizon/work/sky/config/crash_assistant/modlist.json, plus renamed ports, skypack,
atmcompat, rechiseled_chipped, and atm10_turbo) and their transitive [dependencies].

Uses hardlinks for slimmed jars/<sha512>.jar so it adds almost zero disk use."""
import glob, hashlib, io, json, os, pathlib, re, shutil, subprocess, sys, tomllib, zipfile

H = pathlib.Path.home()
SLIM = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else H / ".local/share/horizon/instances/atm10"
FULL = H / ".local/share/horizon/instances/atm10-next"
SKY = pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else H / ".local/share/horizon/instances/atm10-to-the-sky"
MODLIST = H / "horizon/work/sky/config/crash_assistant/modlist.json"

KEEP_ALWAYS = {"atm10_turbo", "skypack", "atmcompat", "rechiseled_chipped"}
ALIAS = {
    "ae2_horizon": "ae2",
    "create_rs": "create",
    "occultism_horizon": "occultism",
    "jei_hzn": "jei",
    "jade_horizon": "jade",
    "ench_desc": "enchdesc",
    "horizon_ultimine": "ftbultimine",
    "appleskin_plus": "appleskin",
}
SKIP = {"jei_horizon", "appleskin_hzn", "occultism"} | {
    l.strip()[4:].split(":")[0]
    for l in (FULL / "horizon-mods.txt").read_text().splitlines()
    if l.strip().startswith("mod.") and l.strip().endswith(":false")
}

modlist = json.loads(MODLIST.read_text(encoding="utf-8-sig"))
sky_ids = {
    m.lower()
    for info in modlist.values()
    for m in ([info.get("modId")] if isinstance(info, dict) else [str(info)])
    if m
}

# Scan full packages so namespaces inside packed jars are visible before slimming.
keep_stems = set()
pid_to_stem = {}
deps_by_pid = {}
stem_to_pid = {}

for p in sorted(FULL.glob("horizon-*mods/*.hmod")):
    stem = p.stem
    if stem in SKIP:
        continue
    with zipfile.ZipFile(p) as z:
        d = tomllib.loads(z.read("horizon-mod.toml").decode("utf-8", "replace"))
        pid = d.get("id", stem)
        nss = {
            n.split("/")[1].lower()
            for n in z.namelist()
            if n.startswith(("assets/", "data/")) and len(n.split("/")) > 2
        } - {"minecraft", "c", "forge", "neoforge", "horizon"}
    pid_to_stem[pid] = stem
    stem_to_pid[stem] = pid
    deps_by_pid[pid] = set((d.get("dependencies") or {}).keys())
    cand = {stem.lower(), pid.lower(), ALIAS.get(stem, ""), ALIAS.get(pid, "")} | nss
    if (cand & sky_ids) or stem in KEEP_ALWAYS or pid in KEEP_ALWAYS:
        keep_stems.add(stem)

# Close under transitive [dependencies] in horizon-mod.toml.
changed = True
while changed:
    changed = False
    for stem in list(keep_stems):
        pid = stem_to_pid.get(stem, stem)
        for dep_pid in deps_by_pid.get(pid, ()):
            dep_stem = pid_to_stem.get(dep_pid, dep_pid)
            if dep_stem not in keep_stems:
                keep_stems.add(dep_stem)
                changed = True

for d in ("horizon-mods", "horizon-native-mods", "jars", "config", "logs"):
    (SKY / d).mkdir(parents=True, exist_ok=True)

slim_state = json.loads((SLIM / "slim-state.json").read_text()) if (SLIM / "slim-state.json").exists() else {}
wanted_jars = set()

for sub in ("horizon-mods", "horizon-native-mods"):
    src_dir = SLIM / sub
    dst_dir = SKY / sub
    present = set()
    for f in sorted(src_dir.glob("*.hmod")):
        if f.stem not in keep_stems:
            continue
        present.add(f.name)
        dst = dst_dir / f.name
        if not dst.exists() or dst.stat().st_size != f.stat().st_size or dst.stat().st_mtime_ns != f.stat().st_mtime_ns:
            shutil.copy2(f, dst)
        st = slim_state.get(f.stem)
        if st and st.get("jar"):
            wanted_jars.add(st["jar"])
    for f in dst_dir.glob("*.hmod"):
        if f.name not in present:
            f.unlink()

# Hardlink needed jars/<sha512>.jar archives from SLIM to SKY, cleaning loot entries of non-Sky mods.
sky_nss = {"minecraft"}
sky_items = set()
for cache_f in sorted(SKY.glob(".horizon-cache/mod-content/*/items.json"), key=lambda x: x.stat().st_mtime)[-1:]:
    d = json.loads(cache_f.read_text())
    rows = d.get("items", d) if isinstance(d, dict) else d
    sky_items = {k if isinstance(k, str) else k.get("id") for k in rows if k}
for stem in keep_stems:
    p = FULL / "horizon-native-mods" / f"{stem}.hmod"
    if not p.exists():
        p = FULL / "horizon-mods" / f"{stem}.hmod"
    if p.exists():
        with zipfile.ZipFile(p) as z:
            for n in z.namelist():
                m = re.match(r"data/([^/]+)/horizon/(item|block|fluid|[a-z_]*item[a-z_]*)/(.+)\.json$", n)
                if m:
                    sky_nss.add(m.group(1))
                    if m.group(2) != "block" or not sky_items:
                        sky_items.add(f"{m.group(1)}:{m.group(3)}")
                m2 = re.match(r"assets/([^/]+)/items/(.+)\.json$", n)
                if m2:
                    sky_nss.add(m2.group(1))
                    sky_items.add(f"{m2.group(1)}:{m2.group(2)}")

def gone_entry(e):
    r = e.get("name") if isinstance(e, dict) and isinstance(e.get("name"), str) and str(e.get("type", "")).split(":")[-1] == "item" else None
    if not r or ":" not in r:
        return False
    ns = r.split(":")[0]
    if ns == "minecraft":
        return False
    return ns not in sky_nss or (len(sky_items) > 10000 and r not in sky_items)

def clean_loot(o):
    c = 0
    if isinstance(o, dict):
        for k in ("entries", "children"):
            if isinstance(o.get(k), list):
                kept = [e for e in o[k] if not gone_entry(e)]
                c += len(o[k]) - len(kept)
                o[k] = kept
                for e in kept:
                    c += clean_loot(e)
        if isinstance(o.get("pools"), list):
            for q in o["pools"]:
                c += clean_loot(q)
            if c:
                o["pools"] = [q for q in o["pools"] if q.get("entries")]
    return c

# Load conditions of recipes are answered here, with our packages' own ids and the ids of the originals they stand for.
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from sky_conditions import Facts
loaded = {i for s in keep_stems for i in (s, stem_to_pid.get(s, s), ALIAS.get(s), ALIAS.get(stem_to_pid.get(s, s))) if i}
facts = Facts(SKY, [f for s in sorted(keep_stems) for sub in ("horizon-native-mods", "horizon-mods") if (f := FULL / sub / f"{s}.hmod").exists()], loaded)
answered = {"keep": 0, "open": 0, "drop": 0}

def clean_archive_bytes(raw_bytes):
    with zipfile.ZipFile(io.BytesIO(raw_bytes)) as z:
        if not any("/loot_table/" in n or "/recipe/" in n for n in z.namelist()):
            return None
        entries = [(z.getinfo(n), z.read(n)) for n in z.namelist() if not n.endswith("/")]
    out = []
    changed = 0
    for info, data in entries:
        n = info.filename
        if "/loot_table/" in n and n.endswith(".json"):
            try:
                d = json.loads(data)
            except ValueError:
                d = None
            if d is not None:
                k = clean_loot(d)
                if k:
                    changed += k
                    if not d.get("pools"):
                        continue
                    data = json.dumps(d, indent=2).encode() + b"\n"
        elif "/recipe/" in n and n.startswith("data/") and b"neoforge:conditions" in data:
            try:
                d = json.loads(data)
            except ValueError:
                d = None
            r = facts.recipe(d) if d is not None else "keep"
            answered[r] += 1
            if r != "keep":
                changed += 1
                if r == "drop":
                    continue
                data = json.dumps(d, indent=2).encode() + b"\n"
        out.append((n, info.compress_type, data))
    if not changed:
        return None
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as w:
        for n, ctype, data in out:
            zi = zipfile.ZipInfo(n, (1980, 1, 1, 0, 0, 0))
            zi.compress_type = ctype
            w.writestr(zi, data)
    return buf.getvalue()

# Clean content-only .hmod archives in SKY/horizon-mods/
for f in sorted((SKY / "horizon-mods").glob("*.hmod")):
    cleaned = clean_archive_bytes(f.read_bytes())
    if cleaned is not None:
        f.write_bytes(cleaned)

# Clean or hardlink jars/<sha512>.jar, updating sha512 in SKY/horizon-native-mods/<stem>.hmod if rewritten
jar_remap = {}
final_jars = set()
for stem in sorted(keep_stems):
    st = slim_state.get(stem)
    j = st.get("jar") if st else None
    if not j:
        continue
    src_j = SLIM / "jars" / j
    if not src_j.exists():
        continue
    if j not in jar_remap:
        cleaned = clean_archive_bytes(src_j.read_bytes())
        if cleaned is None:
            jar_remap[j] = (j, None)
        else:
            new_sha = hashlib.sha512(cleaned).hexdigest()
            jar_remap[j] = (new_sha + ".jar", cleaned)
    new_j, new_bytes = jar_remap[j]
    final_jars.add(new_j)
    dst_j = SKY / "jars" / new_j
    if not dst_j.exists():
        if new_bytes is not None:
            dst_j.write_bytes(new_bytes)
        else:
            try:
                os.link(src_j, dst_j)
            except OSError:
                shutil.copy2(src_j, dst_j)
    if new_j != j:
        hmod_f = SKY / "horizon-native-mods" / f"{stem}.hmod"
        if hmod_f.exists():
            old_sha = j[:-4]
            new_sha = new_j[:-4]
            with zipfile.ZipFile(hmod_f) as z:
                items = [(z.getinfo(n), z.read(n)) for n in z.namelist()]
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, "w") as w:
                for info, data in items:
                    if info.filename == "horizon-mod.toml":
                        data = data.decode().replace(old_sha, new_sha).encode()
                    w.writestr(info, data)
            hmod_f.write_bytes(buf.getvalue())

for f in (SKY / "jars").glob("*.jar"):
    if f.name not in final_jars:
        f.unlink()

# Write horizon-mods.txt with only the Sky packages enabled.
active_pids = sorted({stem_to_pid.get(s, s) for s in keep_stems})
(SKY / "horizon-mods.txt").write_text("".join(f"mod.{pid}:true\n" for pid in active_pids))

for cfg_file in ("horizon-graphics.txt", "options.txt"):
    src_c = SLIM / cfg_file
    dst_c = SKY / cfg_file
    if src_c.exists() and not dst_c.exists():
        shutil.copy2(src_c, dst_c)

# Copy Sky's config files (singularities, quests, skyblockbuilder, etc.).
repo_root = pathlib.Path(__file__).resolve().parents[2]
subprocess.run([sys.executable, str(repo_root / "scripts/pack/config.py"), SKY.name], check=True)

print(f"sky_sync: {len(keep_stems)} Sky mods synced to {SKY} ({len(final_jars)} packed jars, {sum(1 for j,(nj,_) in jar_remap.items() if nj!=j)} jars rewritten; recipe conditions: {answered['open']} answered yes, {answered['drop']} no)")
