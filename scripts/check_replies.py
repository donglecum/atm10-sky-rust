#!/usr/bin/env python3
"""check_replies.py: ticks that edit `event.entity` (nbt, items, data) and can still answer `BlockEntityTickReply::Unchanged` afterwards without comparing:
the engine then THROWS THE EDITS AWAY (Ex Deorum: compost, melting and sifting stood still with all tests green). A hint list, read the places."""
import glob, os, re
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../mods-src/"); n = 0
for f in sorted(glob.glob(R + "*/src/**/*.rs", recursive=True) + glob.glob(R + "_upstream/*/src/**/*.rs", recursive=True)):
    if "/_jars/" in f or "/target/" in f: continue
    t = open(f, errors="ignore").read()
    for m in re.finditer(r"fn block_entity_tick\s*\(", t):
        i = t.find("{", m.end()); d = 0; j = i
        while j < len(t):
            d += (t[j] == "{") - (t[j] == "}"); j += 1
            if d == 0: break
        b = t[i:j]; w = [x.start() for x in re.finditer(r"event\.entity\.(nbt|items|data)\s*(\[[^\]]*\]\s*)?=[^=]|event\.entity\.(nbt|items|data)\.(insert|resize|remove)|set_int\(&mut event\.entity", b)]; u = [x for x in re.finditer(r"([^\n]*)BlockEntityTickReply::Unchanged", b)]
        if not w: continue
        late = [x for x in u if x.start() > w[0] and "if " not in x[1]]
        if late and not re.search(r"(before|old|previous)\s*[!=]=|[!=]=\s*(before|old|previous)", b): n += 1; print(f"{os.path.relpath(f, R)}:{t[:i + late[0].start()].count(chr(10)) + 1}: edits in line {t[:i + w[0]].count(chr(10)) + 1}, then Unchanged")
print(n, "places")
