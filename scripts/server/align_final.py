#!/usr/bin/env python3
"""align_final.py <final folder> <instance> [--items items.json] [--report file.json] [--kinds n] [--dry]
Last step of the Sky pack: makes recipes, drop tables and item/block/fluid groups (tags) end as they end in the RUNNING original (scripts/java/zz_final.js wrote
that down, after its scripts, conditions and Almost Unified). Reads the finished instance (packages and jars) as the game does, compares, and writes
ONE data-only package `zz_original` into it. Its files lie in jars/ (the engine reads a [[jar]] layer without the rule that a package keeps to its own
names) and it sorts last, so its files win: corrected and missing recipes under the ORIGINAL's names, a filter for what must go, whole tags
("replace": true). Running it again starts from the instance without its own earlier result. The game's own newer data stays.
Never guesses: an unknown item, an empty tag or a special ingredient leaves our recipe as it is and goes into the report."""
import collections, fnmatch, glob, hashlib, io, json, os, pickle, re, sys, zipfile
P = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [P, P + "/server"]; import recipe_compare as rc, machine_shape as ms, loot_shape as ls
from machine_repair import cutting
H = os.path.expanduser("~"); V = H + "/.local/share/horizon-launcher/minecraft/versions/"; ID = "zz_original"
AS_WRITTEN = {"immersiveengineering", "modern_industrialization"}  # these mods of ours read the original's own spelling of all their kinds (tests in the mods: the whole list reads)
UNREAD = {"integrateddynamics:squeezer_facade", "integrateddynamics:mechanical_squeezer_facade"}  # files of these kinds exist, but no mod of ours registers the kind (the game log: "unregistered recipe serializer")
RENAMED = {"minecraft:chain": "minecraft:iron_chain", "minecraft:grass": "minecraft:short_grass"}
COOK = ("smelting", "blasting", "smoking", "campfire_cooking")
KINDS = {"minecraft:" + k for k in ("crafting_shaped", "crafting_shapeless", "stonecutting", "smithing_transform") + COOK}
SAME_AS = {"cucumber:shaped_no_mirror": "minecraft:crafting_shaped", "kubejs:shaped": "minecraft:crafting_shaped", "kubejs:shapeless": "minecraft:crafting_shapeless"}  # a mirrored pattern works here too; none of Sky's KubeJS recipes uses more than the plain fields
q = lambda t: t if ":" in t else "minecraft:" + t
KEEP = {"ars_nouveau:caster_tome", "pneumaticcraft:heat_properties"}  # written another way on purpose by our mods, their contents were checked with each mod
NAMED = {"botanypots:block_derived_crop": "botanypots:crop", "botanypots:block_derived_soil": "botanypots:soil"}  # the original writes these out in full
class No(Exception): pass

def files(z, rx):
    for n in z.namelist():
        if m := rx.fullmatch(n):
            try: yield m, json.loads(z.read(n))
            except ValueError: pass

