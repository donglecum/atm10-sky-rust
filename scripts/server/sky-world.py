#!/usr/bin/env python3
"""sky-world.py <new world> [template world]: a new, empty Skyblock world in the instance $INST (default `atm10`; level.dat and world_gen_settings.dat of an existing world,
the preset's generators and `horizon:world_preset` = skyblockbuilder:skyblock put in, no land, no player). For tests without the Create World screen."""
import gzip, json, os, pathlib, shutil, struct, sys
S = pathlib.Path.home() / ".local/share/horizon/instances"  # INST=<instance> for the new world, TINST=<instance> that holds the template world
I = S / os.environ.get("INST", "atm10") / "saves"; N = I / sys.argv[1]; T = S / os.environ.get("TINST", "atm10") / "saves" / (sys.argv[2] if len(sys.argv) > 2 else "SLIM5")
R = pathlib.Path(__file__).resolve().parents[2] / "mods-src/skyblockbuilder/data/skyblockbuilder/worldgen/world_preset/skyblock.json"
FM = {1: ">b", 2: ">h", 3: ">i", 4: ">q", 5: ">f", 6: ">d"}
def rd(b, p, t):
    if t in FM: n = struct.calcsize(FM[t]); return (t, struct.unpack_from(FM[t], b, p)[0]), p + n
    if t in (7, 11, 12):
        n = struct.unpack_from(">i", b, p)[0]; s = {7: 1, 11: 4, 12: 8}[t]; return (t, b[p + 4:p + 4 + n * s]), p + 4 + n * s
    if t == 8: n = struct.unpack_from(">H", b, p)[0]; return (8, b[p + 2:p + 2 + n]), p + 2 + n
    if t == 9:
        e = b[p]; n = struct.unpack_from(">i", b, p + 1)[0]; p += 5; l = []
        for _ in range(n): v, p = rd(b, p, e); l.append(v)
        return (9, (e, l)), p
    d = {}
    while b[p]:
        e = b[p]; n = struct.unpack_from(">H", b, p + 1)[0]; k = b[p + 3:p + 3 + n].decode(); d[k], p = rd(b, p + 3 + n, e)
    return (10, d), p + 1
def wr(v):
    t, x = v
    if t in FM: return struct.pack(FM[t], x)
    if t in (7, 11, 12): return struct.pack(">i", len(x) // {7: 1, 11: 4, 12: 8}[t]) + x
    if t == 8: return struct.pack(">H", len(x)) + x
    if t == 9: return bytes([x[0]]) + struct.pack(">i", len(x[1])) + b"".join(map(wr, x[1]))
    return b"".join(bytes([w[0]]) + struct.pack(">H", len(k.encode())) + k.encode() + wr(w) for k, w in x.items()) + b"\0"
def load(p): b = gzip.decompress(p.read_bytes()); return rd(b, 3 + struct.unpack_from(">H", b, 1)[0], 10)[0]
def save(p, v): p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(gzip.compress(b"\x0a\0\0" + wr(v)))
def nbt(j):
    if isinstance(j, bool): return (1, int(j))
    if isinstance(j, int): return (3, j)
    if isinstance(j, float): return (6, j)
    if isinstance(j, str): return (8, j.encode())
    if isinstance(j, list): l = [nbt(x) for x in j]; return (9, (l[0][0] if l else 0, l))
    return (10, {k: nbt(v) for k, v in j.items()})
if N.exists(): sys.exit(f"{N} exists already")
g = load(T / "data/minecraft/world_gen_settings.dat"); d = g[1]["data"][1]
print("before:", d.get("horizon:world_preset"), [k for k in d if k != "dimensions"])
for k, v in json.loads(R.read_text())["dimensions"].items(): d["dimensions"][1][k] = nbt(v)
d["horizon:world_preset"] = (8, b"skyblockbuilder:skyblock"); save(N / "data/minecraft/world_gen_settings.dat", g)
l = load(T / "level.dat"); D = l[1]["Data"][1]; print("level:", {k: (v[1] if v[0] != 10 else "...") for k, v in D.items() if k not in ("DataPacks", "enabled_features", "ServerBrands")})
D["LevelName"] = (8, sys.argv[1].encode()); D.pop("Player", None); D.pop("singleplayer_uuid", None)
if "initialized" in D: D["initialized"] = (1, 0)
save(N / "level.dat", l); print("made", N)
