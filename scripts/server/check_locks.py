#!/usr/bin/env python3
"""check_locks.py: mods with a library of their own in Cargo.toml. The build refuses a version the pack does not use and then leaves the WHOLE mod out
with one quiet line (excessive_utilities, 2026-12-26). mod_api::serde_json is there for everybody."""
import glob, os, tomllib, zipfile
for p in sorted(glob.glob(os.path.expanduser("~/.local/share/horizon/instances/atm10-next/horizon-native-mods/*.hmod"))):
    with zipfile.ZipFile(p) as z:
        if "Cargo.toml" in z.namelist():
            d = [k for k, v in tomllib.loads(z.read("Cargo.toml").decode()).get("dependencies", {}).items() if not k.startswith("horizon") and not (isinstance(v, dict) and "path" in v)]
            if d: print("OWN LIBRARY", os.path.basename(p)[:-5], ", ".join(d))
