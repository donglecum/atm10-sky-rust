#!/usr/bin/env python3
"""tests of align_blocks.py on made-up blocks: python3 scripts/server/test_align_blocks.py"""
import io, json, os, sys, unittest, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import align_blocks as ab
def sound(n): return {"volume": 1.0, "pitch": 1.0, **{k: {"id": f"minecraft:block.{n}.{k}"} for k in ("break", "step", "place", "hit", "fall")}}
def row(**k): return {"hardness": 1.5, "explosion_resistance": 6.0, "friction": 0.6, "speed_factor": 1.0, "jump_factor": 1.0, "requires_tool": True, "ignited_by_lava": False, "replaceable": False, "push": "PUSH_PULL",
                      "instrument": "BASEDRUM", "map_color": 7, "can_occlude": True, "emission": 0, "lights_vary": False, "full_collision": True, "states": {}, "start": {}, "outline": [[0, 0, 0, 1, 1, 1]], "sound": sound("stone"), **k}
SLAB = [["type=bottom", [[0, 0, 0, 1, .5, 1]]], ["type=top", [[0, .5, 0, 1, 1, 1]]]]
VAN = {"minecraft:slab": row(outline=[[0, 0, 0, 1, .5, 1]], outlines=SLAB, states={"type": ["bottom", "top"]}, start={"type": "bottom"}), "minecraft:stone": row(), "minecraft:oak_planks": row(hardness=2.0, sound=sound("wood"), map_color=9), "minecraft:furnace": row(lights_vary=True, states={"lit": ["true", "false"], "facing": ["north", "south"]})}
def orig(**k): return {"hard": 1.5, "blast": 6, "friction": 0.6, "speed": 1, "jump": 1, "tool": True, "lava": False, "replaceable": False, "piston": "NORMAL", "instrument": "BASEDRUM", "map": 11, "solid": True, "light": 0, "air": False,
                       "sounds": [f"minecraft:block.stone.{k}" for k in ("break", "step", "place", "hit", "fall")], "sound_level": [1, 1], **k}
