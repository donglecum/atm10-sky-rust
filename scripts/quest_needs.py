#!/usr/bin/env python3
"""quest_needs.py <quest_book folder> <out.json>: what every quest task and reward asks for.

Output: {"quests": [{chapter,id,title,optional,deps,tasks:[...],rewards:[...]}], "ids": {kind: {id: [quest ids]}}}
kinds: item, item_tag, entity, structure, biome, dimension, advancement, fluid, block, reward_item, icon_item, table
"""
import json, pathlib, re, sys
from collections import defaultdict

TOK = re.compile(r'\s*(?:("(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\')|([{}\[\]:,;])|([^\s{}\[\]:,;"\']+))', re.S)


def parse(s):
    toks = []
    i = 0
    n = len(s)
    while i < n:
        m = TOK.match(s, i)
        if not m:
            break
        i = m.end()
        if m[1] is not None:
            toks.append(("s", re.sub(r"\\(.)", lambda k: {"n": "\n"}.get(k[1], k[1]), m[1][1:-1])))
        elif m[2] is not None:
            toks.append(("p", m[2]))
        else:
            toks.append(("w", m[3]))
    p = 0

    def val():
        nonlocal p
        k, v = toks[p]
        p += 1
        if k == "s":
            return v
        if k == "w":
            if v in ("true", "false"):
                return v == "true"
            try:
                return float(v.rstrip("dDfFLlbBsS")) if re.match(r"-?[\d.]", v) else v
            except ValueError:
                return v
        if v == "{":
            d = {}
            while toks[p] != ("p", "}"):
                if toks[p] == ("p", ","):
                    p += 1
                    continue
                key = toks[p][1]
                p += 1
                assert toks[p] == ("p", ":"), (key, toks[p])
                p += 1
                d[key] = val()
            p += 1
            return d
        if v == "[":
            a = []
            if toks[p][0] == "w" and toks[p + 1] == ("p", ";"):
                p += 2
            while toks[p] != ("p", "]"):
                if toks[p] == ("p", ","):
                    p += 1
                    continue
                a.append(val())
            p += 1
            return a
        raise ValueError((v, p))

    return val()


def item_of(it):
    if isinstance(it, str):
        return it, {}
    return (it or {}).get("id", "minecraft:air"), (it or {}).get("components", {}) or {}


def main():
    book, out = pathlib.Path(sys.argv[1]), sys.argv[2]
    lang = {}
    for f in sorted((book / "lang").rglob("*.snbt")):
        if "en_us" in str(f):
            try:
                lang.update(parse(f.read_text()))
            except Exception as e:  # a language file only gives titles
                print("lang", f, e, file=sys.stderr)
    quests, ids = [], defaultdict(lambda: defaultdict(list))

    def filt(expr):
        items = re.findall(r"\bitem\(([a-z0-9_.:/-]+)\)", expr)
        tags = re.findall(r"\bitem_tag\(([a-z0-9_.:/-]+)\)", expr)
        return items, tags

    for f in sorted((book / "chapters").glob("*.snbt")):
        ch = parse(f.read_text())
        for q in ch.get("quests", []):
            Q = dict(chapter=f.stem, id=q["id"], title=str(lang.get(f"quest.{q['id']}.title", ""))[:80], optional=bool(q.get("optional")), deps=q.get("dependencies", []), tasks=[], rewards=[])
            for t in q.get("tasks", []):
                ty = t.get("type", "?")
                T = dict(type=ty, id=t.get("id"), optional=bool(t.get("optional_task")))
                if ty == "item":
                    i, c = item_of(t.get("item"))
                    if "ftbfiltersystem:filter" in c:
                        T["filter"] = c["ftbfiltersystem:filter"]
                        T["items"], T["tags"] = filt(T["filter"])
                        T["rest"] = sorted(set(re.findall(r"\b([a-z_]+)\(", T["filter"])) - {"or", "item", "item_tag", "and"})
                    else:
                        T["items"], T["tags"] = [i], []
                        if c:
                            T["components"] = c
                    for x in T["items"]:
                        ids["item"][x].append(q["id"])
                    for x in T["tags"]:
                        ids["item_tag"][x].append(q["id"])
                else:
                    for k in ("entity", "entity_type_tag", "structure", "biome", "dimension", "advancement", "criterion", "fluid", "to_observe", "observe_type", "stage"):
                        if t.get(k) not in (None, ""):
                            T[k] = t[k]
                    for k in ("entity", "structure", "biome", "dimension", "advancement"):
                        if k in T:
                            ids[k][str(T[k])].append(q["id"])
                Q["tasks"].append(T)
            for r in q.get("rewards", []):
                R = dict(type=r.get("type"))
                if r.get("type") == "item":
                    R["item"] = item_of(r.get("item"))[0]
                    ids["reward_item"][R["item"]].append(q["id"])
                elif "table_id" in r:
                    R["table"] = r["table_id"]
                elif r.get("type") == "command":
                    R["command"] = r.get("command")
                Q["rewards"].append(R)
            quests.append(Q)
    for f in sorted((book / "reward_tables").glob("*.snbt")):
        for r in parse(f.read_text()).get("rewards", []):
            if "item" in r:
                ids["table_item"][item_of(r["item"])[0]].append(f.stem)
    json.dump(dict(quests=quests, ids=ids), open(out, "w"), indent=1)
    print("quests", len(quests), {k: len(v) for k, v in ids.items()})
    ty = defaultdict(int)
    for q in quests:
        for t in q["tasks"]:
            ty[t["type"]] += 1
    print(dict(ty), "quests without tasks", sum(not q["tasks"] for q in quests))


main()
