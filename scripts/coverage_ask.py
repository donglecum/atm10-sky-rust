#!/usr/bin/env python3
"""coverage_ask.py <coverage dir>: ask the running game which of the 'missing' ids exist after all (made in code). Writes <dir>/in-game.json, read by coverage.py."""
import json, pathlib, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent)); from quest_check import script, CMD
D = pathlib.Path(sys.argv[1]); ids = sorted({l.strip() for f in D.glob("*.md") for l in f.read_text().split("## Exist")[0].splitlines() if re.fullmatch(r"[a-z0-9_]+:[a-z0-9_/.-]+", l.strip())})
probe = script([CMD["item"].format(i) for i in ("minecraft:stone", "minecraft:no_such_item")])
if "Test failed" not in probe[0] or "Unknown item" not in probe[1]: sys.exit(f"NO ANSWER: {probe}")
out = script([CMD["item"].format(i) for i in ids])
have = [i for i, l in zip(ids, out) if "Test failed" in l]; no = sum("Unknown item" in l for l in out)
if len(out) != len(ids) or len(have) + no != len(ids): sys.exit(f"NO ANSWER: {len(out)} of {len(ids)}, {len(have)} exist, {no} unknown, e.g. {[l for l in out if 'Test failed' not in l and 'Unknown item' not in l][:2]}")
(D / "in-game.json").write_text(json.dumps(have)); print(len(ids), "asked,", len(have), "exist in the game")