class Ours:
    """the finished instance: recipes after filters, tags after joining, item ids"""
    def __init__(self, inst, game_items):
        self.rec, self.tags, self.items, self.where, filters, self.ffiles, self.loot, self.looks = {}, {}, set(game_items), {}, [], {}, {}, {}; mine = own_jar(inst)
        rx = re.compile(r"data/([^/]+)/(recipe|recipe_filter|loot_table|tags/item|tags/block|tags/fluid)/(.+)\.json"); base = V + "26.4.1/26.4.1.jar"
        packs = sorted(p for d in ("horizon-mods", "horizon-native-mods", "jars") for p in glob.glob(f"{inst}/{d}/*") if p.endswith((".hmod", ".jar")) and not p.endswith(f"/{ID}.hmod") and os.path.basename(p) != mine)
        for kind, l in convention().items():
            for t, v in l: self.tags.setdefault((kind, t), []).extend((x, False) for x in v)
        for p in [base] + packs:
            with zipfile.ZipFile(p) as z:
                for m, d in files(z, rx):
                    i = f"{m[1]}:{m[3]}"
                    if m[2] == "recipe": self.rec[i] = d; self.where[i] = "game" if p == base else os.path.basename(p)
                    elif m[2] == "loot_table": self.loot[i] = d
                    elif m[2] == "recipe_filter": filters += d.get("filters", []); self.ffiles[i] = d.get("filters", [])
                    else:
                        l = self.tags.setdefault((m[2][5:], i), [])
                        if d.get("replace") is True: l.clear()
                        name = lambda x: x if isinstance(x, str) else x["id"]
                        l += [(name(x), isinstance(x, dict) and x.get("remove") is True) for x in d.get("values", [])] + [(name(x), True) for x in d.get("remove", [])]
                for n in z.namelist():
                    if m := re.fullmatch(r"assets/([^/]+)/items/(.+)\.json", n): self.items.add(f"{m[1]}:{m[2]}")
                    elif m := re.fullmatch(r"assets/([^/]+)/blockstates/(.+)\.json", n): self.looks[f"{m[1]}:{m[2]}"] = p, n
        self.other_filters = [f for f in filters if set(f) != {"id", "remove"}]; ids = {f["id"] for f in filters if set(f) == {"id", "remove"}}
        stars = [f for f in ids if "*" in f]; self.filtered = {i for i in self.rec if i in ids or any(fnmatch.fnmatchcase(i, s) for s in stars)}
        self.taken = {i: self.rec.pop(i) for i in self.filtered}; self.lifted = set()
        self.memo = {}
    def has(self, block, prop):
        """whether our block's look depends on this property (then it has it)"""
        if block not in self.looks: return False
        p, n = self.looks[block]
        with zipfile.ZipFile(p) as z: t = z.read(n).decode()
        return re.search(rf'["\[,]{prop}=|"{prop}"\s*:', t) is not None
    def tag(self, kind, t, seen=()):
        """the members of one of our tags, in order"""
        k = (kind, t)
        if k in self.memo: return self.memo[k]
        if k in seen: return []
        r = {}
        for x, out in self.tags.get(k, ()):
            x = q(x) if x[0] != "#" else "#" + q(x[1:])
            for y in (self.tag(kind, x[1:], seen + (k,)) if x[0] == "#" else [x]):
                if out: r.pop(y, None)
                elif kind != "item" or y in self.items: r[y] = 1
        if not seen: self.memo[k] = list(r)
        return list(r)

def wrongly_out(rec, taken, org):
    """recipes a filter of ours takes out although the running original has them (its scripts' removals were worked out from texts, the original's own list is
    the proof), unless the same recipe stands here under another name"""
    named = lambda i: i.split(":", 1)[1].replace("/", ":", 1) if i.startswith("skypack:") and "/" in i else i
    def sorts(d):
        r = {json.dumps(ms.canon(d), sort_keys=True)}
        if rc.norm(d): r.add(json.dumps(rc.norm(d), sort_keys=True))
        return r
    here = {named(i) for i in rec}; bodies = set().union(*(sorts(d) for d in rec.values())) if rec else set()
    return {i for i, d in taken.items() if i in org and i not in here and not (sorts(d) | sorts(org[i])) & bodies}

def doubles(rec, org):
    """recipes that stand here twice, word for word, once under the original's name and once under a name the original does not have: the second ones"""
    def plain(v):
        if isinstance(v, dict): return {k: plain(x) for k, x in v.items() if not (k == "count" and x == 1)}
        return [plain(x) for x in v] if isinstance(v, list) else v
    by = collections.defaultdict(list)
    for i, d in rec.items():
        t = q(d.get("type", "")); by[json.dumps([t, plain({k: v for k, v in d.items() if k not in ("type", "category", "group", "show_notification")})], sort_keys=True)].append(i)
    return {i for l in by.values() if len(l) > 1 and any(x in org for x in l) for i in l if i not in org}

def own_jar(inst):
    """the archive of our own earlier result"""
    p = f"{inst}/horizon-mods/{ID}.hmod"
    if not os.path.exists(p): return None
    with zipfile.ZipFile(p) as z: return re.search(r'sha512 = "(\w+)"', z.read("horizon-mod.toml").decode())[1] + ".jar"