JAVA = {"minecraft:stone": orig(), "minecraft:oak_planks": orig(map=13)}
A = lambda *b: "[" + ", ".join(f"AABB[{x[0]}, {x[1]}, {x[2]}] -> [{x[3]}, {x[4]}, {x[5]}]" for x in b) + "]"
LOW, HIGH, CUBE, NONE = A((0.0, 0.0, 0.0, 1.0, 0.5, 1.0)), A((0.0, 0.5, 0.0, 1.0, 1.0, 1.0)), A((0.0, 0.0, 0.0, 1.0, 1.0, 1.0)), "[]"
class T(unittest.TestCase):
    def fix(self, o, d, i="a:b"): self.notes = []; return ab.correct(i, d, ab.Facts({**JAVA, "a:b": o}, VAN), lambda *a: self.notes.append(a))
    def test_same_stays_untouched(self): d = {"template": "minecraft:stone", "item": True}; self.assertEqual(self.fix(orig(), d), d); self.assertEqual(self.notes, [])
    def test_values(self):
        d = self.fix(orig(hard=2, tool=False, lava=True, piston="DESTROY", map=13, sounds=[f"minecraft:block.wood.{k}" for k in ("break", "step", "place", "hit", "fall")]), {"template": "minecraft:stone"})
        self.assertEqual(d["properties"], {"hardness": 2.0, "requires_tool": False, "ignited_by_lava": True, "push_reaction": "POPPED", "map_color": 13, "sounds": "minecraft:oak_planks"})
    def test_twice_changes_nothing(self):
        o = orig(hard=0.3, light=9, solid=False); d = self.fix(o, {"template": "minecraft:furnace"}); self.assertEqual(self.fix(o, d), d); self.assertEqual(d["properties"]["light"], 9); self.assertFalse(d["properties"]["occludes"])
    def test_light_by_state(self):
        o = orig(lights=[[f"Block{{a:b}}[facing={f},lit={l}]", 13 if l == "true" else 0] for f in ("north", "south") for l in ("true", "false")])
        self.assertEqual(self.fix(o, {"template": "minecraft:furnace"})["state_light"], {"properties": ["lit"], "values": {"true": 13}, "default": 0})
        self.fix(o, {"template": "minecraft:stone"}); self.assertEqual(self.notes[0][0], "light per state not expressible")
        self.assertIn("state_light", self.fix(o, {"template": "minecraft:stone", "state_properties": {"lit": {"type": "boolean"}}}))
    def test_our_own_light_table_stays(self): t = {"properties": ["on"], "values": {"true": 7}, "default": 0}; self.assertEqual(self.fix(orig(), {"template": "minecraft:stone", "state_light": t})["state_light"], t)
    def test_whole_cubes_hide_what_is_behind(self):
        d = {"template": "minecraft:stone", "properties": {"occludes": False}}; cube = [[0, 0, 0, 1, 1, 1]]
        self.assertEqual(self.fix(orig(shape=cube, entity=False), d), {"template": "minecraft:stone"}); self.assertEqual(self.fix(orig(shape=cube, entity=True), d), d); self.assertEqual(self.fix(orig(shape=[[0, 0, 0, 1, 0.5, 1]], entity=False), d), d)
    def shaped(self, shapes, d, o=None): self.notes = []; return ab.correct("a:b", d, ab.Facts({**JAVA, "a:b": o or orig()}, VAN, {"minecraft:slab": {"l": [LOW, HIGH], "of": "type=bottom|0|0;type=top|1|1"}, "minecraft:stone": {"l": [CUBE], "of": "|0|0"}, "a:b": shapes}), lambda *a: self.notes.append(a))
    def test_shape(self):
        s = {"l": [LOW, HIGH], "of": "type=bottom|0|0;type=top|1|1"}; low = [[0, 0, 0, 1, .5, 1]]
        self.assertEqual(self.shaped(s, {"template": "minecraft:slab"}), {"template": "minecraft:slab"})  # the template has it already
        self.assertEqual(self.shaped({"l": [LOW], "of": "|0|0"}, {"template": "minecraft:stone"})["shapes"], {"default": low})
        d = self.shaped({"l": [LOW, NONE], "of": "|0|1"}, {"template": "minecraft:stone"}); self.assertEqual((d["shapes"]["default"], d["collision_shapes"]["default"]), (low, [])); self.assertEqual(self.shaped({"l": [LOW, NONE], "of": "|0|1"}, d), d)
        d = self.shaped(s, {"template": "minecraft:stone", "state_properties": {"type": {"type": "enum", "values": ["bottom", "top"]}}}); self.assertEqual(d["shapes"]["properties"], ["type"]); self.assertEqual(self.shaped(s, d), d)
        self.assertNotIn("shapes", self.shaped(s, {"template": "minecraft:stone"})); self.assertEqual(self.notes[0][0], "shape: our block lacks a property that matters")
        self.assertNotIn("shapes", self.shaped({"l": [NONE], "of": "|0|0"}, {"template": "minecraft:stone"}))
        half = {"template": "minecraft:stone", "shapes": {"default": low}}; self.assertEqual(self.shaped({"l": [CUBE], "of": "|0|0"}, half, orig(entity=True)), half)
    def test_same_space_cut_otherwise(self): self.assertTrue(ab.alike(((0, 0, 0, 1, 1, 1),), ((0, 0, 0, .5, 1, 1), (.5, 0, 0, 1, 1, 1)))); self.assertFalse(ab.alike(((0, 0, 0, 1, 1, 1),), ((0, 0, 0, .5, 1, 1), (.6, 0, 0, 1, 1, 1))))
    def test_unknown_block_or_template(self):
        d = {"template": "other:thing"}; self.assertEqual(self.fix(orig(hard=9), d), d); self.assertEqual(self.fix(orig(hard=9), {"template": "minecraft:stone"}, "a:c"), {"template": "minecraft:stone"})
    def test_archive_in_a_package(self):
        def pack(files):
            b = io.BytesIO()
            with zipfile.ZipFile(b, "w") as z: [z.writestr(n, c) for n, c in files.items()]
            return b.getvalue()
        F = ab.Facts({**JAVA, "a:b": orig(hard=5)}, VAN); inner = pack({"data/a/horizon/block/b.json": '{"template": "minecraft:stone"}', "x": "1"}); r = ab.rezip(pack({"assets/a/own_files.zip": inner, "y": "2"}), F, lambda *a: None)
        z = zipfile.ZipFile(io.BytesIO(r)); self.assertEqual(z.read("y"), b"2"); i = zipfile.ZipFile(io.BytesIO(z.read("assets/a/own_files.zip"))); self.assertEqual(json.loads(i.read("data/a/horizon/block/b.json"))["properties"]["hardness"], 5); self.assertEqual(i.read("x"), b"1")
        self.assertIsNone(ab.rezip(r, F, lambda *a: None))
if __name__ == "__main__": unittest.main()
