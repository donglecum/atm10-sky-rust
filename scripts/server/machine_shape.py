"""machine_shape.py: writes an original machine recipe the way OUR mod reads that kind (used by align_final.py).
What a kind reads is learned from our own recipes of it: every place in the file (path) and what stands there (text, number, list, object).
A value the original writes at a place none of our files has is left out only when it is the same in every recipe of that kind (a default);
otherwise the recipe is refused. So a new or corrected recipe never has a form our mod has not read before."""
import collections, json, re
SKIP = {"neoforge:conditions", "bookshelf:load_conditions", "category", "group", "show_notification", "type"}
OUT = re.compile(r"result|output|product|drop", re.I); NAME = re.compile(r"#?[a-z0-9_.-]+:[a-z0-9_./-]+")
RENAMED = {"minecraft:chain": "minecraft:iron_chain", "minecraft:grass": "minecraft:short_grass"}
class No(Exception): pass
kind = lambda v: "obj" if isinstance(v, dict) else "list" if isinstance(v, list) else "bool" if isinstance(v, bool) else "num" if isinstance(v, (int, float)) else "text"  # "#t" is noted as "group" as well
def single(v):
    """{"item": x} / {"id": x} / {"tag": t} / "x" / "#t" -> one name, else None"""
    if isinstance(v, str): return v if NAME.fullmatch(v) else None
    if isinstance(v, dict):
        d = {k: x for k, x in v.items() if not (k == "count" and x == 1)}
        if len(d) == 1:
            k, x = next(iter(d.items()))
            if isinstance(x, str) and k in ("item", "id"): return x
            if isinstance(x, str) and k == "tag": return "#" + x.lstrip("#")
EMPTY = ({}, [], "", None, {"result": {}}, {"result": {}, "chance": 0.0})
def undefault(d, file, common, p=""):
    """without what only the game wrote out: values the original's own file leaves away and that are the usual ones for their place"""
    if isinstance(d, dict) and isinstance(file, dict) and not single(d):
        # Productive Bees writes honey implicitly in the source data. The Rust centrifuge
        # needs the measured fluid, even when every comb in a group yields the same amount.
        keep_fluid = not p and file.get("type") == "productivebees:centrifuge"
        return {k: undefault(x, file.get(k), common, p + "." + k) for k, x in d.items()
                if k in file or (keep_fluid and k == "fluid") or json.dumps(x, sort_keys=True) != common.get(p + "." + k)}
    if isinstance(d, list) and isinstance(file, list) and len(d) == len(file): return [undefault(x, y, common, p + "[]") for x, y in zip(d, file)]
    return d
def canon(v):
    """for comparing: one spelling, 1 = 1.0, a count of 1 is not written"""
    s = single(v)
    if s: return RENAMED.get(s, s)
    if isinstance(v, dict): return {k: canon(x) for k, x in sorted(v.items()) if k not in SKIP - {"type"} and x not in EMPTY and not (k in ("count", "amount", "min", "max", "chance") and x == 1)}
    if isinstance(v, list): v = [x for x in v if x not in EMPTY]; return canon(v[0]) if len(v) == 1 else [canon(x) for x in v]
    return float(v) if kind(v) == "num" else v