def convention():
    """the game's built-in c: groups, from the pinned engine's own table (read only)"""
    s = open(H + "/horizon-refs/horizon/crates/horizon-core/src/convention_tags.rs").read(); out = {"item": [], "block": [], "fluid": []}; mod = None
    color = "white orange magenta light_blue yellow lime pink gray light_gray cyan purple blue brown green red black".split()
    for line in s.splitlines():
        if m := re.match(r"\s*pub mod (\w+)", line): mod = m[1]
        if m := re.match(r'\s*\w+: "([^"]+)" => \[(.*)\]', line):
            v = []
            for x in re.findall(r'\$\(concat!\(([^)]*)\)\)|"([^"]+)"', m[2]): v += ["".join(c if y == "$color" else y.strip('"') for y in x[0].split(", ")) for c in color] if x[0] else [x[1]]
            for kind in {"item": ["item"], "dyes": ["item"], "block_items": ["item", "block"], "dyed": ["item", "block"], "fluid": ["fluid"]}.get(mod, []): out[kind].append((m[1], v))
    parts = "banner bed candle carpet concrete concrete_powder glazed_terracotta shulker_box stained_glass stained_glass_pane terracotta wool".split()
    out["item"] += [("c:dyes/" + c, [c + "_dye"]) for c in color]
    for kind in ("item", "block"): out[kind] += [("c:dyed/" + c, [f"{c}_{x}" for x in parts]) for c in color]
    return out

def vanilla(version):
    rec, tags, loot = {}, {}, {}
    with zipfile.ZipFile(f"{V}{version}/{version}.jar") as z:
        for m, d in files(z, re.compile(r"data/([^/]+)/(recipe|loot_table|tags/item|tags/block|tags/fluid)/(.+)\.json")):
            if m[2] == "recipe": rec[f"{m[1]}:{m[3]}"] = d
            elif m[2] == "loot_table": loot[f"{m[1]}:{m[3]}"] = d
            else: tags[m[2][5:], f"{m[1]}:{m[3]}"] = [(x if isinstance(x, str) else x["id"], False) for x in d["values"]]
    return rec, tags, loot

def read_once(jars):
    """the original's jars never change: their recipes are kept on disk under names, sizes and times of the jars and the reader"""
    h = hashlib.sha256(repr([(j, os.path.getsize(j), os.stat(j).st_mtime_ns) for j in [rc.__file__] + jars]).encode()).hexdigest(); f = f"{H}/horizon/work/recipe-cache/{h}.pkl"
    if os.path.exists(f):
        with open(f, "rb") as x: return pickle.load(x)
    r = rc.read(jars); os.makedirs(os.path.dirname(f), exist_ok=True)
    with open(f + ".tmp", "wb") as x: pickle.dump(r, x)
    os.replace(f + ".tmp", f); return r

