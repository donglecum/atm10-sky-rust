#!/usr/bin/env python3
"""vanilla_blocks.py <cache folder of the game: .horizon-cache/mod-content/<hash>> <out.json>: vanilla's blocks as Horizon has them.

name -> its default state's row of gameplay-facts.json, plus "states" (property -> values), "lights_vary", "instrument", "outlines" (per state, where they differ). For align_blocks.py."""
import json, re, sys
D = sys.argv[1]; facts = json.load(open(D + "/facts.json")); names = [s[3] for s in facts["states"][:40000] if s[4]["id"].startswith("minecraft:")] ; tail = json.load(open(D + "/block-behaviours.json"))["states"]
first = {v: k for k, v in facts["defaults"].items() if k.startswith("minecraft:")}; light, rows, lines, dec = {}, {}, {}, json.JSONDecoder()
t = open(D + "/gameplay-facts.json", encoding="utf-8").read(1 << 28); i = t.index('{"id":0,')
for n in range(len(names)):
    o, e = dec.raw_decode(t, i); assert o["id"] == n; b = re.search(r"\{([^}]+)\}", names[n])[1]; light.setdefault(b, set()).add(o["emission"])
    lines.setdefault(b, []).append([(re.search(r"\[(.*)\]", names[n]) or ["", ""])[1], o.get("outline", [])])
    if n in first: rows[b] = {k: v for k, v in o.items() if k != "outline_edges"} | {"instrument": tail[n][-1], "start": dict(x.split("=", 1) for x in (re.search(r"\[(.*)\]", names[n]) or ["", ""])[1].split(",") if x)}
    if n + 1 < len(names): i = t.index("{", e)
for text in names:
    m = re.search(r"\{([^}]+)\}(?:\[(.*)\])?", text); st = rows[m[1]].setdefault("states", {})
    for x in (m[2] or "").split(","):
        if x: k, v = x.split("=", 1); v in st.setdefault(k, []) or st[k].append(v)
for b, l in light.items(): rows[b]["lights_vary"] = len(l) > 1
for b, l in lines.items():
    if len({json.dumps(x[1]) for x in l}) > 1: rows[b]["outlines"] = l  # state -> its outline, where they differ
json.dump(rows, open(sys.argv[2], "w")); print(len(rows), "vanilla blocks,", len(names), "states")
