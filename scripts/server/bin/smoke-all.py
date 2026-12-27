#!/usr/bin/env python3
"""smoke-all.py <instance> [cap per mod] [only,these,mods]: play test of every installed mod in the running creative world.
Per mod: place up to <cap> blocks on a platform in the sky, let them tick, right-click up to 6 of them (menus), give up to 40 items,
use up to 8 of them, summon every creature, clean up. Reports per mod what failed, stops on a frozen or gone game.
Result: ~/horizon/work/smoke.json (per mod) and a summary."""
import json, os, pathlib, re, subprocess, sys, tempfile, time, zipfile
H = pathlib.Path.home(); I = sys.argv[1]; inst = H / ".local/share/horizon/instances" / I; AR = [a for a in sys.argv if a != "--resume"]; cap = int(AR[2]) if len(AR) > 2 else 40; only = set(AR[3].split(",")) if len(AR) > 3 else None
ctl = sorted((H / ".local/share/horizon-launcher/versions").glob("nightly-*" + os.environ.get("HZ_PIN", "fe2aeab") + "/horizon-ctl"))[-1]
def hz(*a, t=40):
    try: r = subprocess.run([str(ctl), "--timeout", str(t), *map(str, a)], capture_output=True, text=True, timeout=t + 5)
    except subprocess.TimeoutExpired: return {"error": "TIMEOUT"}
    try: return json.loads(r.stdout or r.stderr)
    except ValueError: return {"error": (r.stdout + r.stderr)[:200]}
def script(lines):
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as f: f.write("\n".join("command " + l for l in lines) + "\n")
    try: r = subprocess.run([str(ctl), "--timeout", "300", "script", f.name, "--keep-going"], capture_output=True, text=True, timeout=320); return r.stdout
    except subprocess.TimeoutExpired: return "TIMEOUT"
    finally: os.unlink(f.name)
log = inst / "logs/latest.log"
def newlog(pos):
    with open(log, "rb") as f: f.seek(pos); return f.read().decode(errors="replace")
off = {l.split(":")[0][4:] for l in open(inst / "horizon-mods.txt") if l.strip().endswith(":false")}
mods = {}
for f in sorted([*(inst / "horizon-native-mods").glob("*.hmod"), *(inst / "horizon-mods").glob("*.hmod")]):
    if f.stem in off or (only and f.stem not in only): continue
    got = {"block": [], "item": [], "entity": []}
    with zipfile.ZipFile(f) as z:
        for n in z.namelist():
            if m := re.fullmatch(r"data/([^/]+)/horizon/(block|item|entity|entity_type)/(.+)\.json", n): got[m[2].replace("_type", "")].append(f"{m[1]}:{m[3]}")
    if any(got.values()): mods[f.stem] = got
print(len(mods), "mods with content", flush=True)
Y = 200; t00 = time.time(); OUT = H / "horizon/work/smoke.json"
res = json.load(open(OUT)) if "--resume" in sys.argv and OUT.exists() else {}
mods = {k: v for k, v in mods.items() if k not in res}; print(len(mods), "to do", flush=True)
for c in ("/gamerule minecraft:spawn_mobs false", "/gamerule minecraft:advance_time false", "/time set noon", "/gamemode creative", "/tp @s 8 203 -3 0 30"): hz("command", c)
time.sleep(5)
def alive(): return "error" not in hz("state", t=60)
for num, (m, g) in enumerate(mods.items()):
    pos = log.stat().st_size; r = res[m] = {"problems": []}; t0 = time.time()
    bl = g["block"]; bl = bl[:: max(1, -(-len(bl) // cap))]
    out = script([f"/fill 0 {Y-1} 0 31 {Y-1} 31 minecraft:stone", f"/fill 0 {Y} 0 31 {Y+6} 31 minecraft:air", "/kill @e[type=!minecraft:player,distance=..80]"] + [f"/setblock {(i % 8) * 3 + 1} {Y} {(i // 8) * 3 + 1} {b}" for i, b in enumerate(bl)])
    r["blocks"] = [out.count("Changed the block"), len(bl)]
    if out == "TIMEOUT" or not alive(): r["problems"].append("GAME GONE placing blocks"); print("GAME GONE", m, "blocks", flush=True); break
    time.sleep(0.6); opened = 0
    for i in list(range(len(bl)))[:: max(1, -(-len(bl) // 6))]:
        x, z = (i % 8) * 3 + 1, (i // 8) * 3 + 1; hz("command", f"/tp @s {x+0.5} {Y} {z-1.3} 0 35"); q = hz("interact", x, Y, z)
        if q.get("error") == "TIMEOUT": r["problems"].append("FROZEN opening " + bl[i]); break
        time.sleep(0.12); s = hz("state").get("screen")
        if s not in ("playing", None):
            opened += 1; hz("key", "esc", "tap"); time.sleep(0.08)
            if hz("state").get("screen") not in ("playing", None): hz("close"); hz("resume")
    r["menus"] = opened
    it = g["item"]; it = it[:: max(1, -(-len(it) // 40))]; out = script(["/clear"] + [f"/give @s {x}" for x in it]); r["items"] = [out.count("Gave "), len(it)]
    hz("command", f"/tp @s 12 {Y} -2 180 -10")
    for x in it[:: max(1, -(-len(it) // 8))]:
        hz("command", "/clear"); hz("command", f"/give @s {x}"); hz("select", 1); hz("use-item"); s = hz("state").get("screen")
        if s not in ("playing", None): hz("key", "esc", "tap")
        if hz("state").get("screen") not in ("playing", None): hz("close"); hz("resume")
    out = script([f"/summon {e} {8 + i % 5 * 3} {Y+1} {26 + i // 5}" for i, e in enumerate(g["entity"])]); r["entities"] = [out.count("Summoned"), len(g["entity"])]
    time.sleep(1.2 if g["entity"] else 0.2)
    if not alive(): r["problems"].append("GAME GONE after items/creatures"); print("GAME GONE", m, "items/creatures", flush=True); break
    for l in dict.fromkeys(re.sub(r"^\[[\d:]+\] ", "", l)[:260] for l in newlog(pos).splitlines() if re.search(r"/ERROR|panick|stopped|switched off|disabled", l)): r["problems"].append(l)
    bad = r["blocks"][0] < r["blocks"][1] or r["items"][0] < r["items"][1] or r["entities"][0] < r["entities"][1] or r["problems"]
    print(f"{num+1:3} {m:32} blocks {r['blocks'][0]}/{r['blocks'][1]} menus {opened} items {r['items'][0]}/{r['items'][1]} creatures {r['entities'][0]}/{r['entities'][1]} {time.time()-t0:.0f} s", *(["  <--", *r["problems"][:3]] if bad else []), flush=True)
    json.dump(res, open(H / "horizon/work/smoke.json", "w"), indent=1)
json.dump(res, open(H / "horizon/work/smoke.json", "w"), indent=1); print("done in", round(time.time() - t00), "s")
