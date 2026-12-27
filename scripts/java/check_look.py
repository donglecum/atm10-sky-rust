#!/usr/bin/env python3
"""Throws away measured files (kubejs/look, tracker/java) whose blocks were not really on the stand (state names another block)."""
import json, pathlib, re
for d in (pathlib.Path.home() / ".local/share/horizon/instances/atm10-java/kubejs/look", pathlib.Path(__file__).parent.parent.parent / "tracker/java"):
    for f in sorted(d.glob("*.json")):
        if f.stem == "bad": continue
        j = json.loads(f.read_text()); bad = [k for k, v in j.items() if (m := re.match(r"Block\{(.+?)\}", v.get("state", ""))) and m[1] != k]  # AE2's blocks print themselves without their id
        if len(bad) * 3 > len(j): print(d.name, f.name, len(bad), "of", len(j), "wrong: deleted"); f.unlink()
        elif bad:
            for k in bad: j[k] = {"id": k, "error": "cannot stand alone", "state": j[k].get("state")}
            f.write_text(json.dumps(j, indent=1))
