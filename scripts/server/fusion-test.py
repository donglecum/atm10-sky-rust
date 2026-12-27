#!/usr/bin/env python3
"""fusion-test.py [recipe path...]: Draconic Evolution's fusion crafting in the running game: core, twelve chaotic injectors, the recipe's items, power by command."""
import json, os, re, subprocess, sys, time
HZ = os.path.expanduser("~/horizon/bin/hz"); env = dict(os.environ, HZ_PIN="4d72ee1"); R = "mods-src/draconicevolution/data/draconicevolution/recipe/"
TAG = {"c:nether_stars": "minecraft:nether_star", "c:ingots/draconium_awakened": "draconicevolution:awakened_draconium_ingot", "c:ingots/draconium": "draconicevolution:draconium_ingot"}
def c(s): return " | ".join(json.loads(subprocess.run(["timeout", "30", HZ, "command", s], capture_output=True, text=True, env=env).stdout or "{}").get("chat", []))
def item(i): i = i.get("ingredient", i) if isinstance(i, dict) else i; i = ("#" + i["tag"] if "tag" in i else i["item"]) if isinstance(i, dict) else i; return TAG.get(i[1:], i) if i[0] == "#" else i
P = [(x, y, z, f) for x, f in ((-4, "east"), (4, "west")) for y in (120, 122) for z in (-2, 0, 2)]
def look(): return {k: v for k, v in re.findall(r"(Status|Recipe|Crafting|ProgressEnergy|CraftTicks|energy): (-?\d+)", c("/data get block 0 121 0"))}
def slot(p, s=0): m = re.search(r"\{[^{}]*Slot: %db[^{}]*\}" % s, c("/data get block %d %d %d Items" % p[:3])); return re.sub(r'count: |Slot: \d+b|id: |[{}" ]', "", m[0]) if m else "-"
for r in sys.argv[1:] or ["components/awakened_core", "components/chaotic_core", "machines/reactor_core"]:
    d = json.load(open(R + r + ".json")); ing = [item(i) for i in d["ingredients"]]; cat = d["catalyst"]; cat = item(cat) if "items" not in cat else cat["items"]
    c("/gamemode creative"); c("/fill -6 120 -6 8 126 8 minecraft:air"); c("/tp @s 0.5 120 -5"); c("/setblock 0 121 0 draconicevolution:crafting_core")
    for (x, y, z, f), i in zip(P, ing): c(f"/setblock {x} {y} {z} draconicevolution:chaotic_crafting_injector[facing={f}]"); time.sleep(.1); a = c(f"/item replace block {x} {y} {z} container.0 with {i} 2"); "eplac" in a or print("REFUSED", i, a[:120])
    time.sleep(.5); a = c(f"/item replace block 0 121 0 container.0 with {cat} 2"); "eplac" in a or print("REFUSED", cat, a[:120])
    c("/data merge block 0 121 0 {energy:1500000000}"); time.sleep(1.5); b = look(); print(r, "->", d["result"]["id"], "| before:", b)
    c("/data merge block 0 121 0 {Crafting:1b,ProgressEnergy:0L,CraftTicks:0}"); t = time.time()
    while time.time() - t < 90:
        time.sleep(2); o = slot((0, 121, 0), 1)
        if o != "-": break
    e = look(); print("   after %d s: output %s, catalyst left %s, injectors %s, power used %s of %s" % (time.time() - t, o, slot((0, 121, 0)), [slot(p).split(",")[0] for p in P[:len(ing)]], 1500000000 - int(e.get("energy", 0)), d["totalEnergy"]), "" if o != "-" else e)