class Shapes:
    def __init__(self, ours, orig):
        """ours / orig: type -> list of recipes"""
        self.see, self.const, self.every = {}, {}, {}; self.orig_paths, self.common = {}, {}
        for t, l in ours.items():
            see = collections.defaultdict(set); [self._walk(d, "", see) for d in l]; self.see[t] = see
            tops = [set(d) - SKIP for d in l]; ev = set.intersection(*tops) if tops else set(); self.every[t] = {k: ([d[k] for d in l][:1] if len({json.dumps(d[k], sort_keys=True) for d in l}) == 1 else None) for k in sorted(ev)}
        for t, l in orig.items():
            vals = collections.defaultdict(collections.Counter); paths = collections.defaultdict(set)
            for d in l: self._walk(d, "", paths); self._vals(d, "", vals)
            self.const[t] = {p for p, v in vals.items() if len(v) == 1 and len(l) > 1 and not names_in(next(iter(v)))}; self.orig_paths[t] = paths; self.common[t] = {p: v.most_common(1)[0][0] for p, v in vals.items()}
    def _walk(self, v, p, see):
        see[p].add(kind(v))
        if isinstance(v, str) and v[:1] == "#": see[p].add("group")
        if isinstance(v, dict): [self._walk(x, p + "." + k, see) for k, x in v.items() if p or k not in SKIP]
        elif isinstance(v, list): [self._walk(x, p + "[]", see) for x in v]
    def _vals(self, v, p, out):
        out[p][json.dumps(v, sort_keys=True)] += 1
        if isinstance(v, dict): [self._vals(x, p + "." + k, out) for k, x in v.items() if p or k not in SKIP]
        elif isinstance(v, list): [self._vals(x, p + "[]", out) for x in v]
    def build(self, d, ours=None):
        t = d["type"]; see = self.see.get(t)
        if not see: raise No("our mod reads no file of this kind")
        o = {"type": ours["type"] if ours else t, **self._make({k: v for k, v in d.items() if k not in SKIP}, "", see, t)}
        for k, v in self.every[t].items():  # what all our files of this kind say and the original leaves out
            if k not in o:
                if ours is not None and k in ours: o[k] = ours[k]
                elif v: o[k] = v[0]
                elif see.get("." + k) == {"list"}: o[k] = []  # an empty list is not written out there
                else: raise No("the original does not say: " + k)
        return self._own(ours, o, "", t) if ours is not None else o
    def _own(self, b, n, p, t):
        """entries only our files know (never in the original's) stay"""
        if isinstance(b, dict) and isinstance(n, dict): return {**{k: self._own(b.get(k), v, p + "." + k, t) for k, v in n.items()}, **{k: v for k, v in b.items() if k not in n and (p or k not in SKIP) and p + "." + k not in self.orig_paths.get(t, ()) and p + "." + k not in (p + ".item", p + ".tag", p + ".id")}}
        if isinstance(b, list) and isinstance(n, list) and len(b) == len(n): return [self._own(x, y, p + "[]", t) for x, y in zip(b, n)]
        return n
    def _make(self, v, p, see, t):
        here = see.get(p, set()); s = single(v)
        if isinstance(v, list) and len(v) == 1 and "list" not in here: return self._make(v[0], p, see, t)
        if not isinstance(v, list) and here and here <= {"list"}: return [self._make(v, p + "[]", see, t)]
        if s:
            s = RENAMED.get(s, s)
            if "text" in here and (s[0] != "#" or "group" in here or p + ".tag" not in see): return s
            k = "tag" if s[0] == "#" else "item" if p + ".item" in see else "id"
            if "obj" in here and (p + "." + k in see or k == "tag" and p + ".item" in see and any(x.endswith(".tag") for x in see)):
                one = v.get("count") if isinstance(v, dict) else None
                return {k: s.lstrip("#"), **({"count": 1} if one == 1 and p + ".count" in see else {})}
            raise No(f"another way to write {p}")
        if kind(v) not in here:
            if kind(v) == "text" and "num" in here and re.fullmatch(r"-?\d+(\.\d+)?", v): return json.loads(v)
            raise No(f"our files have nothing like {p or 'this'}")
        if isinstance(v, dict):
            o = {}
            for k, x in v.items():
                q = p + "." + k
                if x in EMPTY: continue
                twin = {"item": "id", "id": "item"}.get(k)
                if q in see: o[k] = self._make(x, q, see, t)
                elif twin and isinstance(x, str) and p + "." + twin in see and twin not in v: o[twin] = self._make(x, p + "." + twin, see, t)
                elif q in self.const.get(t, ()): continue
                elif k in ("count", "amount") and x == 1 or x is False: continue
                else: raise No(f"our files have no {q}")
            return o
        if isinstance(v, list): return [self._make(x, p + "[]", see, t) for x in v if x not in EMPTY]
        return v
def names(v, out, tag=False):
    if isinstance(v, dict): [names(x, out, k in ("tag", "fluid_tag", "fluidTag")) for k, x in v.items() if k not in SKIP | {"pattern", "action", "sound"}]
    elif isinstance(v, list): [names(x, out, tag) for x in v]
    elif isinstance(v, str) and NAME.fullmatch(v): out.add("#" + v if tag and v[0] != "#" else v)
def names_in(text):
    """an item, group or fluid is never a default (true, 0, "minecraft:any" style values may be)"""
    s = set(); names(json.loads(text), s); return any(x[0] == "#" for x in s) or bool(re.search(r'"(item|id|tag|fluid|ingredient)":', text)) or isinstance(json.loads(text), str) and bool(s)
def outs(d):
    s = set()
    for k, v in d.items():
        if OUT.search(k): names(v, s)
    return s
