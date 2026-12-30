#!/usr/bin/env python3
"""align_blocks.py <final folder> <instance> <vanilla-blocks.json> [--dry] [--report f]: give every block the original's own values.

Our blocks are declared in data/<mod>/horizon/block/*.json: a vanilla template plus what differs. This compares what a declaration comes to with
what the running original answered for the same block (final/blocks.json, scripts/java/zz_final.js) and writes the difference into the declaration:
hardness, blast resistance, right tool, light (also per state), slipperiness, sounds, map colour, piston, note block instrument, burning by lava,
replaceable, see-through. Rerunnable: a second run changes nothing. vanilla-blocks.json = scripts/server/vanilla_blocks.py."""
import argparse, bisect, collections, functools, io, itertools, json, os, pathlib, re, zipfile
from concurrent.futures import ProcessPoolExecutor
PUSH = {"NORMAL": "PUSH_PULL", "DESTROY": "POPPED", "BLOCK": "IMMOVEABLE", "PUSH_ONLY": "PUSH", "IGNORE": "IGNORE_ENTITY"}
NAME = re.compile(r"data/([^/]+)/horizon/block/(.+)\.json$"); STATE = re.compile(r"\{([^}]+)\}(?:\[(.*)\])?")
near = lambda a, b: abs(a - b) <= 1e-4 * max(1, abs(a), abs(b))
clean = lambda v: float(f"{v:.6g}")

def props(text):
    """'Block{a:b}[lit=true,facing=north]' -> {'lit': 'true', 'facing': 'north'}"""
    m = STATE.search(text); return dict(x.split("=", 1) for x in m[2].split(",")) if m and m[2] else {}

BOX = re.compile(r"AABB\[([^\]]+)\] -> \[([^\]]+)\]")
def boxes(text):
    """'[AABB[0.0, 0.0, 0.0] -> [1.0, 0.5, 1.0], ...]' -> ((0, 0, 0, 1, 0.5, 1), ...)"""
    return tuple(sorted(tuple(round(float(x), 5) for x in (a + ", " + b).split(",")) for a, b in BOX.findall(text)))
@functools.lru_cache(None)
def alike(a, b):
    """whether two lists of boxes fill the same space, however they are cut up (0.005 of a block does not count)"""
    if a == b: return True
    if not a or not b: return False
    cut = []
    for i in range(3):
        l = sorted({x for q in (*a, *b) for x in (q[i], q[i + 3])}); cut.append([x for k, x in enumerate(l) if not k or x - l[k - 1] > .005])
    def cells(q): return {c for s in q for c in itertools.product(*(range(bisect.bisect_right(cut[i], s[i] + .0025) - 1, bisect.bisect_right(cut[i], s[i + 3] + .0025) - 1) for i in range(3)))}
    return cells(a) == cells(b)

class Facts:
    def __init__(self, orig, vanilla, shapes=None):
        self.o, self.v = orig, vanilla; self.shapes = shapes or {}; self.at = {}; self.sounds = {}; colour = collections.defaultdict(collections.Counter)
        # the plainest block for a set of sounds: a full cube with the shortest name
        for i, r in sorted(vanilla.items(), key=lambda x: (not x[1]["full_collision"], len(x[0]), x[0])):
            s = r["sound"]; k = tuple(s[n].get("id", "minecraft:intentionally_empty") for n in ("break", "step", "place", "hit", "fall"))
            self.sounds.setdefault((k, round(s["volume"], 3), round(s["pitch"], 3)), i); self.sounds.setdefault(k, i); self.sounds.setdefault(k[0], i)
            if orig.get(i, {}).get("map") is not None: colour[r["map_color"]][orig[i]["map"]] += 1
        self.lines = {i: [(split(s), tidy(b)) for s, b in r["outlines"]] for i, r in vanilla.items() if "outlines" in r}
        self.colour = {c: n.most_common(1)[0][0] for c, n in colour.items()}

    def states(self, i):
        """[(state, outline, collision)] of the original's block"""
        if i not in self.at:
            s = self.shapes.get(i); l = [boxes(x) for x in s["l"]] if s else []; self.at[i] = [(split(st), l[int(a)], l[int(b)]) for st, a, b in (x.rsplit("|", 2) for x in s["of"].split(";"))] if s else []
        return self.at[i]
    def _in(self, t, state, l): v = self.v[t]["start"]; want = {**v, **{k: x for k, x in state.items() if k in v}}; return next((r[1:] for r in l if r[0] == want), None)
    def outline(self, t, state):
        """the template's outline in the state that comes nearest"""
        r = self._in(t, state, self.lines[t]) if t in self.lines else None; return r[0] if r else tidy(self.v[t]["outline"])
    def collision(self, t, state): r = self._in(t, state, self.states(t)); return r[1] if r else None

