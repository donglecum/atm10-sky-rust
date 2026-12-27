#!/usr/bin/env python3
"""big-base.py <instance> build|measure : a repeatable machine-filled base in the running game (BENCH world).

build:   three 96x96 factory floors: every ticking mod's blocks repeated to ~5,400 machines, power cubes and cables
         between them, 600 hopper+chest lines moving items, 120 burning furnaces, a pen of 160 animals.
measure: server tick time and uncapped frame rate from three fixed viewpoints. Appends to ~/horizon/bench.csv."""
import csv, json, os, pathlib, re, subprocess, sys, tempfile, time, zipfile
H = pathlib.Path.home(); I = sys.argv[1]; inst = H / ".local/share/horizon/instances" / I
ctl = sorted((H / ".local/share/horizon-launcher/versions").glob("nightly-*" + os.environ.get("HZ_PIN", "7ec3f5b") + "/horizon-ctl"))[-1]
def hz(*a, t=120):
    r = subprocess.run([str(ctl), "--timeout", str(t), *map(str, a)], capture_output=True, text=True)
    try: return json.loads(r.stdout or r.stderr)
    except ValueError: return {"raw": (r.stdout + r.stderr)[-600:]}
def script(lines):
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as f: f.write("\n".join(f'command "{l}"' if False else f"command {l}" for l in lines) + "\n")
    r = subprocess.run([str(ctl), "--timeout", "900", "script", f.name, "--keep-going"], capture_output=True, text=True); os.unlink(f.name)
    return r.stdout.count("Changed the block"), r.stdout
SMALL = "small" in sys.argv  # one floor of 48x48, about 1,000 machines and pipes: a big base of a normal player
X0, Z0, S, Y = 0, 0, 48 if SMALL else 96, (100,) if SMALL else (100, 106, 112)
SKIP = re.compile(r"_ore|_block$|slab|stairs|wall|fence|crystal_c|leaves|planks|log$|dirt|portal|digital_miner|quarry|nuke|bomb|spawner|laser_drill|world_|terraform|void|chunk_|pump$")
def blocks():
    """The non-decorative blocks of every mod whose code ticks block entities, in a fixed order."""
    per = []
    for f in sorted([*(inst / "horizon-native-mods").glob("*.hmod"), *(inst / "horizon-mods").glob("*.hmod")]):
        with zipfile.ZipFile(f) as z:
            n = z.namelist()
            if not any(x.endswith(".rs") and b"fn block_entity_tick(" in z.read(x) for x in n): continue
            ids = [f"{m[1]}:{m[2]}" for x in n if (m := re.fullmatch(r"data/([^/]+)/horizon/block/(.+)\.json", x)) and not SKIP.search(m[2])]
            if ids: per.append(ids[:: max(1, len(ids) // 40)][:40])
    out = []; k = 0
    while any(k < len(p) for p in per): out += [p[k] for p in per if k < len(p)]; k += 1
    return out
if sys.argv[2] == "build":
    print(hz("command", f"/tp @s {S//2} 101 {S//2}").get("chat")); time.sleep(8)
    for c in ("/gamerule minecraft:spawn_mobs false", "/gamerule minecraft:random_tick_speed 3", "/time set noon", "/gamerule minecraft:advance_time false", "/weather clear"): hz("command", c)
    for y in Y:
        for x in range(0, S, 32):
            for z in range(0, S, 32): script([f"/fill {x} {y} {z} {x+31} {y+5} {z+31} minecraft:air", f"/fill {x} {y-1} {z} {x+31} {y-1} {z+31} minecraft:polished_andesite"])
    ids = blocks(); print(len(ids), "distinct machine blocks"); n = 0; total = 0; t0 = time.time()
    cube = "mekanism:creative_energy_cube" if "mekanism:creative_energy_cube" in ids else "mekanism:ultimate_energy_cube"
    for y in Y:
        lines = []
        for z in range(2, S - 2, 2):
            for x in range(2, S - 2):
                if z % 12 == 2: b = "minecraft:hopper[facing=east]" if x % 6 < 4 else "minecraft:chest"
                elif x % 8 == 0: b = cube
                elif x % 8 == 4: b = "mekanism:basic_universal_cable"
                elif z % 12 == 6 and x % 8 == 1: b = "minecraft:furnace{Items:[{Slot:0b,id:\"minecraft:raw_iron\",count:64},{Slot:1b,id:\"minecraft:coal_block\",count:64}]}"
                else: b = ids[n % len(ids)]; n += 1
                lines.append(f"/setblock {x} {y} {z} {b}")
                if z % 12 == 2 and x % 6 == 0: lines.append(f"/setblock {x} {y+1} {z} minecraft:chest{{Items:[" + ",".join(f"{{Slot:{s}b,id:\"minecraft:cobblestone\",count:64}}" for s in range(27)) + "]}")
        for k in range(0, len(lines), 400):
            ok, out = script(lines[k:k + 400]); total += ok
            if "error" in hz("state", t=30): print("GAME GONE at floor", y, "line", k, lines[k][:90], (inst / "logs/latest.log").read_text(errors="replace")[-700:]); sys.exit(2)
        print(f"floor {y}: {total} blocks so far, {time.time()-t0:.0f} s", flush=True)
    script([f"/summon minecraft:{('cow','sheep','pig','chicken')[i%4]} {4+i%40*2} {Y[-1]+6 if not SMALL else 101} {4+i//40*4}" for i in range(30 if SMALL else 160)]); hz("save")
else:
    for k, v in (("enableVsync", "false"), ("maxFps", "260"), ("inactivityFpsLimit", "minimized"), ("renderDistance", "12")): hz("options-set", k, v)
    rows = []
    for name, pos in (("inside", f"/tp @s {S//2} 101 1.5 0 5"), ("above", "/tp @s -12 126 -12 -45 30"), ("away", f"/tp @s {S//2} 101 1.5 180 0")):
        # as a player: the game does not hide covered creatures for spectators
        hz("command", "/gamemode creative"); x, y, z = pos.split()[2:5]; hz("command", f"/setblock {int(float(x))} {int(y) - 1} {int(float(z) // 1)} minecraft:barrier") if name == "above" else None
        hz("command", pos); time.sleep(12); b = hz("bench", 12); q = " ".join(hz("command", "/tick query").get("chat", []))
        tick = [float(v) for v in re.findall(r"([\d.]+)ms", q)]
        rows.append([time.strftime("%F %T"), I, os.environ.get("HZ_PIN", "7ec3f5b"), os.environ.get("NOTE", ""), name, round(b["avg_fps"]), round(b["low_1pct_fps"]), round(b["low_01pct_fps"]), round(b["cpu"]["p50_ms"], 2), round(b["cpu"]["p99_ms"], 2), round((b.get("gpu") or {}).get("p50_ms", 0), 2), tick[0], *tick[2:5]])
        print(dict(zip("time instance pin note view fps low1 low01 cpu50 cpu99 gpu50 tick tick50 tick95 tick99".split(), rows[-1])))
    with open(H / "horizon/bench.csv", "a", newline="") as f: csv.writer(f).writerows(rows)
