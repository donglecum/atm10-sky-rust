"""python3 -m unittest scripts/server/test_align_final.py: the parts of the last Sky step that decide what may be written."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import machine_shape as ms, loot_shape as ls, item_facts as f
class Machines(unittest.TestCase):
    ours = [{"type": "m:press", "input": {"tag": "c:ingots/iron"}, "output": {"id": "m:plate", "count": 2}, "time": 20}, {"type": "m:press", "input": {"item": "m:x"}, "output": {"id": "m:y"}, "time": 40}]
    def shapes(self, orig): return ms.Shapes({"m:press": self.ours}, {"m:press": orig})
    def test_the_originals_recipe_takes_our_spelling(self):
        d = {"type": "m:press", "input": "#c:ingots/tin", "output": {"item": "m:tin", "count": 3}, "time": 5}
        self.assertEqual(self.shapes([d]).build(d), {"type": "m:press", "input": {"tag": "c:ingots/tin"}, "output": {"id": "m:tin", "count": 3}, "time": 5})
    def test_a_place_our_files_never_have_is_refused(self):
        d = {"type": "m:press", "input": "m:x", "output": "m:y", "time": 5, "heat": 7}; e = {**d, "heat": 8}
        with self.assertRaises(ms.No): self.shapes([d, e]).build(d)
    def test_an_unknown_kind_is_refused(self):
        with self.assertRaises(ms.No): self.shapes([]).build({"type": "m:other"})
class Drops(unittest.TestCase):
    def test_spelling_is_no_difference(self):
        a = {"pools": [{"rolls": 1.0, "condition": {"type": "minecraft:survives_explosion"}, "entries": [{"type": "minecraft:item", "name": "m:x"}]}]}
        b = {"pools": [{"rolls": 1, "bonus_rolls": 0.0, "entries": [{"type": "minecraft:item", "name": "m:x"}]}]}
        self.assertEqual(ls.does(a), ls.does(b))
    def test_a_table_that_copies_contents_stays(self):
        self.assertTrue(ls.keeps({"pools": [{"entries": [{"type": "minecraft:item", "name": "m:x", "modifier": {"type": "minecraft:copy_components"}}]}]}))
class Items(unittest.TestCase):
    def test_old_attribute_names(self): self.assertEqual([f.short(x) for x in ("minecraft:generic.armor", "minecraft:player.block_break_speed", "a:b.c")], ["minecraft:armor", "minecraft:block_break_speed", "a:b.c"])
    def test_burn_times(self): self.assertEqual([f.burn(x) for x in (200, {"type": "minecraft:div", "left": 300}, {"type": "minecraft:other"})], [200, 300, -1])
if __name__ == "__main__": unittest.main()