def light_table(o, p, tprops):
    """The original's light per state as a `state_light` table; None: not possible."""
    return table([(props(s), int(v)) for s, v in o["lights"]], p, tprops)
def table(rows, p, tprops):
    """[(state, value)] as a table over the fewest of OUR properties that tell the values apart; None: our block lacks a property that matters."""
    ours = dict(tprops)
    for k, v in (p.get("state_properties") or {}).items():
        ours[k] = [str(x) for x in v["values"]] if isinstance(v, dict) and "values" in v else ["true", "false"]
    names = [n for n in (rows[0][0] if rows else {}) if n in ours]
    for size in range(1, min(8, len(names)) + 1):
        for pick in itertools.combinations(sorted(names), size):
            seen = {}
            if all(seen.setdefault(tuple(r[n] for n in pick), v) == v for r, v in rows):
                if len(seen) > 1024: return None
                if any(ours[n] is not None and any(k[j] not in ours[n] for k in seen) for j, n in enumerate(pick)): return None
                n = collections.Counter(seen.values()); d = max(sorted(n), key=n.get)
                return {"properties": list(pick), "values": {",".join(k): v for k, v in sorted(seen.items()) if v != d}, "default": d}
    return None

BRIGHT = re.compile(r"enderio:(clear_glass|fused_quartz)_e(n?[amp])?(_|$)")  # shines by its place in the world: the state alone says 0, its tooltip "Emits Light"
split = lambda text: dict(x.split("=", 1) for x in text.split(",") if "=" in x)
tidy = lambda l: tuple(sorted(tuple(round(x, 5) for x in q) for q in l))
def said(t, state):
    """what a table of ours gives in a state; None: nothing"""
    names = t.get("properties") or ([t["property"]] if t.get("property") else []); b = t.get("values", {}).get(",".join(state.get(n, "") for n in names), t.get("default")); return None if b is None else tidy(b)
FULL = ((0, 0, 0, 1, 1, 1),); SPECIAL = ("connects_to", "thickness", "scaffolding_collision", "shapes_from_block_entity", "outline_context_shapes", "collision_context_shapes")
def shape(ident, d, v, F, o, note):
    """outline and collision as in the original, state by state"""
    rows = F.states(ident)
    if not rows or any(d.get(k) for k in SPECIAL) or not v["outline"] and "shapes" not in d: return  # fluids and the like have none
    if all(not a for _, a, _ in rows): note("shape: nothing to touch in the original", ident, 0, 0); return
    t = d["template"] if "template" in d else "minecraft:stone"; own = {k: d.get(k) for k in ("shapes", "collision_shapes")}
    line = [said(own["shapes"], s) if own["shapes"] else F.outline(t, s) for s, _, _ in rows]
    hit = [said(own["collision_shapes"] or own["shapes"], s) if own["collision_shapes"] or own["shapes"] else F.collision(t, s) for s, _, _ in rows]
    ok = all(b is not None and alike(a, b) for (_, a, _), b in zip(rows, line)); okc = all(b is None and own["shapes"] is None or b is not None and alike(c, b) for (_, _, c), b in zip(rows, hit))
    if ok and okc: return
    if o.get("entity") and all(a == FULL for _, a, _ in rows) and any(b != FULL for b in line): note("shape: made by the original's block entity", ident, 0, 0); return
    def write(l): return table(l, d, v["states"]) if len({x for _, x in l}) > 1 else {"default": l[0][1]}
    lists = lambda t: {k: ({a: [list(q) for q in b] for a, b in x.items()} if k == "values" else [list(q) for q in x] if k == "default" else x) for k, x in t.items()}
    out, col = write([(s, a) for s, a, _ in rows]), write([(s, c) for s, _, c in rows])
    if out is None or col is None: note("shape: our block lacks a property that matters", ident, len(rows), 0); return
    if not ok: note("shape", ident, 0, 0); d["shapes"] = lists(out)
    if all(a == c for _, a, c in rows) and "shapes" in d: d.pop("collision_shapes", None)
    else: note("collision", ident, 0, 0); d["collision_shapes"] = lists(col)

