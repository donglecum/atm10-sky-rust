#!/usr/bin/env python3
"""check_parts.py <mod folder>...: one struct given to both `block_entity_part` and `block_part` of the same mod: the engine attaches both to the block and refuses the start
("X is attached to Y twice"). `block_entity_part` attaches the block half by itself: leave the second call out for the blocks of that block entity type (other blocks may keep it, so a hit is only a hint). Prints only what looks wrong (the same struct name in both calls)."""
import pathlib, re, sys
bad = 0
for m in sys.argv[1:]:
    t = "\n".join(f.read_text(errors="replace") for f in pathlib.Path(m).glob("src/**/*.rs"))
    b = set(re.findall(r"\.block_entity_part\(\s*&?[^,()]+,\s*([A-Z]\w+)", t)); c = set(re.findall(r"\.block_part\(\s*[^,]+,\s*([A-Z]\w+)", t))
    for x in sorted(b & c): print(pathlib.Path(m).name, x); bad = 1
sys.exit(bad)
