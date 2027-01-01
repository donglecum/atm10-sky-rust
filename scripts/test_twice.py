#!/usr/bin/env python3
"""Tests for twice.py: python3 scripts/test_twice.py"""
import contextlib, io, pathlib, tempfile, unittest

import twice

# Reduced from More Red 225e452 src/soldering.rs (fixed by 863ba17): the calls are six lines apart.
SOLDERING = '''
const TABLE: &str = "soldering_table";
const MENU: &str = "morered:soldering_table";

pub fn register(r: &mut dyn Registrar) {
    if let Ok(mut results) = RESULTS.lock() {
        results.clear();
        for &(result, _) in RECIPES {
            results.insert(result, r.item_key(result));
        }
    }
    let block = r.block_key("morered:soldering_table");
    r.block_part(block, Table);
    r.block_container(
        &block,
        ModContainer {
            slots: 1,
            menu: Some(MENU.to_owned()),
            ..ModContainer::default()
        },
    );
    let kind = r.block_entity_type(TABLE).blocks(&[TABLE]).build();
    let _ = r.block_entity_part(&kind, Table);
}
'''

ADJACENT = '''pub fn register(r: &mut dyn Registrar) {
    r.block_part(key, Table);
    let _ = r.block_entity_part(&kind, Table);
}
'''


def proven(text, mod_id="morered"):
    return twice.analyse(text, mod_id)[0]


def body(statements):
    return "fn register(r: &mut dyn Registrar) {\n" + statements + "\n}\n"


PAIR = '''let block = r.block_key("m:a");
r.block_part(block, Table);
let kind = r.block_entity_type("a").blocks(&["a"]).build();
let _ = r.block_entity_part(&kind, Table);'''


class Proven(unittest.TestCase):
    def test_more_red_regression(self):
        self.assertEqual(proven(SOLDERING), [(13, 23, "morered:soldering_table", "Table")])

    def test_fixed_more_red_is_clean(self):
        self.assertEqual(proven(SOLDERING.replace("    r.block_part(block, Table);\n", "")), [])

    def test_shapes_that_count(self):
        for text in (PAIR,
                     PAIR.replace("r.block_part(block, Table)", 'r.block_part(\n r.block_key("m:a"),\n Table { fast: true },\n)'),
                     PAIR.replace("let _ = r.block_entity_part(&kind, Table);",
                                  "if let Err(e) = r.block_entity_part(&kind, Table) { log(e); }")):
            self.assertEqual(len(proven(body(text), "m")), 1, text)

    def test_different_block(self):
        self.assertEqual(proven(body(PAIR.replace('block_key("m:a")', 'block_key("m:b")')), "m"), [])

    def test_bare_block_key_is_vanilla(self):
        self.assertEqual(proven(body(PAIR.replace('block_key("m:a")', 'block_key("a")')), "m"), [])

    def test_different_type(self):
        for other in ("Other", "gui::Table", "Table::new()", "table"):
            text = PAIR.replace("&kind, Table", f"&kind, {other}")
            self.assertEqual(proven(body(text), "m"), [], other)

    def test_comments_and_strings(self):
        for text in (PAIR.replace("r.block_part(block, Table);", "// r.block_part(block, Table);"),
                     PAIR.replace("r.block_part(block, Table);", "/* outer /* in */ r.block_part(block, Table); */"),
                     PAIR.replace("r.block_part(block, Table);", 'log("; r.block_part(block, Table);");'),
                     PAIR.replace("r.block_part(block, Table);", 'log(r#"; r.block_part(block, Table);"#);')):
            self.assertEqual(proven(body(text), "m"), [], text)

    def test_scopes(self):
        block, rest = PAIR.split("let kind")
        rest = "let kind" + rest
        for text in (body(block) + body(rest),
                     body(block + "if flag {\n" + rest + "\n}"),
                     body("{\n" + block + "}\n" + rest),
                     body(PAIR.replace("r.block_part(block, Table);", "match x { A => r.block_part(block, Table), _ => {} }")),
                     body(PAIR.replace("r.block_part(", "#[cfg(feature = \"x\")]\nr.block_part(")),
                     "#[cfg(test)]\nmod tests {\n" + body(PAIR) + "}\n"):
            self.assertEqual(proven(text, "m"), [], text)

    def test_untraced_values(self):
        for text in (PAIR.replace('r.block_key("m:a")', "choose()"),
                     PAIR.replace("r.block_part(block", "let block = other;\nr.block_part(block"),
                     PAIR.replace("r.block_part(block", "block = other;\nr.block_part(block"),
                     "for block in blocks {\n" + PAIR.split("\n", 1)[1] + "\n}",
                     PAIR.replace('blocks(&["a"])', "blocks(&NAMES)")):
            self.assertEqual(proven(body(text), "m"), [], text)


class CommandLine(unittest.TestCase):
    def run_on(self, source, *flags):
        with tempfile.TemporaryDirectory() as d:
            root = pathlib.Path(d)
            (root / "src").mkdir()
            (root / "horizon-mod.toml").write_text('id = "morered"\n')
            (root / "src/a.rs").write_text(source)
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                code = twice.main([d, *flags])
            return code, out.getvalue(), (root / "src/a.rs").read_text()

    def test_fix_leaves_new_findings_alone(self):
        code, out, after = self.run_on(SOLDERING, "--fix")
        self.assertEqual((code, after), (1, SOLDERING))
        self.assertIn("[proven]", out)

    def test_fix_still_drops_nearby_lines_once(self):
        code, out, after = self.run_on(ADJACENT, "--fix")
        self.assertEqual(code, 0)
        self.assertNotIn("block_part(", after)
        self.assertIn("block_entity_part(", after)
        self.assertEqual(out.count("a.rs:"), 1)

    def test_nearby_on_proven_different_blocks_is_dropped(self):
        source = body('r.block_part(r.block_key("morered:a"), Table);\n'
                      'let kind = r.block_entity_type("b").blocks(&["b"]).build();\n'
                      'let _ = r.block_entity_part(&kind, Table);')
        self.assertEqual(self.run_on(source, "--fix"), (0, "", source))

    def test_commented_out_call_is_not_nearby(self):
        source = ADJACENT.replace("    r.block_part", "    // r.block_part")
        self.assertEqual(self.run_on(source)[:2], (0, ""))


if __name__ == "__main__":
    unittest.main()
