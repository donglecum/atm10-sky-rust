#!/usr/bin/env python3
"""extract_jar_data.py: unpack data/asset files of ATM10 jars into mods-src/_jars/<mod id>/ for clean-room porting.
Only known data extensions are written; class files, sources and nested jars never are (D-001, D-013)."""
import csv, pathlib, re, sys, tomllib, zipfile
root = pathlib.Path(__file__).resolve().parents[1]; jars = pathlib.Path.home() / ".local/share/horizon/instances/atm10-java/mods"; out = root / "mods-src/_jars"
OK = {".json", ".png", ".mcmeta", ".lang", ".nbt", ".snbt", ".ogg", ".toml", ".txt", ".md", ".obj", ".mtl", ".bbmodel", ".blueprint", ".fsh", ".vsh", ".glsl", ".csv", ".cfg", ".properties", ".ie"}
want = {r["mod_id"] for r in csv.DictReader(open(root / "tracker/atm10-tracker.csv", encoding="utf-8-sig")) if r["our_status"] in ("todo", "blocked", "use-existing")} | set(sys.argv[1:]); done = {}
for j in sorted(jars.glob("*.jar")):
    try: z = zipfile.ZipFile(j)
    except zipfile.BadZipFile: print("bad", j.name); continue
    try: ids = [m["modId"] for m in tomllib.loads(z.read("META-INF/neoforge.mods.toml").decode())["mods"]]
    except Exception:
        try: ids = re.findall(r'modId\s*=\s*"([^"]+)"', z.read("META-INF/neoforge.mods.toml").decode())[:1]
        except KeyError: continue
    for i in set(ids) & want:
        d = out / i; n = 0
        for f in z.infolist():
            p = pathlib.PurePosixPath(f.filename)
            if f.is_dir() or p.is_absolute() or ".." in p.parts or p.suffix.lower() not in OK or f.file_size > 60_000_000: continue
            if p.parts[0] not in ("assets", "data", "META-INF", "resourcepacks", "datapacks") and len(p.parts) > 1: continue
            t = d / p; t.parent.mkdir(parents=True, exist_ok=True); t.write_bytes(z.read(f)); n += 1
        (d / "SOURCE_JAR.txt").write_text(j.name + "\n"); done[i] = n
miss = sorted(want - set(done)); print(len(done), "mods extracted,", sum(done.values()), "files; no jar found for:", " ".join(miss))
