#!/usr/bin/env python3
"""make_blocks.py <namespace> <mod folder of ours> <source: jar or folder with assets/> [<source> ...] [--final f] [--vanilla v] [--dry] [--only text]

Adds the original's plain blocks (no block entity) our mod does not declare yet: declaration, block state file, models, pictures, item definition, names.
Also puts blocks our mod declares back into the original's own-namespace groups (tags) it already has; --only limits that by group name.
The declaration's template is the game's own block most like it: the same kind of block and the same state properties as the running original said
(final/blocks.json, "kind" and "states"), then the nearest values. Exact values, shapes, drops, recipes and groups come in the last step of the pack (sky_final.sh)."""
import argparse, collections, json, os, pathlib, re, zipfile
W = os.path.expanduser("~/horizon/work/sky-combined/")
class Source:
    def __init__(self, path):
        self.z = zipfile.ZipFile(path) if os.path.isfile(path) else None; self.p = pathlib.Path(path); self.names = set(self.z.namelist()) if self.z else {str(f.relative_to(path)) for f in self.p.rglob("*") if f.is_file()}
    def read(self, n): return self.z.read(n) if self.z else (self.p / n).read_bytes()
def values(o): return {k: sorted(v) for k, v in o["states"] or []}
def nearest(o, orig, van):
    """the game's block most like it, or None: same kinds, same properties; then the fewest other values that differ"""
    if not o["states"] and not o["kind"]: return "minecraft:stone"  # a plain block
    want, best = values(o), None
    for i, v in van.items():
        j = orig.get(i)
        if not j or "item" not in v or j["kind"] != o["kind"] or j["entity"] != o["entity"] or {k: sorted(x) for k, x in v["states"].items()} != want: continue
        miss = [j.get(k) != o.get(k) for k in ("shape", "collide", "ticks", "sounds", "tool", "hard", "replaceable", "solid", "map", "instrument", "light")]
        if best is None or (miss, len(i), i) < best: best = (miss, len(i), i)
    return best and best[2]
def main():
    a = argparse.ArgumentParser(); a.add_argument("ns"); a.add_argument("mod", type=pathlib.Path); a.add_argument("source", nargs="+"); a.add_argument("--final", default=W + "final"); a.add_argument("--vanilla", default=W + "facts/vanilla.json"); a.add_argument("--dry", action="store_true"); a.add_argument("--only", default=""); a = a.parse_args()
    orig = json.load(open(a.final + "/blocks.json")); items = set(json.load(open(a.final + "/ids.json"))["item"]); van = json.load(open(a.vanilla)); src = [Source(s) for s in a.source]
    done, new, notes, used = collections.Counter(), {}, collections.defaultdict(list), collections.Counter()
    def get(n): return next((s.read(n) for s in src if n in s.names), None)
    def put(n, data):
        if n not in new and not (a.mod / n).exists(): new[n] = data
    def picture(ref):
        ns, _, p = ref.rpartition(":"); ns = ns or "minecraft"
        if ns != a.ns: return
        for end in (".png", ".png.mcmeta"):
            if (b := get(f"assets/{ns}/textures/{p}{end}")) is not None: put(f"assets/{ns}/textures/{p}{end}", b)
            elif end == ".png" and not (a.mod / f"assets/{ns}/textures/{p}.png").exists(): notes["no picture"].append(ref)
    def model(ref, seen):
        ns, _, p = ref.rpartition(":"); ns = ns or "minecraft"
        if ns != a.ns or ref in seen: return
        seen.add(ref); n = f"assets/{ns}/models/{p}.json"; b = get(n)
        if b is None: (a.mod / n).exists() or notes["no model"].append(ref); return
        put(n, b); d = json.loads(b); [picture(t if isinstance(t, str) else t.get("sprite", "")) for t in d.get("textures", {}).values() if not str(t).startswith("#")]
        if "parent" in d: model(d["parent"], seen)
        for o in d.get("overrides", []): model(o["model"], seen)
    def models(v, out):
        if isinstance(v, dict): isinstance(v.get("model"), str) and out.add(v["model"]); [models(x, out) for x in v.values()]
        elif isinstance(v, list): [models(x, out) for x in v]
        return out
    seen, lang = set(), {}
    for s in src:
        if (n := f"assets/{a.ns}/lang/en_us.json") in s.names: lang = {**json.loads(s.read(n)), **lang}
    names = {}
    for i, o in sorted(orig.items()):
        ns, p = i.split(":", 1); n = f"data/{ns}/horizon/block/{p}.json"
        if ns != a.ns or a.only not in p or (a.mod / n).exists(): continue
        if o["entity"]: notes["has a block entity"].append(i); continue
        state = get(f"assets/{ns}/blockstates/{p}.json")
        if state is None: notes["no block state file"].append(i); continue
        t = nearest(o, orig, van)
        if t is None: notes["no block of the game is like it: " + " ".join(o["kind"]) + " | " + " ".join(sorted(values(o)))].append(i); continue
        used[t] += 1; put(n, json.dumps({"template": t, "item": i in items}, indent=2).encode() + b"\n"); put(f"assets/{ns}/blockstates/{p}.json", state); [model(m, seen) for m in models(json.loads(state), set())]
        if i in items:
            d = get(f"assets/{ns}/items/{p}.json")
            if d is None: d = json.dumps({"model": {"type": "minecraft:model", "model": f"{ns}:item/{p}"}}, indent=2).encode() + b"\n"
            put(f"assets/{ns}/items/{p}.json", d); [model(m, seen) for m in models(json.loads(d), set())]
        key = f"block.{ns}." + p.replace("/", "."); key in lang and names.__setitem__(key, lang[key]); done["blocks"] += 1
    def here(kind, x):
        ns, _, p = x.partition(":"); n = f"data/{ns}/horizon/block/{p}.json" if kind == "block" else f"assets/{ns}/items/{p}.json"
        return ns == a.ns and (n in new or (a.mod / n).exists())
    for s in src:  # a restored block goes back into the original's own groups (tags) that our mod has; nothing is removed
        for n in sorted(s.names):
            if not (m := re.fullmatch(rf"data/{a.ns}/tags/(block|item)/(.+)\.json", n)) or a.only not in m[2] or not (a.mod / n).exists(): continue
            d = json.loads(new.get(n) or (a.mod / n).read_text()); add = [x for x in json.loads(s.read(n))["values"] if isinstance(x, str) and x not in d["values"] and here(m[1], x)]
            if add: d["values"] += add; new[n] = json.dumps(d).encode() + b"\n"; done["group entries"] += len(add)
    f = a.mod / f"assets/{a.ns}/lang/en_us.json"; have = json.loads(f.read_text()) if f.exists() else {}; add = {k: v for k, v in names.items() if k not in have}
    if not a.dry:
        for n, b in new.items(): q = a.mod / n; q.parent.mkdir(parents=True, exist_ok=True); q.write_bytes(b)
        if add: f.parent.mkdir(parents=True, exist_ok=True); f.write_text(json.dumps({**have, **add}, indent=1, ensure_ascii=False, sort_keys=True) + "\n")
    print(dict(done), "files", len(new), "pictures", sum(n.endswith(".png") for n in new), "names", len(add)); print("templates", used.most_common(40)); [print("LEFT", k, len(v), v[:6]) for k, v in sorted(notes.items(), key=lambda x: -len(x[1]))]
if __name__ == "__main__": main()