def main():
    a = sys.argv[1:]; opt = {k: a[a.index(k) + 1] for k in ("--items", "--report", "--kinds") if k in a}
    for k, v in opt.items(): a.remove(k); a.remove(v)
    dry = "--dry" in a; drops = "--no-drops" not in a or not dry; a = [x for x in a if x not in ("--dry", "--no-drops")]; src, inst = a; org = {}
    for f in glob.glob(f"{src}/recipes_[0-9]*.json"): org.update(json.load(open(f, encoding="utf-8")))
    bad = set(json.load(open(f"{src}/recipes_bad.json", encoding="utf-8"))); otags = json.load(open(f"{src}/tags.json", encoding="utf-8")); oids = {k: set(v) for k, v in json.load(open(f"{src}/ids.json", encoding="utf-8")).items()}
    our = Ours(inst, json.load(open(opt["--items"])) if "--items" in opt else []); vrec, vtags, vloot = vanilla("1.21.1"); n = collections.Counter(); left = collections.defaultdict(list); new = {}; gone = set()
    our.lifted = wrongly_out(our.rec, our.taken, org); our.rec.update({i: our.taken[i] for i in our.lifted}); our.filtered -= our.lifted
    n["recipes a filter took out though the original has them"] = len(our.lifted); left["put back: the original has it"] = sorted(our.lifted)
    # ---- groups
    old = Ours.__new__(Ours); old.tags, old.memo, old.items = vtags, {}, oids["item"]; final = {}
    for kind in ("item", "block", "fluid"):
        here = our.items if kind == "item" else None
        for t, l in otags[kind].items():
            have = our.tag(kind, t); want = [RENAMED.get(x, x) for x in l]; was = {RENAMED.get(x, x) for x in old.tag(kind, t)} if t.startswith("minecraft:") else set()
            seen = otags_known(our, kind) if here is None else here; hs = set(have)
            keep = [x for x in want if x in seen]
            if t.startswith("minecraft:"): keep = [x for x in keep if x not in was or x in hs]  # the game's own newer list stays where the original left its own list alone
            ks = set(keep); extra = [x for x in have if x not in ks and (x not in oids[kind] or t.startswith("minecraft:") and x.startswith("minecraft:") and x not in was)]  # items the original does not know at all
            res = keep + extra; rs = set(res)
            if rs == hs: n[f"{kind} groups the same"] += 1; continue
            if not res: left[f"{kind} group: nothing of it is here"].append(t); continue
            plus, minus = [x for x in res if x not in hs], [x for x in have if x not in rs]
            n[f"{kind} groups corrected"] += 1; n[f"{kind} group entries added"] += len(plus); n[f"{kind} group entries removed"] += len(minus); left[f"{kind} groups corrected"].append([t, plus, minus])
            final[kind, t] = res
    filled = lambda t: bool(final.get(("item", t)) or our.tag("item", t))
    # ---- recipes
    def one(v):
        if not isinstance(v, str): raise No("special ingredient")
        if v[0] == "#":
            if not filled(v[1:]): raise No("empty group: " + v)
            return v
        v = RENAMED.get(v, v)
        if v not in our.items: raise No("item not here: " + v)
        return v
    def ingr(v):
        v = rc.ing(v)
        if not isinstance(v, list): return one(v)
        keep = []
        for x in v:  # a choice keeps the members we have
            try: keep.append(one(x))
            except No:
                if not isinstance(x, str): raise
        if not keep: raise No("no member of the choice is here")
        return keep[0] if len(keep) == 1 else keep
    def inputs(d):
        o = {}
        if "pattern" in d: used = set("".join(d["pattern"])); o["pattern"] = d["pattern"]; o["key"] = {k: ingr(v) for k, v in d["key"].items() if k in used and k != " "}
        if "ingredients" in d: o["ingredients"] = [ingr(x) for x in d["ingredients"]]
        for k in ("ingredient", "template", "base", "addition"):
            if k in d: o[k] = ingr(d[k])
        return o
    def result(d):
        r = d.get("result"); r = r if isinstance(r, dict) else {"id": r, "count": d.get("count", 1)}
        r = {("id" if k == "item" else k): v for k, v in r.items()}
        if "id" not in r: raise No("no plain result")
        r["id"] = RENAMED.get(r["id"], r["id"]); return r
    SHAPE = ("type", "pattern", "key", "ingredients", "ingredient", "template", "base", "addition")
    name = lambda i: i.split(":", 1)[1].replace("/", ":", 1) if i.split(":", 1)[0] == "skypack" and "/" in i else i
    mine = {}
    for i in our.rec: mine.setdefault(name(i), []).append(i)
    body = lambda d: json.dumps(rc.norm(d), sort_keys=True) if rc.norm(d) else None
    content = collections.defaultdict(list)
    for i, d in our.rec.items():
        if b := body(d): content[b].append(i)
    def sees(d):  # the recipe as the comparison sees it, with renamed items
        t = q(d.get("type", "")); d = {**d, "type": SAME_AS.get(t, t)}; return json.loads(re.sub(r'"(minecraft:(?:chain|grass))"', lambda m: f'"{RENAMED[m[1]]}"', json.dumps(d)))
    for i, d in sorted(org.items()):
        d = sees(d); t = d["type"]
        if t not in KINDS: continue
        if i in vrec and rc.norm(d) == rc.norm(sees(vrec[i])) and not any(our.where[x] != "game" for x in mine.get(i, [])): n["the game's own, unchanged by the original"] += 1; continue
        ids = mine.get(i, []); b = our.rec[ids[0]] if ids else None
        if b is not None and rc.norm(d) == rc.norm(b): n["the same"] += 1; continue
        if b is None and body(d) in content: n["the same under another name"] += 1; continue
        o = {"type": t}; o.update({k: d[k] for k in ("category", "group", "show_notification") if k in d}); notes = []
        try: o.update(inputs(d))
        except No as e:
            if b is None: left["missing: " + re.sub(r": .*", "", str(e))].append([i, str(e)]); continue
            notes.append(str(e))
            if q(b.get("type", "")) != t: left["other kind, not convertible"].append([i, str(e)]); continue
            o = {k: v for k, v in b.items() if k in SHAPE + ("category", "group", "show_notification")}
        r = result(d)
        if b is not None and rc.norm(b):
            br = result(b)
            if r.get("components") or br.get("components"):  # our mods write their own marks there: keep them, only the number counts
                if r["id"] == br["id"]: r = {**br, "count": r.get("count", 1)}
                else: r = br; notes.append("result with components")
            elif r["id"] not in our.items: notes.append("result not here: " + r["id"]); r = br
        elif r.get("components"): left["missing: result with components"].append([i, r["id"]]); continue
        elif r["id"] not in our.items: left["missing: result not here"].append([i, r["id"]]); continue
        o["result"] = {k: v for k, v in r.items() if not (k == "count" and v == 1)}
        if t.split(":")[1] in COOK: o["cookingtime"] = d.get("cookingtime", {"smelting": 200}.get(t.split(":")[1], 100)); o["experience"] = d.get("experience", 0)
        if notes: left["kept in part"].append([i, notes])
        if b is not None and rc.norm(o) == rc.norm(b): n["only a part that must stay ours differs"] += 1; continue
        n["missing recipes added" if b is None else "recipes corrected"] += 1; new[i] = o; gone.update(x for x in ids if x != i); left["corrected" if b is not None else "added"].append(i)
    oj = [j for d in ("1", "2", "sky") for j in glob.glob(f"{os.path.dirname(os.path.normpath(src))}/org/{d}/**/*.jar", recursive=True)];
    if not oj: sys.exit(f"align_final: no original mod jars under {os.path.dirname(os.path.normpath(src))}/org: without them recipes Sky removed stay in (startup04 kept four omega recipes)")
    jars = read_once(oj); jars = {**{i: (d, "") for i, d in vrec.items()}, **jars}  # the original's own files
    # ---- machine recipes
    def vanilla_like(d, b):
        o = {**b, **inputs(d)}
        if set(inputs(b)) != set(inputs(d)): raise No("other places for the ingredients")
        r = result(d) if "result" in d else None
        if r and r["id"] == result(b)["id"] and isinstance(b["result"], dict): o["result"] = {**b["result"], "count": r.get("count", 1)}
        return o
    kinds, okinds = collections.defaultdict(list), collections.defaultdict(list); used = collections.defaultdict(set)
    for i, d in our.rec.items(): t = q(d.get("type", "")); kinds[t].append(d); ms.names(d, used[t.split(":")[0]])
    for t in UNREAD: kinds.pop(t, None)
    for d in org.values(): okinds[q(d["type"])].append(d)
    shapes = ms.Shapes(kinds, okinds); per = collections.defaultdict(collections.Counter); mcontent = collections.defaultdict(set)
    for i, d in our.rec.items(): mcontent[json.dumps(ms.canon(d), sort_keys=True)].add(i)
    fluids = {x for (k, t) in our.tags if k == "fluid" for x in our.tag(k, t)}
    def known(x, t):
        if x[0] != "#" and x.startswith("c:"): x = "#" + x  # a group named without its mark
        if x[0] == "#" and (final.get(("block", x[1:])) or our.tag("block", x[1:])): return True
        if x[0] == "#": return filled(x[1:]) or bool(final.get(("fluid", x[1:])) or our.tag("fluid", x[1:])) or x in used[t.split(":")[0]]
        return x in our.items or x in fluids or x in used[t.split(":")[0]]
    for i, d in sorted(org.items()):
        t = q(d["type"])
        if t in KINDS or t in SAME_AS or t.startswith("minecraft:") or t == "almostunified:client_recipe_tracker": continue
        d = {**d, "type": t}; ids = mine.get(i, []); b = our.rec[ids[0]] if ids else None
        if i.startswith("enderio:smelting/"): per[t]["same"] += 1; continue  # our alloy smelter reads the furnace recipes themselves
        if t in KEEP and b is not None: per[t]["same"] += 1; continue
        if i in jars and q(jars[i][0].get("type", "")) == t: d = {**ms.undefault({k: v for k, v in d.items() if k != "type"}, jars[i][0], shapes.common[t]), "type": t}
        if t == "farmersdelight:cutting":
            try: d = cutting(d)
            except (KeyError, TypeError, AttributeError): pass
        if b is not None and q(b.get("type", "")) != t and q(b.get("type", "")) not in NAMED:  # our mod reads it as another kind: the same places must exist there
            t2 = q(b["type"]); d = {**d, "type": t2}
            try: o = vanilla_like(d, b) if t2 in KINDS else shapes.build(d, b)
            except (No, ms.No) as e: per[t]["another kind here"] += 1; left["machine: another kind here, ours stays"].append([i, t, t2, str(e)]); continue
            bn = set(); ms.names(b, bn); on = set(); ms.names(o, on)
            if any(not known(x, t2) for x in on - bn): per[t]["names not here"] += 1; left["machine: names not here, ours stays"].append([i, t, sorted(on - bn)]); continue
            if ms.canon(o) == ms.canon(b): per[t]["same, another kind here"] += 1; continue
            per[t]["corrected, another kind here"] += 1; new[i] = o; gone.update(x for x in ids if x != i); left["machine corrected"].append([i, t, b, o]); continue
        if b is not None and q(b.get("type", "")) != t: per[t]["ours has another kind"] += 1; left["machine: ours has another kind"].append([i, t, b.get("type")]); continue
        if b is None and json.dumps(ms.canon(d), sort_keys=True) in mcontent: per[t]["same"] += 1; continue
        try: o = shapes.build(d, b)
        except ms.No as e:
          if t.split(":")[0] in AS_WRITTEN and t in kinds and "productivebees:component" not in json.dumps(d): o = {**org[i], "type": t}
          else:
            per[t]["not carried"] += 1; left[f"machine: not carried, {'missing' if b is None else 'ours stays'}"].append([i, t, str(e)]); continue
        if b is not None and ms.canon(o) == ms.canon(b): per[t]["same"] += 1; continue
        s, s0 = set(), set(); ms.names(o, s); b is not None and ms.names(b, s0); bad_names = sorted(x for x in s - s0 if not known(x, t))
        if bad_names: per[t]["names not here"] += 1; left[f"machine: names not here, {'missing' if b is None else 'ours stays'}"].append([i, t, bad_names]); continue
        per[t]["added" if b is None else "corrected"] += 1; new[i] = o; gone.update(x for x in ids if x != i); left["machine added" if b is None else "machine corrected"].append([i, t, b, o])
    for c in per.values(): n.update({"machine recipes " + k: v for k, v in c.items()})
    twice = {i for i in doubles({**{i: d for i, d in our.rec.items() if i not in gone}, **new}, org) if our.where.get(i) != "game"}
    gone |= twice; n["doubles taken out"] = len(twice); left["double, taken out"] = sorted(twice)
    # ---- recipes the original has taken out: only when what they make is still made as in the original, or not made there either
    main_out = lambda d: {result(d)["id"]} if q(d.get("type", "")) in KINDS and "result" in d else ms.outs(d)
    typ = lambda d: {**SAME_AS, **NAMED}.get(q(d.get("type", "")), q(d.get("type", "")))
    omade = {(typ(d), RENAMED.get(x, x)) for d in org.values() for x in main_out(d)}
    made = {(typ(d), x) for i, d in our.rec.items() if name(i) in org and i not in gone for x in main_out(d)} | {(typ(d), x) for d in new.values() for x in main_out(d)}
    obody = {body(sees(d)) for d in org.values() if typ(d) in KINDS}; ocanon = {json.dumps(ms.canon(d), sort_keys=True) for d in org.values()}; otypes = {typ(d) for d in org.values()}
    for i, d in sorted(our.rec.items()):
        o = name(i); t = typ(d); r = [o, t, our.where[i][:24]]
        if o in org or o in bad or i in gone or (body(d) in obody if t in KINDS else json.dumps(ms.canon(d), sort_keys=True) in ocanon): continue
        if o in jars or i.startswith("skypack:"):
            lost = [x for x in sorted(main_out(d)) if (t, x) in omade and (t, x) not in made]
            if lost or t not in otypes and not t.startswith("minecraft:"): left["taken out there, kept: " + ("nothing of ours replaces it" if lost else "a kind the original does not write")].append(r + [lost]); continue
            gone.add(i); n["recipes taken out"] += 1; left["taken out"].append(r)
        elif our.where[i] != "game": left["only ours"].append(r)
    # ---- drop tables
    oloot = {}
    for f in glob.glob(f"{src}/loot_[0-9]*.json"): oloot.update(json.load(open(f, encoding="utf-8")))
    loot = {}
    if drops: loot, ln, lleft = ls.align(oloot, our.loot, vloot, our.items, otags_known(our, "block"), our.has); n.update(ln); left.update({"drops, " + k: v for k, v in lleft.items()})
    if not dry:
        buf = io.BytesIO(); put = lambda f, d: z.writestr(zipfile.ZipInfo(f), json.dumps(d, ensure_ascii=False), zipfile.ZIP_DEFLATED)
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
            for i, d in sorted(new.items()): ns, p = i.split(":", 1); put(f"data/{ns}/recipe/{p}.json", d)
            for i, d in sorted(loot.items()): ns, p = i.split(":", 1); put(f"data/{ns}/loot_table/{p}.json", d)
            burn = flammable(src, otags_known(our, "block")); n["blocks that burn"] = len(burn)
            if burn: put("data/neoforge/data_maps/block/flammable.json", {"values": burn})
            put(f"data/{ID}/recipe_filter/replaced.json", {"filters": [{"id": i, "remove": True} for i in sorted(gone)]})
            for f, l in sorted(our.ffiles.items()):  # an older filter must not take out what stands under the same name now
                k = [x for x in l if x.get("id") not in new and x.get("id") not in our.lifted]
                if len(k) != len(l): ns, p = f.split(":", 1); put(f"data/{ns}/recipe_filter/{p}.json", {"filters": k}); n["older filter entries lifted"] += len(l) - len(k)
            for (kind, t), l in sorted(final.items()): ns, p = t.split(":", 1); put(f"data/{ns}/tags/{kind}/{p}.json", {"replace": True, "values": [{"id": x, "required": False} for x in l]})
        old = own_jar(inst); sha = hashlib.sha512(buf.getvalue()).hexdigest(); toml = f'''# The original's final recipes and groups where ours differed; made by scripts/server/align_final.py. PRIVATE: from All Rights Reserved files.
id = "{ID}"
name = "Sky final data"
version = "0.1.0"
description = "Recipes and groups as the original pack ends up with them. Private use only."
authors = ["private"]
api = "0.2"
side = "both"
capabilities = ["registries"]

[[jar]]
id = "{ID}_files"
version = "1"
sha512 = "{sha}"
'''
        def write(p, data):
            with open(p + ".tmp", "wb") as f: f.write(data)
            os.replace(p + ".tmp", p)
        write(f"{inst}/jars/{sha}.jar", buf.getvalue()); h = io.BytesIO()
        with zipfile.ZipFile(h, "w", zipfile.ZIP_DEFLATED) as z: z.writestr(zipfile.ZipInfo("horizon-mod.toml"), toml); z.writestr(zipfile.ZipInfo(f"data/{ID}/tags/item/none.json"), '{"values": []}')
        write(f"{inst}/horizon-mods/{ID}.hmod", h.getvalue())
        if old and old != sha + ".jar": os.remove(f"{inst}/jars/{old}")
        lst = f"{inst}/horizon-mods.txt"; t = open(lst).read()
        if f"mod.{ID}:" not in t: write(lst, (t.rstrip("\n") + f"\nmod.{ID}:true\n").encode())
    print("align_final:", ", ".join(f"{k} {v}" for k, v in n.items())); print("LEFT:", {k: len(v) for k, v in left.items()}); print("other filters:", our.other_filters[:3], len(our.other_filters))
    for t, c in sorted(per.items(), key=lambda x: -sum(v for k, v in x[1].items() if k != "same"))[:int(opt.get("--kinds", 0))]: print(f"  {t:46s}", dict(c))
    if "--report" in opt: json.dump(left, open(opt["--report"], "w"), indent=0)

_known = {}
def flammable(src, known):
    """how easily fire takes and eats the mods' blocks, as the original answered (the game's own blocks keep their table)"""
    f = src + "/blocks.json"; d = json.load(open(f, encoding="utf-8")) if os.path.exists(f) else {}
    return {i: {"ignite_odds": int(o["fire"][1]), "burn_odds": int(o["fire"][0])} for i, o in sorted(d.items()) if o.get("fire") and any(o["fire"]) and i in known and not i.startswith("minecraft:")}
def otags_known(our, kind):
    """ids of blocks / fluids the instance has: named by its own groups or declared by its packages (the game's list for items is exact)"""
    if kind not in _known: _known[kind] = {x for (k, t) in our.tags if k == kind for x in our.tag(k, t)} | (our.items if kind == "block" else set())
    return _known[kind]
if __name__ == "__main__": main()
