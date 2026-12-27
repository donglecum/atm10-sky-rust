#!/usr/bin/env python3
"""smoke-blocks.py <instance>: in the running game, place every block of our converted mods on a platform,
right-click up to 3 blocks with a block entity or menu per mod, and watch for a frozen server or stopped mods."""
import json, os, pathlib, re, subprocess, sys, time, zipfile
inst = pathlib.Path.home() / ".local/share/horizon/instances" / sys.argv[1]
ctl = sorted((pathlib.Path.home() / ".local/share/horizon-launcher/versions").glob("nightly-*/horizon-ctl"))[-1]
def hz(*a, t=30):
    try: r = subprocess.run([str(ctl), "--timeout", str(t), *a], capture_output=True, text=True, timeout=t + 5)
    except subprocess.TimeoutExpired: return {"error": "TIMEOUT"}
    try: return json.loads(r.stdout or r.stderr)
    except ValueError: return {"error": (r.stdout + r.stderr)[:200]}
cmd = lambda c: hz("command", c)
log = inst / "logs/latest.log"; seen = len(log.read_text(errors="replace"))
mods = {}
for f in sorted((inst / "wasm-originals").glob("*.hmod")):
    with zipfile.ZipFile(f) as z:
        ids = [f"{m.group(1)}:{m.group(2)}" for n in z.namelist() if (m := re.fullmatch(r"data/([^/]+)/horizon/block/(.+)\.json", n))]
    mods[f.stem] = ids
total = sum(map(len, mods.values())); print(f"{len(mods)} mods, {sum(1 for v in mods.values() if v)} with blocks, {total} blocks")
cap = 60  # big decoration mods: an even sample is enough
Y = 200; x = z = 0; bad = []; placed = {}
cmd(f"/gamerule minecraft:spawn_mobs false"); cmd(f"/tp @s 8 {Y+3} -4 0 30"); time.sleep(4)
for zz in range(0, 96, 16): cmd(f"/fill 0 {Y-1} {zz} 63 {Y-1} {zz+15} minecraft:stone")
n = 0
for m, ids in mods.items():
    step = max(1, len(ids) // cap)
    for b in ids[::step][:cap]:
        px, pz = (n % 32) * 2, (n // 32) * 2; n += 1
        if pz > 95: break
        r = cmd(f"/setblock {px} {Y} {pz} {b}"); c = " ".join(r.get("chat", [])) or r.get("error", "")
        if "Changed" in c: placed.setdefault(m, []).append((b, px, pz))
        elif "Could not set" not in c: bad.append((b, c[:110]))
        if r.get("error") == "TIMEOUT": print("FROZEN placing", b); sys.exit(2)
print(f"placed {sum(map(len, placed.values()))}, problems {len(bad)}"); [print("  ", *b) for b in bad[:15]]
time.sleep(15); print("tick:", " ".join(cmd("/tick query").get("chat", [])[1:2]).replace("\n", " "))
opened = 0; fails = []
for m, bs in placed.items():
    for b, px, pz in bs[:: max(1, len(bs) // 3)][:3]:
        cmd(f"/tp @s {px+0.5} {Y} {pz-1.2} 0 40"); time.sleep(0.15)
        r = hz("interact", str(px), str(Y), str(pz)); s = r.get("screen")
        if r.get("error") == "TIMEOUT": print("FROZEN opening", b); sys.exit(2)
        time.sleep(0.25)
        if hz("state").get("screen") not in ("playing", None): opened += 1; hz("key", "esc", "tap"); time.sleep(0.15)
        if hz("state").get("screen") == "paused": hz("resume")
print("menus opened:", opened)
time.sleep(5); print("tick:", " ".join(cmd("/tick query").get("chat", [])[1:2]).replace("\n", " "))
new = log.read_text(errors="replace")[seen:]
for l in dict.fromkeys(re.sub(r"^\[[\d:]+\] ", "", l)[:230] for l in new.splitlines() if re.search(r"ERROR|panick|stopped", l) and "tag" not in l): print("LOG", l)
