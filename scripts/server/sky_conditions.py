"""sky_conditions.py: answer the load conditions of recipes while the Sky profile is packed.
Why: (1) a mod that reads its own recipe files gets no item facts from the engine, so `neoforge:tag_empty` is "unknown" and
the file is left out (298 Ex Deorum sieve recipes: tin, lead, osmium...); (2) `mod_loaded: create|ae2|occultism` is false for
the engine, our packages have other ids. Used by sky_sync.py; `python3 sky_conditions.py` alone prints what it would do."""
import glob, json, os, pathlib, re, zipfile

LISTS = ("values", "conditions", "value")

class Facts:
    def __init__(self, sky, packages, mods):
        self.mods = set(mods) | {"minecraft"}; self.items = set(); tags = {}; self.bees = set(); self.fluidtags = {}
        caches = sorted(glob.glob(f"{sky}/.horizon-cache/mod-content/*/items.json"), key=os.path.getmtime)
        def tag(kind, key, d):
            if not isinstance(d, dict): return
            t = (tags if kind == "item" else self.fluidtags).setdefault(key, set())
            for v in d.get("values", []): t.add(v if isinstance(v, str) else v.get("id", ""))
        if caches:
            root = pathlib.Path(caches[-1]).parent; self.items |= set(json.load(open(caches[-1])))
            for kind in ("item", "fluid"):
                for f in glob.glob(f"{root}/data/*/tags/{kind}/**/*.json", recursive=True):
                    ns, _, _, path = f[len(str(root)) + 6:-5].split("/", 3)
                    try: tag(kind, f"{ns}:{path}", json.load(open(f)))
                    except (ValueError, OSError): pass
        for p in packages:
            with zipfile.ZipFile(p) as z:
                for n in z.namelist():
                    if not n.endswith(".json"): continue
                    if m := re.match(r"data/([^/]+)/tags/(item|fluid)/(.+)\.json$", n):
                        try: tag(m[2], f"{m[1]}:{m[3]}", json.loads(z.read(n)))
                        except ValueError: pass
                    elif m := re.match(r"assets/([^/]+)/items/(.+)\.json$", n): self.items.add(f"{m[1]}:{m[2]}")
                    elif m := re.match(r"data/([^/]+)/horizon/(item|block)/(.+)\.json$", n):  # the game's item list can be older than a package
                        try: d = json.loads(z.read(n))
                        except ValueError: continue
                        if m[2] == "item" or d.get("item") is not False: self.items.add(f"{m[1]}:{m[3]}")
                    elif m := re.match(r"data/([^/]+)/productivebees/(.+)\.json$", n): self.bees.add(m[2].split("/")[-1])
        self.full = {"item": self._filled(tags, self.items), "fluid": self._filled(self.fluidtags, None)}

    @staticmethod
    def _filled(tags, known):
        memo = {}
        def full(k, seen=()):
            if k in memo: return memo[k]
            if k in seen: return False
            r = any((full(v[1:], seen + (k,)) if v.startswith("#") else (known is None or v in known)) for v in tags.get(k, ()))
            memo[k] = r
            return r
        return {k for k in tags if full(k)}

    def answer(self, c):
        """True, False or None (not ours to say: the condition stays in the file)."""
        t = c.get("type", "").split(":", 1)[-1]
        if t == "true": return True
        if t == "false": return False
        if t == "mod_loaded": return c.get("modid") in self.mods
        if t == "tag_empty": return c.get("tag") not in self.full["item"]
        if t == "fluid_tag_empty": return c.get("tag") not in self.full["fluid"]
        if t in ("item_exists", "registered") and "item" in c: return c["item"] in self.items
        if t == "bee_exists": return str(c.get("bee", c.get("beeName", c.get("name", "")))).split(":")[-1] in self.bees
        if t == "not":
            r = self.answer(c.get("value", {})); return None if r is None else not r
        if t in ("and", "or"):
            r = [self.answer(v) for v in c.get("values", c.get("conditions", []))]
            stop = t == "or"
            return stop if stop in r else None if None in r else not stop
        return None

    def recipe(self, d):
        """'keep' (nothing to do), 'open' (conditions removed) or 'drop'."""
        cs = d.get("neoforge:conditions") if isinstance(d, dict) else None
        if not isinstance(cs, list): return "keep"
        r = [self.answer(c) for c in cs]
        if False in r: return "drop"
        d["neoforge:conditions"] = [c for c, a in zip(cs, r) if a is None]
        if not d["neoforge:conditions"]: del d["neoforge:conditions"]
        return "open"
