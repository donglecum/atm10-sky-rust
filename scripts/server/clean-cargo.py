#!/usr/bin/env python3
"""clean-cargo.py <package>...: make a package's Cargo.toml acceptable to the launcher: the pinned SDK path, no path
dependencies on parent mods (the launcher links them itself), no dev-dependencies or workspace section; no scripts in the package."""
import os, re, sys, zipfile
API = ".horizon/sdk/api/crates/horizon-mod-api"
for p in sys.argv[1:]:
    with zipfile.ZipFile(p) as z: N = [n for n in z.namelist() if not n.endswith("/")]; x = [(n, z.read(n)) for n in N]
    keep = [(n, b) for n, b in x if not n.startswith(("tools/", "research/", "scripts/", "examples-addon/")) and not re.search(r"\.(py|pyc|sh)$", n) and n not in ("API.md", "HZPORT.md", "PORT.md", "TASKS.md", "NOTES.md")]
    c = dict(keep).get("Cargo.toml")
    if c is None: continue
    s = c.decode().replace("\r\n", "\n"); n = re.sub(r"(?ms)^\[(?:dev-dependencies|workspace)[^\]]*\]\n.*?(?=^\[|\Z)", "", s)
    n = re.sub(r'path\s*=\s*"[^"]*/horizon-mod-api"', f'path = "{API}"', n)
    n = re.sub(r'(?m)^[a-z0-9_-]+\s*=\s*\{[^}\n]*path\s*=\s*"(?:\.\./|target/|/)[^"]*"[^}\n]*\}\n', "", n)
    if n != s or len(keep) != len(x):
        with zipfile.ZipFile(p + ".t", "w", zipfile.ZIP_DEFLATED) as z:
            for k, b in keep: z.writestr(zipfile.ZipInfo(k), n.encode() if k == "Cargo.toml" else b, zipfile.ZIP_DEFLATED)
        os.replace(p + ".t", p); print("cleaned", os.path.basename(p))