def correct(ident, decl, F, note):
    """The declaration with the original's values; `note(kind, id, original, ours)` for every difference."""
    o = F.o.get(ident); t = decl.get("template", "minecraft:stone"); v = F.v.get(t)
    if o is None or v is None or o.get("air"): return decl
    d = json.loads(json.dumps(decl)); p = d.setdefault("properties", {}); jt = F.o.get(t, {})
    def put(key, value, now, kind=None):
        note(kind or key, ident, value, now); p[key] = value
    for key, name in (("hardness", "hard"), ("explosion_resistance", "blast"), ("friction", "friction")):
        now = p.get(key, v[key])
        if o.get(name) is not None and not near(o[name], now): put(key, clean(o[name]), now)
    for key, name in (("requires_tool", "tool"), ("ignited_by_lava", "lava"), ("replaceable", "replaceable")):
        now = p.get(key, v[key])
        if o.get(name) is not None and o[name] != now: put(key, o[name], now)
    push = PUSH.get(o.get("piston")); now = p.get("push_reaction", v["push"])
    if push and push != now: put("push_reaction", push, now)
    now = p.get("instrument", v["instrument"])
    if o.get("instrument") and o["instrument"] != now: put("instrument", o["instrument"], now)
    now = p.get("map_color", F.colour.get(v["map_color"]))
    if o.get("map") is not None and o["map"] != now: put("map_color", o["map"], now)
    if o.get("sounds"):
        key = tuple(o["sounds"]); sv = tuple(round(x, 3) for x in o.get("sound_level", (1, 1))); s = F.v.get(p.get("sounds", t), v)["sound"]
        now = (tuple(s[n].get("id", "minecraft:intentionally_empty") for n in ("break", "step", "place", "hit", "fall")), round(s["volume"], 3), round(s["pitch"], 3)); want = F.sounds.get((key, *sv)) or F.sounds.get(key) or F.sounds.get(key[0])
        if now != (key, *sv):
            if want is None: note("sounds of the mod's own", ident, key[0], now[0][0])
            elif want != p.get("sounds"): put("sounds", want, p.get("sounds", t))
    if o.get("solid") is False and p.get("occludes", v["can_occlude"]): put("occludes", False, True)
    elif o.get("solid") is True and p.get("occludes") is False and "shapes" not in d and o.get("shape") == [[0, 0, 0, 1, 1, 1]] and (not o.get("entity") or ident.startswith("securitycraft:")):
        note("occludes again", ident, True, False); del p["occludes"]  # a whole cube without moving parts: nothing behind it needs drawing
    elif o.get("solid") is True and p.get("occludes") is False and "shapes" not in d: note("original hides what is behind, ours not", ident, True, False)
    if o.get("light") is not None and not p.get("dynamic_light") and not BRIGHT.match(ident):
        if o.get("lights"):
            table = light_table(o, d, v["states"])
            if table is None:  # our block has not got that property: at least the light it stands there with
                now = p.get("light", v["emission"] if not v["lights_vary"] else -1); note("light per state not expressible", ident, len(o["lights"]), None)
                if "state_light" not in d and int(o["light"]) != now: put("light", int(o["light"]), now)
            elif table != d.get("state_light"): note("state_light", ident, table, d.get("state_light", p.get("light", v["emission"]))); d["state_light"] = table
        elif "state_light" not in d:  # one light in all its states (a table of ours stands for light the original's block entity gives)
            now = p.get("light", v["emission"] if not v["lights_vary"] else -1)
            if int(o["light"]) != now: put("light", int(o["light"]), now)
        else: note("light only ours varies", ident, o["light"], None)
    for key, name in (("speed_factor", "speed"), ("jump_factor", "jump")):
        if o.get(name) is not None and not near(o[name], v[key]): note(key + " not declarable", ident, o[name], v[key])
    shape(ident, d, v, F, o, note)
    if not p: del d["properties"]
    return d

