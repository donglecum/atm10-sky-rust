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
    def test_centrifuge_keeps_the_measured_honey_output(self):
        # Sky final, productivebees:centrifuge/honeycomb_draconic. Rust needs the explicit fluid.
        t = "productivebees:centrifuge"
        fluid = {"fluid": "productivebees:honey", "amount": 100}
        d = {"type": t, "fluid": fluid, "processingTime": 0}
        shapes = ms.Shapes({t: [d]}, {t: [d]})
        raw = {"type": t}
        measured = {"fluid": fluid, "processingTime": 0}
        self.assertEqual(ms.undefault(measured, raw, shapes.common[t]), {"fluid": fluid})
        self.assertEqual(ms.undefault(measured, {"type": "m:other"}, shapes.common[t]), {})
    def test_an_unknown_kind_is_refused(self):
        with self.assertRaises(ms.No): self.shapes([]).build({"type": "m:other"})
class Drops(unittest.TestCase):
    def test_spelling_is_no_difference(self):
        a = {"pools": [{"rolls": 1.0, "condition": {"type": "minecraft:survives_explosion"}, "entries": [{"type": "minecraft:item", "name": "m:x"}]}]}
        b = {"pools": [{"rolls": 1, "bonus_rolls": 0.0, "entries": [{"type": "minecraft:item", "name": "m:x"}]}]}
        self.assertEqual(ls.does(a), ls.does(b))
    def test_a_table_that_copies_contents_stays(self):
        self.assertTrue(ls.keeps({"pools": [{"entries": [{"type": "minecraft:item", "name": "m:x", "modifier": {"type": "minecraft:copy_components"}}]}]}))
class Filters(unittest.TestCase):
    def test_what_the_original_has_comes_back_unless_it_is_here_under_another_name(self):
        import align_final as a
        r = lambda x, y: {"type": "minecraft:crafting_shapeless", "ingredients": [x], "result": {"id": y}}
        rec = {"skypack:m/swapped": r("m:a", "m:new"), "m:other_name": r("m:b", "m:c")}
        taken = {"m:feed": r("m:seed", "m:feed"), "m:swapped": r("m:a", "m:old"), "m:doubled": r("m:b", "m:c"), "m:removed_there": r("m:q", "m:z")}
        self.assertEqual(a.wrongly_out(rec, taken, {k: v for k, v in taken.items() if k != "m:removed_there"}), {"m:feed"})
class Doubles(unittest.TestCase):
    def test_only_the_word_for_word_second_copy_goes(self):
        import align_final as a
        r = lambda t, x, n=1: {"type": t, "ingredient": x, "result": {"id": "m:y", "count": n}}
        rec = {"m:one": r("smelting", "m:a"), "m:one_2": {**r("minecraft:smelting", "m:a"), "category": "misc"}, "m:smoke": r("smoking", "m:a"), "m:more": r("smelting", "m:a", 2),
               "p:x": r("smelting", "m:b"), "p:y": r("smelting", "m:b")}
        self.assertEqual(a.doubles(rec, {"m:one": {}}), {"m:one_2"})
class Items(unittest.TestCase):
    def test_old_attribute_names(self): self.assertEqual([f.short(x) for x in ("minecraft:generic.armor", "minecraft:player.block_break_speed", "a:b.c")], ["minecraft:armor", "minecraft:block_break_speed", "a:b.c"])
    def test_burn_times(self): self.assertEqual([f.burn(x) for x in (200, {"type": "minecraft:div", "left": 300}, {"type": "minecraft:other"})], [200, 300, -1])
if __name__ == "__main__": unittest.main()
