#!/usr/bin/env python3
"""quest_check.py <needs.json> <out.json>: ask the running game whether everything the quest book needs exists.
Uses commands that only read: the game answers "Unknown ..." or a parse error when an id is not registered."""
import glob, json, os, pathlib, re, subprocess, sys, tempfile
H = pathlib.Path.home(); ctl = sorted(glob.glob(str(H / ".local/share/horizon-launcher/versions/nightly-*") + os.environ.get("HZ_PIN", "4d72ee1") + "/horizon-ctl"))[-1]
def script(lines):
    out = []
    for k in range(0, len(lines), 400):
        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as f: f.write("\n".join(chr(34).join(("command ", l, "")) for l in lines[k:k + 400]) + "\n")
        r = subprocess.run([ctl, "--timeout", "300", "script", f.name, "--keep-going"], capture_output=True, text=True); os.unlink(f.name)
        out += [l for l in r.stdout.splitlines() if l.strip()]
    return out
CMD = {"item": "/execute if items entity @s container.* {0}", "reward_item": "/execute if items entity @s container.* {0}", "table_item": "/execute if items entity @s container.* {0}",
       "item_tag": "/execute if items entity @s container.* #{0}", "entity": "/execute if entity @e[type={0},distance=..1]", "biome": "/execute if biome ~ ~ ~ {0}",
       "dimension": "/execute in {0} run time query gametime", "structure": "/locate structure {0}", "advancement": "/advancement grant @s[tag=nobody] only {0}"}
if __name__ == "__main__":
    needs = json.load(open(sys.argv[1]))["ids"]; res = {}
    for kind, cmd in CMD.items():
        ids = sorted(needs.get(kind, {})); 
        if kind == "structure": continue
        lines = script([cmd.format(i) for i in ids]); res[kind] = dict(zip(ids, lines)); print(kind, len(ids), len(lines), flush=True)
    short = {k: (len(needs.get(k, {})), len(v)) for k, v in res.items() if len(v) != len(needs.get(k, {}))}
    if short or any("cannot connect" in l for v in res.values() for l in v.values()): sys.exit(f"NO ANSWER from the game, nothing checked: {short}")
    json.dump(res, open(sys.argv[2], "w"), indent=1)