def rezip(data, F, note):
    """A package (or the archive inside it) with corrected declarations; None when nothing changed."""
    z = zipfile.ZipFile(io.BytesIO(data)); new = {}
    for n in z.namelist():
        if m := NAME.match(n):
            old = json.loads(z.read(n)); d = correct(f"{m[1]}:{m[2]}", old, F, note)
            if d != old: new[n] = json.dumps(d, separators=(",", ":")).encode()
        elif n.endswith("own_files.zip"):
            if (r := rezip(z.read(n), F, note)) is not None: new[n] = r
    if not new: return None
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as w:
        for i in z.infolist():
            c = zipfile.ZipInfo(i.filename, i.date_time); c.compress_type = i.compress_type; c.external_attr = i.external_attr; w.writestr(c, new.get(i.filename) or z.read(i.filename))
    return out.getvalue()

G = None
def start(a, b):
    global G; f = a.replace("blocks.json", "shapes.json"); G = Facts(json.load(open(a)), json.load(open(b)), json.load(open(f)) if os.path.exists(f) else None)
def one(job):
    f, dry = job; l = []; r = rezip(f.read_bytes(), G, lambda *a: l.append(a))
    if r is not None and not dry: t = f.with_suffix(".new"); t.write_bytes(r); t.replace(f)
    return f.name, l, r is not None

def main():
    a = argparse.ArgumentParser(); a.add_argument("final"); a.add_argument("instance", type=pathlib.Path); a.add_argument("vanilla"); a.add_argument("--dry", action="store_true"); a.add_argument("--report"); a.add_argument("--factors"); a = a.parse_args()
    files = sorted((*a.instance.glob("horizon-mods/*.hmod"), *a.instance.glob("horizon-native-mods/*.hmod")), key=lambda f: -f.stat().st_size); c = collections.defaultdict(list); n = 0
    with ProcessPoolExecutor(6, initializer=start, initargs=(a.final + "/blocks.json", a.vanilla)) as pool:
        for name, l, changed in pool.map(one, [(f, a.dry) for f in files]):
            n += changed
            for k, i, x, y in l: c[k].append((i, x, y))
    if a.factors:  # walking speed and jump height on a block: not declarable, zz_sky_items sets them
        f = collections.defaultdict(lambda: [1.0, 1.0])
        for j, k in enumerate(("speed_factor", "jump_factor")):
            for i, x, _ in c[k + " not declarable"]: f[i][j] = clean(x)
        pathlib.Path(a.factors).write_text("".join(f'    ("{i}", {float(s)!r}, {float(j)!r}),\n' for i, (s, j) in sorted(f.items())))
    if a.report: json.dump(c, open(a.report, "w"), indent=0)
    print(f"blocks: {len({x[0] for l in c.values() for x in l})} differ, {n} packages" + (" would be" if a.dry else "") + " corrected; " + ", ".join(f"{k} {len(l)}" for k, l in sorted(c.items(), key=lambda x: -len(x[1]))))
if __name__ == "__main__": main()
