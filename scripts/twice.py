#!/usr/bin/env python3
"""twice.py <mod folder>... [--fix]: finds a part attached with block_part AND as the block entity's part (within 3 lines): the game refuses to start
("X is attached to Y twice"). The block entity's part is asked for the block's hooks too, so --fix drops the block_part line."""
import pathlib, re, sys
fix = "--fix" in sys.argv; n = 0
ARG = lambda l: (m := re.search(r",\s*((?:\w+::)*\w+(?:\.clone\(\))?)\s*(?:\{[^}]*\}|\([^()]*\))?\s*\)\s*(?:;|\{|\.)", l)) and m[1].split("::")[-1].replace(".clone()", "")
for d in sys.argv[1:]:
    if d.startswith("--"): continue
    for f in sorted(pathlib.Path(d).glob("src/**/*.rs")):
        L = f.read_text(encoding="utf-8").split("\n"); drop = set()
        for i, l in enumerate(L):
            if ".block_part(" not in l or not (t := ARG(l)): continue
            for k in range(max(0, i - 3), min(len(L), i + 4)):
                if re.search(r"block_entity_part\(|\bentity\(r,", L[k]) and ARG(L[k]) == t: drop.add(i); break
        for i in sorted(drop): n += 1; print(f"{f}:{i + 1}: {L[i].strip()}")
        if fix and drop: f.write_text("\n".join(l for i, l in enumerate(L) if i not in drop), encoding="utf-8")
sys.exit(1 if n and not fix else 0)
