#!/bin/bash
# puts the Sky pack data into ~/horizon/pending; the next build takes it along
cd "$(dirname "$0")/../.." && python3 - <<'P'
import os, zipfile
s = "mods-src/skypack"; t = os.path.expanduser("~/horizon/pending/skypack.hmod")
with zipfile.ZipFile(t + ".tmp", "w", zipfile.ZIP_DEFLATED) as z:
    z.write(s + "/horizon-mod.toml", "horizon-mod.toml")
    for r, _, fs in sorted(os.walk(s + "/data")):
        for f in sorted(fs): z.write(os.path.join(r, f), os.path.relpath(os.path.join(r, f), s))
os.replace(t + ".tmp", t); print("skypack", os.path.getsize(t), "bytes")
P
