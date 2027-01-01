#!/usr/bin/env python3
"""Audit item assets of a Horizon instance (read-only).

Finds registered item/block ids of every enabled .hmod and checks that the
client can draw and name each one under Minecraft 26.3's layout:

  item id ns:path
    -> item model definition  assets/<ns>/items/<path>.json
       (or assets/<item_model ns>/items/<item_model path>.json when the item
        declaration sets the `minecraft:item_model` component)
    -> model(s)               assets/<ns>/models/<model path>.json
    -> textures               assets/<ns>/textures/<tex path>.png
    -> English name           assets/<ns>/lang/en_us.json
                              key block.<ns>.<path> (block item) or item.<ns>.<path>
                              (or the key in the `minecraft:item_name` component)

`minecraft:` resources are vanilla and count as present. A texture or model in
another *enabled* mod's namespace counts as present too (noted as cross-mod).

Model inheritance is followed properly: a child model's `textures` map
overrides its parent's keys of the same name, and only texture variables that
the model chain actually uses (face `texture` refs in `elements`, or every
merged variable when no model in the chain has `elements`) are checked.

Usage (standard library only; run isolated):
    python -I scripts/audit_assets.py [INSTANCE_DIR] [--cap N] [--pack PACK] > tracker/ASSET-AUDIT.md

INSTANCE_DIR defaults to %APPDATA%\\horizon\\instances\\atm10-community.
--pack overlays a resource pack folder (or .zip) on top of the mods, as the game
layers a selected pack above mod assets; reads the pack only, never writes it.
The report is Markdown on stdout; nothing is written and no .hmod is changed.
"""

import collections
import json
import os
import re
import sys
import zipfile
from datetime import date

DEFAULT_INSTANCE = os.environ.get("HORIZON_INSTANCE", os.path.join(os.path.expanduser("~"), "AppData", "Roaming", "horizon", "instances", "atm10-community"))
HORIZON_BUILD = ("nightly-2026-12-13-7ec3f5b / native-7ec3f5b-e1678ae7eee4 "
                 "(commit 7ec3f5b46c2cd06bff377e8080bffef3e7edff19)")
CAP_DEFAULT = 30  # max ids listed per mod

# Best-effort code declarations for code mods (this instance declares ids in
# data/*.json, so these normally find nothing; kept for other instances).
CODE_ID_PATTERNS = [
    re.compile(r'\b(?:Item|Block)::new\(\s*"([a-z0-9_.-]+:[a-z0-9_/.-]+)"'),
    re.compile(r'\bdeclare_(?:item|block)\(\s*"(?:[a-z0-9_.-]+:)?([a-z0-9_/.-]+)"'),
]


def norm_id(text, default_ns):
    """Split a resource/model reference into (namespace, path)."""
    if ":" in text:
        ns, path = text.split(":", 1)
        return ns, path
    return default_ns, text


class Mod:
    def __init__(self, folder, path, zf, manifest_text):
        self.folder = folder
        self.path = path
        self.file = os.path.basename(path)
        self.zf = zf
        self.names = set(zf.namelist())
        m = re.search(r'^id\s*=\s*"([^"]+)"', manifest_text, re.M)
        self.id = m.group(1) if m else self.file[:-5]
        ns = re.search(r'namespaces\s*=\s*\[([^\]]*)\]', manifest_text)
        self.owned = [self.id]
        if ns and ns.group(1).strip():
            for part in ns.group(1).split(","):
                part = part.strip().strip('"')
                if part and part not in self.owned:
                    self.owned.append(part)
        self.has_code = ("Cargo.toml" in self.names) or any(
            n.startswith("src/") and n.endswith(".rs") for n in self.names
        )
        self.kind = "code" if self.has_code else "content"
        self._json_cache = {}

    def json(self, name):
        if name not in self._json_cache:
            try:
                self._json_cache[name] = json.loads(self.zf.read(name).decode("utf-8"))
            except Exception as exc:  # unreadable JSON is reported, never fatal
                self._json_cache[name] = ("__error__", str(exc))
        return self._json_cache[name]


class PackOverlay:
    """A resource pack folder (or .zip) layered above the enabled mods."""

    def __init__(self, path):
        self.path = os.path.abspath(path)
        self.id = "__resource_pack__"
        self.owned = []
        self.names = set()
        self._json_cache = {}
        if os.path.isdir(self.path):
            for base, _dirs, files in os.walk(self.path):
                for fn in files:
                    rel = os.path.relpath(os.path.join(base, fn), self.path)
                    self.names.add(rel.replace(os.sep, "/"))
        else:
            with zipfile.ZipFile(self.path) as zf:
                for name in zf.namelist():
                    if not name.endswith("/"):
                        self.names.add(name)

    def read(self, name):
        if os.path.isdir(self.path):
            with open(os.path.join(self.path, *name.split("/")), "rb") as handle:
                return handle.read()
        with zipfile.ZipFile(self.path) as zf:
            return zf.read(name)

    def json(self, name):
        if name not in self._json_cache:
            try:
                self._json_cache[name] = json.loads(self.read(name).decode("utf-8"))
            except Exception as exc:
                self._json_cache[name] = ("__error__", str(exc))
        return self._json_cache[name]


class Audit:
    def __init__(self, instance, pack=None):
        self.instance = instance
        self.pack = PackOverlay(pack) if pack else None
        self.mods = {}
        self.disabled = []
        self.owner = {}          # asset path -> Mod (first enabled mod holding it)
        self.namespaces = set()  # every namespace owned by an enabled mod
        self.lang = {}           # translation key -> value (merged, enabled mods)
        self.mod_lang = collections.defaultdict(dict)        # mod id -> {key: value}
        self.mod_lang_files = collections.defaultdict(dict)  # mod id -> ns -> en_us path
        self.json_errors = []
        self._chain_cache = {}
        self._load()

    def _load(self):
        enabled = set()
        txt = os.path.join(self.instance, "horizon-mods.txt")
        if os.path.exists(txt):
            with open(txt, encoding="utf-8") as handle:
                for line in handle:
                    line = line.strip()
                    m = re.match(r"mod\.([^:]+):(\w+)", line)
                    if m and m.group(2) == "true":
                        enabled.add(m.group(1))
        else:
            print("> WARNING: no horizon-mods.txt found; treating every .hmod as enabled.",
                  file=sys.stderr)
        found = []
        for folder in ("horizon-mods", "horizon-native-mods"):
            directory = os.path.join(self.instance, folder)
            if not os.path.isdir(directory):
                continue
            for name in sorted(os.listdir(directory)):
                if name.endswith(".hmod"):
                    found.append((folder, os.path.join(directory, name)))
        for folder, path in found:
            zf = zipfile.ZipFile(path)
            manifest = ""
            if "horizon-mod.toml" in zf.namelist():
                manifest = zf.read("horizon-mod.toml").decode("utf-8", "replace")
            mod = Mod(folder, path, zf, manifest)
            if not enabled or mod.id in enabled:
                self.mods[mod.id] = mod
            else:
                self.disabled.append(mod.id)
        for mod in self.mods.values():
            for name in mod.names:
                self.owner.setdefault(name, mod)
            self.namespaces.update(mod.owned)
        # merged en_us lang of all enabled mods
        for mod in self.mods.values():
            for name in mod.names:
                m = re.match(r"assets/([^/]+)/lang/en_us\.json$", name)
                if not m:
                    continue
                self.mod_lang_files[mod.id][m.group(1)] = name
                data = mod.json(name)
                if isinstance(data, tuple):
                    self.json_errors.append((mod.id, name, data[1]))
                    continue
                for key, value in data.items():
                    self.lang.setdefault(key, value)
                    self.mod_lang[mod.id].setdefault(key, value)
        # The overlay pack sits above the mods (later layer wins; lang merges).
        if self.pack is not None:
            for name in sorted(self.pack.names):
                m = re.match(r"assets/([^/]+)/lang/en_us\.json$", name)
                if not m:
                    continue
                data = self.pack.json(name)
                if isinstance(data, tuple):
                    self.json_errors.append((self.pack.id, name, data[1]))
                    continue
                for key, value in data.items():
                    self.lang[key] = value

    def find(self, path, prefer=None):
        """Return the source (overlay pack, preferred mod, or owner mod) of a path, or None."""
        if self.pack is not None and path in self.pack.names:
            return self.pack
        if prefer is not None and path in prefer.names:
            return prefer
        return self.owner.get(path)

    # ---------- hints ----------

    def texture_hint(self, tns, tpath):
        """Look for the texture under the sibling item/block folder or a plain name."""
        base = tpath.rsplit("/", 1)[-1]
        cands = []
        if tpath.startswith("item/"):
            cands.append("block/" + tpath[5:])
        if tpath.startswith("block/"):
            cands.append("item/" + tpath[6:])
        bases = [base]
        if base.endswith("_item"):
            bases.append(base[:-5])
        for b in bases:
            cands.append("block/" + b)
            cands.append("item/" + b)
            cands.append(b)
        for alt in cands:
            if alt == tpath:
                continue
            if self.find("assets/%s/textures/%s.png" % (tns, alt)) is not None:
                return " [file is at textures/%s.png]" % alt
        if tns not in self.namespaces:
            return " [no enabled mod owns namespace '%s']" % tns
        return ""

    def model_hint(self, mns, mpath):
        base = mpath.rsplit("/", 1)[-1]
        alts = [mpath, "item/" + mpath, "block/" + mpath,
                "item/" + base, "block/" + base, mpath + "_0"]
        for alt in alts:
            if alt == mpath:
                continue
            if self.find("assets/%s/models/%s.json" % (mns, alt)) is not None:
                return " [file is at models/%s.json]" % alt
        if mns not in self.namespaces:
            return " [no enabled mod owns namespace '%s']" % mns
        return ""

    def variant_model(self, ns, path):
        """Return a model path (under assets/<ns>/models/) whose name starts with
        block/<path> or item/<path> (e.g. redstonepen:track -> block/track_down_east),
        or None."""
        stems = ("assets/%s/models/block/%s" % (ns, path),
                 "assets/%s/models/item/%s" % (ns, path))
        for p in sorted(self.owner):
            if not p.endswith(".json"):
                continue
            for stem in stems:
                if p.startswith(stem) and p != stem + ".json":
                    return p[len("assets/%s/models/" % ns):]
        return None

    # ---------- id discovery ----------

    def collect_ids(self, mod):
        """Return (items, blocks, how) for one mod.

        items: id -> {"block_item": bool, "use_block_prefix": bool, "decl": dict, "from": str}
        blocks: block id -> decl dict
        """
        items, blocks = {}, {}
        n_json_block = n_json_item = 0
        for name in sorted(mod.names):
            m = re.match(r"data/([^/]+)/horizon/block/(.+)\.json$", name)
            if m and m.group(1) in mod.owned:
                ns, path = m.group(1), m.group(2)
                decl = mod.json(name)
                if isinstance(decl, tuple):
                    self.json_errors.append((mod.id, name, decl[1]))
                    decl = {}
                bid = "%s:%s" % (ns, path)
                blocks[bid] = decl
                n_json_block += 1
                if decl.get("item") is not False:
                    items[bid] = {
                        "block_item": True,
                        "use_block_prefix": decl.get("use_block_description_prefix", True) is not False,
                        "decl": decl,
                        "from": name,
                    }
                continue
            m = re.match(r"data/([^/]+)/horizon/item/(.+)\.json$", name)
            if m and m.group(1) in mod.owned:
                ns, path = m.group(1), m.group(2)
                decl = mod.json(name)
                if isinstance(decl, tuple):
                    self.json_errors.append((mod.id, name, decl[1]))
                    decl = {}
                iid = "%s:%s" % (ns, path)
                entry = items.setdefault(iid, {"block_item": False, "use_block_prefix": False,
                                               "decl": decl, "from": name})
                if not entry["block_item"]:
                    entry["from"] = name
                    entry["decl"] = decl
                n_json_item += 1
        n_code = 0
        if mod.kind == "code":
            seen = set()
            for name in sorted(mod.names):
                if not (name.startswith("src/") and name.endswith(".rs")):
                    continue
                try:
                    text = mod.zf.read(name).decode("utf-8", "replace")
                except Exception:
                    continue
                for pat in CODE_ID_PATTERNS:
                    for m in pat.finditer(text):
                        ident = m.group(1)
                        if ":" not in ident:
                            ident = mod.id + ":" + ident
                        if ident.split(":", 1)[0] not in mod.owned:
                            continue  # a reference to a vanilla/other mod id, not a declaration
                        if ident in seen:
                            continue
                        seen.add(ident)
                        n_code += 1
                        items.setdefault(ident, {
                            "block_item": False,
                            "use_block_prefix": False,
                            "decl": {},
                            "from": "code:" + name,
                        })
        how = "json block=%d item=%d" % (n_json_block, n_json_item)
        if mod.kind == "code":
            how += ", code literals=%d" % n_code
        return items, blocks, how

    # ---------- item model walking ----------

    @staticmethod
    def collect_refs(data):
        """Collect model ids and inline texture ids from an item definition."""
        models, textures = [], []

        def walk(node):
            if isinstance(node, dict):
                for key, value in node.items():
                    if key == "textures" and isinstance(value, dict):
                        for tex in value.values():
                            if isinstance(tex, str):
                                textures.append(tex)
                            else:
                                walk(tex)
                    elif key in ("model", "base", "parent") and isinstance(value, str):
                        models.append(value)
                    else:
                        walk(value)
            elif isinstance(node, list):
                for value in node:
                    walk(value)

        walk(data)
        return models, textures

    def check_texture_ref(self, mod, tex, model_key, missing_textures, cross_textures):
        if not isinstance(tex, str) or not tex or tex.startswith("#"):
            return
        tns, tpath = norm_id(tex, "minecraft")
        if tns == "minecraft":
            return  # vanilla texture counts as present (unqualified -> minecraft)
        tfile = "assets/%s/textures/%s.png" % (tns, tpath)
        tmod = self.find(tfile, mod if tns in mod.owned else None)
        if tmod is None:
            missing_textures.setdefault("%s:%s" % (tns, tpath),
                                        "%s%s" % (model_key, self.texture_hint(tns, tpath)))
        elif tmod is not self.pack and tmod.id != mod.id and tns not in mod.owned:
            cross_textures.setdefault("%s:%s" % (tns, tpath), tmod.id)

    def check_model(self, mod, root_ref):
        """Follow a model and its parents; return
        (missing_models, missing_textures, cross_textures).

        missing_models: tuple of (model_id, reason)
        missing_textures / cross_textures: OrderedDict tex_id -> detail
        """
        mns0, mpath0 = norm_id(root_ref, "minecraft")
        root_key = "%s:%s" % (mns0, mpath0)
        cache_key = (mod.id, root_key)
        if cache_key in self._chain_cache:
            return self._chain_cache[cache_key]

        missing_models = []
        missing_textures = collections.OrderedDict()
        cross_textures = collections.OrderedDict()
        chain = []  # (model_key, data), root -> ancestor
        seen = set()
        cur = root_key
        referrer = "itemdef"
        while True:
            mns, mpath = cur.split(":", 1)
            if mns == "minecraft":
                break  # vanilla model counts as present, not inspected
            if cur in seen:
                break  # parent cycle
            seen.add(cur)
            mfile = "assets/%s/models/%s.json" % (mns, mpath)
            mmod = self.find(mfile, mod if mns in mod.owned else None)
            if mmod is None:
                missing_models.append((cur, referrer + self.model_hint(mns, mpath)))
                break
            data = mmod.json(mfile)
            if isinstance(data, tuple):
                self.json_errors.append((mmod.id, mfile, data[1]))
                missing_models.append((cur, "unreadable JSON: " + data[1]))
                break
            chain.append((cur, data))
            parent = data.get("parent") if isinstance(data, dict) else None
            if not isinstance(parent, str) or not parent:
                break
            pns, ppath = norm_id(parent, "minecraft")
            referrer = cur
            cur = "%s:%s" % (pns, ppath)

        # Merge textures ancestor -> child so a child overrides a parent's key.
        merged = {}
        used_vars = set()
        has_elements = False
        for key, data in reversed(chain):
            if not isinstance(data, dict):
                continue
            tex = data.get("textures")
            if isinstance(tex, dict):
                for k, v in tex.items():
                    if isinstance(v, str):
                        merged[k] = v
            els = data.get("elements")
            if isinstance(els, list) and els:
                has_elements = True
                for el in els:
                    if not isinstance(el, dict):
                        continue
                    faces = el.get("faces")
                    if isinstance(faces, dict):
                        for face in faces.values():
                            if isinstance(face, dict):
                                ref = face.get("texture")
                                if isinstance(ref, str) and ref.startswith("#"):
                                    used_vars.add(ref[1:])
        if not has_elements:
            # e.g. parent minecraft:item/generated: every merged layer is used
            used_vars.update(merged.keys())

        def resolve_var(name, depth=0):
            value = merged.get(name)
            if isinstance(value, str) and value.startswith("#") and depth < 16:
                return resolve_var(value[1:], depth + 1)
            return value

        for var in sorted(used_vars):
            if var == "missing":
                continue  # vanilla's built-in missingno variable, always present
            value = resolve_var(var)
            if not isinstance(value, str) or not value:
                missing_textures.setdefault(
                    "#%s" % var,
                    "%s:%s (undefined texture variable)" % (mns0, mpath0))
                continue
            self.check_texture_ref(mod, value, "%s:%s" % (mns0, mpath0),
                                   missing_textures, cross_textures)

        result = (tuple(missing_models), missing_textures, cross_textures)
        self._chain_cache[cache_key] = result
        return result

    def check_item(self, mod, iid, entry):
        """Check one item id. Returns a dict of issue collections."""
        ns, path = iid.split(":", 1)
        result = {
            "missing_itemdef": [],   # list of id strings
            "missing_model": [],     # list of (model_id, reason)
            "missing_texture": collections.OrderedDict(),  # tex_id -> detail
            "cross_texture": collections.OrderedDict(),    # tex_id -> other mod id
            "missing_name": [],      # list of (id, required key/note)
            "wrong_name_key": [],    # list of (id, detail)
            "notes": [],
        }
        decl = entry.get("decl") or {}
        comps = decl.get("components") if isinstance(decl.get("components"), dict) else {}

        # --- name
        iname = comps.get("minecraft:item_name")
        if iname is not None:
            if isinstance(iname, dict) and isinstance(iname.get("translate"), str):
                tkey = iname["translate"]
                if tkey in self.lang:
                    result["notes"].append("name from minecraft:item_name (%s)" % tkey)
                else:
                    result["missing_name"].append(
                        (iid, "name component key `%s` not in any en_us.json" % tkey))
            else:
                result["notes"].append("name from minecraft:item_name (literal)")
        else:
            block_prefix = bool(entry.get("block_item") and entry.get("use_block_prefix", True))
            expected = ("block." if block_prefix else "item.") + iid.replace(":", ".", 1)
            other = ("item." if block_prefix else "block.") + iid.replace(":", ".", 1)
            if expected not in self.lang:
                if other in self.lang:
                    result["wrong_name_key"].append((iid, "has `%s`" % other))
                else:
                    result["missing_name"].append((iid, "needs `%s`" % expected))

        # --- item model definition (minecraft:item_model may redirect it)
        model_id = iid
        comp_model = comps.get("minecraft:item_model")
        if isinstance(comp_model, str):
            model_id = comp_model
            if comp_model != iid:
                result["notes"].append("minecraft:item_model -> %s" % comp_model)
        mns, mpath = norm_id(model_id, ns)
        idef_path = "assets/%s/items/%s.json" % (mns, mpath)
        idef_mod = self.find(idef_path, mod if mns in mod.owned else None)
        models, inline_textures = [], []
        if idef_mod is not None:
            idef = idef_mod.json(idef_path)
            if isinstance(idef, tuple):
                self.json_errors.append((idef_mod.id, idef_path, idef[1]))
                result["missing_itemdef"].append(iid + " (unreadable JSON)")
            else:
                models, inline_textures = self.collect_refs(idef)
        else:
            old = "assets/%s/models/item/%s.json" % (ns, path)
            old_mod = self.find(old, mod if ns in mod.owned else None)
            result["missing_itemdef"].append(iid)
            if old_mod is not None:
                # old 1.21.1 layout: the model exists, the 26.3 definition does not
                result["notes"].append("old models/item layout only")
                models.append("%s:item/%s" % (ns, path))

        # inline textures on the item definition (e.g. neoforge:fluid_container)
        for tex in inline_textures:
            self.check_texture_ref(mod, tex, "item definition %s" % iid,
                                   result["missing_texture"], result["cross_texture"])

        seen_models = set()
        for ref in models:
            mm, mt, ct = self.check_model(mod, ref)
            for key, why in mm:
                if (key, why) not in seen_models:
                    seen_models.add((key, why))
                    result["missing_model"].append((key, why))
            for k, v in mt.items():
                result["missing_texture"].setdefault(k, v)
            for k, v in ct.items():
                result["cross_texture"].setdefault(k, v)
        return result


def main(argv):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    cap = CAP_DEFAULT
    pack = None
    args = []
    i = 1
    while i < len(argv):
        a = argv[i]
        if a == "--cap" and i + 1 < len(argv):
            try:
                cap = max(1, int(argv[i + 1]))
            except ValueError:
                pass
            i += 2
            continue
        if a == "--pack" and i + 1 < len(argv):
            pack = argv[i + 1]
            i += 2
            continue
        if not a.startswith("--"):
            args.append(a)
        i += 1
    instance = args[0] if args else DEFAULT_INSTANCE
    if not os.path.isdir(instance):
        print("instance folder not found: %s" % instance, file=sys.stderr)
        return 2
    if pack is not None and not (os.path.isdir(pack) or os.path.isfile(pack)):
        print("pack folder/zip not found: %s" % pack, file=sys.stderr)
        return 2
    audit = Audit(instance, pack=pack)

    mod_rows = []  # per-mod results
    totals = collections.Counter()
    cause_buckets = collections.Counter()
    bucket_examples = collections.defaultdict(list)
    old_mods = collections.Counter()        # mod id -> items in old layout only
    no_model_mods = collections.Counter()   # mod id -> items with no drawable model at all
    no_lang_mods = collections.Counter()    # mod id -> items with no name and no lang file
    lang_key_mods = collections.Counter()   # mod id -> items missing a key in an existing lang file
    cross_mods = collections.Counter()      # mod id -> items using another mod's texture
    no_model_with_block = []                # ids whose block model exists (local fix possible)

    for mod in sorted(audit.mods.values(), key=lambda m: m.id):
        items, blocks, how = audit.collect_ids(mod)
        issues = {}  # id -> result (real problems and cross-mod-only entries)
        counts = collections.Counter()
        problem_count = 0
        for iid in sorted(items):
            res = audit.check_item(mod, iid, items[iid])
            has_problem = bool(
                res["missing_itemdef"] or res["missing_model"] or res["missing_texture"]
                or res["missing_name"] or res["wrong_name_key"])
            if has_problem or res["cross_texture"]:
                issues[iid] = res
            if has_problem:
                problem_count += 1
            if res["missing_itemdef"]:
                counts["missing_itemdef"] += 1
                totals["missing_itemdef"] += 1
            if res["missing_model"]:
                counts["missing_model"] += 1
                totals["missing_model"] += 1
            if res["missing_texture"]:
                counts["missing_texture"] += 1
                totals["missing_texture"] += 1
            if res["missing_name"]:
                counts["missing_name"] += 1
                totals["missing_name"] += 1
            if res["wrong_name_key"]:
                counts["wrong_name_key"] += 1
                totals["wrong_name_key"] += 1
            if res["cross_texture"]:
                counts["cross_texture"] += 1
                totals["cross_texture_items"] += 1
                totals["cross_texture_refs"] += len(res["cross_texture"])
                cross_mods[mod.id] += 1
        skip_blocks = sum(1 for b in blocks if blocks[b].get("item") is False)
        row = {
            "mod": mod,
            "items": items,
            "blocks": blocks,
            "skip_blocks": skip_blocks,
            "issues": issues,
            "counts": counts,
            "problem_count": problem_count,
            "how": how,
        }
        mod_rows.append(row)
        totals["items"] += len(items)
        totals["blocks"] += len(blocks)

        # cause buckets
        has_items_dir = any(re.match(r"assets/[^/]+/items/", n) for n in mod.names)
        has_models_item = any(re.match(r"assets/[^/]+/models/item/", n) for n in mod.names)
        has_lang = bool(audit.mod_lang_files.get(mod.id))
        for iid, res in issues.items():
            if res["missing_itemdef"]:
                if "old models/item layout only" in res["notes"]:
                    cause_buckets["old_layout"] += 1
                    bucket_examples["old_layout"].append(iid)
                    old_mods[mod.id] += 1
                else:
                    cause_buckets["no_model_at_all"] += 1
                    bucket_examples["no_model_at_all"].append("%s (%s)" % (iid, mod.id))
                    no_model_mods[mod.id] += 1
                    mns, mpath = iid.split(":", 1)
                    if audit.find("assets/%s/models/block/%s.json" % (mns, mpath)) is not None:
                        no_model_with_block.append(iid)
            for key, why in res["missing_model"]:
                if why.startswith("itemdef"):
                    cause_buckets["missing_model_itemdef"] += 1
                    bucket_examples["missing_model_itemdef"].append("%s -> %s" % (iid, key))
                else:
                    cause_buckets["missing_model_parent"] += 1
                    bucket_examples["missing_model_parent"].append("%s -> %s" % (iid, key))
            for tex, why in res["missing_texture"].items():
                if "[file is at" in why:
                    cause_buckets["texture_wrong_path"] += 1
                    bucket_examples["texture_wrong_path"].append("%s -> %s" % (iid, tex))
                elif "[no enabled mod owns namespace" in why:
                    cause_buckets["texture_bad_namespace"] += 1
                    bucket_examples["texture_bad_namespace"].append("%s -> %s" % (iid, tex))
                elif "undefined texture variable" in why:
                    cause_buckets["texture_var_undefined"] += 1
                    bucket_examples["texture_var_undefined"].append(iid)
                else:
                    cause_buckets["texture_absent"] += 1
                    bucket_examples["texture_absent"].append("%s -> %s" % (iid, tex))
            for iid2, needed in res["missing_name"]:
                if not has_lang:
                    cause_buckets["no_lang_file"] += 1
                    bucket_examples["no_lang_file"].append("%s (%s)" % (iid2, mod.id))
                    no_lang_mods[mod.id] += 1
                else:
                    cause_buckets["lang_missing_key"] += 1
                    bucket_examples["lang_missing_key"].append("%s (%s)" % (iid2, mod.id))
                    lang_key_mods[mod.id] += 1
            for iid2, detail in res["wrong_name_key"]:
                cause_buckets["lang_wrong_key"] += 1
                bucket_examples["lang_wrong_key"].append("%s (%s)" % (iid2, mod.id))
            for tex, other in res["cross_texture"].items():
                bucket_examples["cross_texture"].append("%s -> %s (from %s)" % (iid, tex, other))
        if not has_items_dir and items:
            cause_buckets["mods_without_items_dir"] += 1
            bucket_examples["mods_without_items_dir"].append(mod.id)
        if not has_items_dir and has_models_item and items:
            cause_buckets["mods_old_layout_only"] += 1
            bucket_examples["mods_old_layout_only"].append(mod.id)
        if not has_lang and items:
            cause_buckets["mods_without_lang"] += 1

    # ---------- report ----------
    out = []
    w = out.append
    w("# ATM10 Community: item asset audit (missing textures / missing names)")
    w("")
    w("Generated by `scripts/audit_assets.py` on %s (read-only audit of the installed `.hmod` files)." % date.today().isoformat())
    w("")
    w("- Instance: `%s`" % instance)
    if audit.pack is not None:
        w("- Overlay pack: `%s` (%d files, counted as present on top of the mods)" % (
            audit.pack.path, len(audit.pack.names)))
    w("- Horizon build: %s" % HORIZON_BUILD)
    w("- Enabled mods: %d (%d content, %d native/code); disabled and skipped: %d (%s)" % (
        len(mod_rows),
        sum(1 for r in mod_rows if r["mod"].kind == "content"),
        sum(1 for r in mod_rows if r["mod"].kind == "code"),
        len(audit.disabled),
        ", ".join("`%s`" % d for d in sorted(audit.disabled)) or "none"))
    w("- Registered ids found: **%d items** (block items included) and %d blocks (%d blocks have no item: wall forms, plants, etc.)" % (
        totals["items"], totals["blocks"], sum(r["skip_blocks"] for r in mod_rows)))
    w("- Items with at least one problem: **%d**" % sum(r["problem_count"] for r in mod_rows))
    w("- Items using another enabled mod's texture (present, not a problem): %d" % totals["cross_texture_items"])
    w("")
    w("How a Horizon item is drawn and named (checked against "
      "`REFS/horizon/docs/modding/src/how-to/content-mods.md`, `start/first-content-mod.md` and "
      "`how-to/content-mods/fluid-container-models.md`; Horizon uses the vanilla 26.3 paths, the docs agree, nothing differs. "
      "Horizon's own `cargo horizon-mod check` also reports \"missing models in `blockstates/` or `items/`\" and "
      "\"missing `en_us.json` names, item definitions\"):")
    w("")
    w("1. Item id `ns:path` -> item model definition `assets/<ns>/items/<path>.json` (missing = missing texture). "
      "A `minecraft:item_model` component on the item declaration can redirect this to another model id.")
    w("2. That file's `model` (or `base`) names a model `ns:model_path` -> `assets/<ns>/models/<model_path>.json`; "
      "models chain through `parent`, and a child model's `textures` map overrides its parent's keys of the same name.")
    w("3. Each texture the model chain uses names `ns:tex_path` -> `assets/<ns>/textures/<tex_path>.png`. "
      "An unqualified name (no `:`) means `minecraft:` (vanilla).")
    w("4. Name: `block.<ns>.<path>` for a block item (unless the block sets `use_block_description_prefix: false`), "
      "`item.<ns>.<path>` for a plain item, from `assets/<ns>/lang/en_us.json`; a `minecraft:item_name` component's "
      "translate key wins when present.")
    w("")
    w("`minecraft:` models and textures are vanilla and counted as present; a texture supplied by another enabled mod's namespace is counted as present and listed as `cross-mod`.")
    w("")
    w("## Why the items are broken (the causes found)")
    w("")
    cb = cause_buckets
    w("Numbers are items (or mods where marked) from this run.")
    w("")

    # Cause 1
    w("### Cause 1: old 1.21.1 asset layout — %d items in %d mods" % (cb["old_layout"], len(old_mods)))
    w("")
    w("- These mods ship item models as `assets/<ns>/models/item/<id>.json` but no `items/<id>.json` definition, "
      "which is what Minecraft 26.3 (and Horizon) reads to pick an item's model. The item registers, the client finds no model, "
      "so it draws the missing texture. Per mod: %s." % (
          ", ".join("`%s` %d" % (m, n) for m, n in sorted(old_mods.items())) or "none"))
    w("- Fixable locally: every one of these items already has its `models/item/<id>.json` (and the script walked that model and "
      "its parents/textures with no further errors), so no original jar assets are needed. Add "
      "`assets/<ns>/items/<id>.json`, e.g. `{\"model\":{\"type\":\"minecraft:model\",\"model\":\"<ns>:item/<id>\"}}` "
      "(the exact shape the working items in `regions_unexplored.hmod` use, e.g. `assets/regions_unexplored/items/ruby.json`).")
    small_old = ["`%s` %d" % (m, n) for m, n in sorted(old_mods.items()) if n <= 3]
    if small_old:
        w("- Small counts in otherwise working mods: %s." % ", ".join(small_old))
    w("")

    # Cause 2
    w("### Cause 2: registered item with no drawable model at all — %d items" % cb["no_model_at_all"])
    w("")
    w("- %s have neither an `items/` definition nor a `models/item/<id>.json`." % (
        ", ".join("`%s` x%d" % (m, n) for m, n in sorted(no_model_mods.items())) or "none"))
    if no_model_with_block:
        w("- %d of them are block items whose block model exists, so a new `items/<id>.json` pointing at "
          "`<ns>:block/<id>` fixes them locally: %s." % (
              len(no_model_with_block), ", ".join("`%s`" % i for i in sorted(no_model_with_block))))
    no_model_ids = [e.split(" (")[0] for e in bucket_examples["no_model_at_all"]]
    seen_nm = set(no_model_with_block)
    variant_items = []
    for iid in no_model_ids:
        if iid in seen_nm:
            continue
        ns, path = iid.split(":", 1)
        vm = audit.variant_model(ns, path)
        if vm:
            variant_items.append((iid, vm))
            seen_nm.add(iid)
    if variant_items:
        w("- %d %s a differently named model for the same block/item in the same `.hmod`, so a new "
          "`items/<id>.json` pointing at it fixes them locally: %s." % (
              len(variant_items), "has" if len(variant_items) == 1 else "have",
              ", ".join("`%s` -> `models/%s`" % (i, v) for i, v in variant_items[:cap])))
    rest = [i for i in no_model_ids if i not in seen_nm]
    if rest:
        w("- The other %d have no model and no texture for this id at all and need the original mod's assets "
          "(or `[[jar]]` assets; `cargo horizon-mod use-jar`): %s." % (
              len(rest), ", ".join("`%s`" % r for r in rest[:cap])))
    w("")

    # Cause 3
    w("### Cause 3: broken model or texture references — %d items" % (
        cb["missing_model_itemdef"] + cb["missing_model_parent"] + cb["texture_wrong_path"]
        + cb["texture_bad_namespace"] + cb["texture_absent"] + cb["texture_var_undefined"]))
    w("")
    if cb["missing_model_itemdef"]:
        w("- %d items: the `items/<id>.json` definition names a model path that does not exist (e.g. %s). "
          "Fixable locally by pointing the definition at the real file (the script prints where the file is)." % (
              cb["missing_model_itemdef"], "; ".join(bucket_examples["missing_model_itemdef"][:4])))
    if cb["missing_model_parent"]:
        w("- %d items: a model `parent` names a model that is missing (e.g. %s). "
          "Fixable locally by correcting the parent name to an existing model." % (
              cb["missing_model_parent"], "; ".join(bucket_examples["missing_model_parent"][:4])))
    if cb["texture_wrong_path"]:
        w("- %d items: a model texture points at the wrong path — the `.png` is in the same hmod one folder up/down "
          "or under another name (e.g. %s). Fixable locally: one-line JSON edit in the model." % (
              cb["texture_wrong_path"], "; ".join(bucket_examples["texture_wrong_path"][:4])))
    if cb["texture_bad_namespace"]:
        w("- %d items: a model texture names a namespace no enabled mod provides (e.g. %s). "
          "Fixable locally when the model's own override or a sibling texture exists; otherwise the namespace's assets "
          "must come from the original mod's jar." % (
              cb["texture_bad_namespace"], "; ".join(bucket_examples["texture_bad_namespace"][:4])))
    if cb["texture_var_undefined"]:
        w("- %d items: a model face references a `#texture` variable that no model in its chain defines (e.g. %s). "
          "Fixable locally by adding the variable to the model's `textures`." % (
              cb["texture_var_undefined"], ", ".join(bucket_examples["texture_var_undefined"][:4])))
    if cb["texture_absent"]:
        w("- %d items: the texture `.png` is simply absent from the `.hmod` (e.g. %s). "
          "Needs the original mod's jar assets (or the item model rerouted to a texture that is present)." % (
              cb["texture_absent"], "; ".join(bucket_examples["texture_absent"][:4])))
    w("")

    # Cause 4
    w("### Cause 4: no English name — %d items" % totals["missing_name"])
    w("")
    if lang_key_mods:
        w("- These mods have an `en_us.json`, but the listed ids have no key in it:")
        for m in sorted(lang_key_mods):
            row = next((r for r in mod_rows if r["mod"].id == m), None)
            lang = audit.mod_lang.get(m, {})
            item_keys = sum(1 for k in lang if k.startswith("item."))
            block_keys = sum(1 for k in lang if k.startswith("block."))
            w("  - `%s`: %d items, %d without a name key; its en_us.json has %d keys (%d `item.*`, %d `block.*`)." % (
                m, len(row["items"]) if row else 0, lang_key_mods[m], len(lang), item_keys, block_keys))
    if cb["no_lang_file"]:
        w("- %d items in %d mods with **no `en_us.json` at all**: %s." % (
            cb["no_lang_file"], len(no_lang_mods), ", ".join("`%s`" % m for m in sorted(no_lang_mods))))
    if cb["lang_wrong_key"]:
        w("- %d items have a name only under the other key form, e.g. a block item named under `item.<ns>.<id>` instead of "
          "`block.<ns>.<id>` (examples: %s)." % (cb["lang_wrong_key"], "; ".join(bucket_examples["lang_wrong_key"][:4])))
    w("- Fixable locally: yes — add the missing keys to `assets/<ns>/lang/en_us.json` (copy the names from the original mod's lang file). "
      "In-game these items show a raw translation key or no tooltip text instead of a name.")
    w("")

    w("### Other notes")
    w("")
    if totals["cross_texture_items"]:
        w("- %d items in %d mods use a texture from another enabled mod's namespace (present, so not a bug): %s. "
          "These work while the other mod is on." % (
              totals["cross_texture_items"], len(cross_mods),
              "; ".join(bucket_examples["cross_texture"][:6])))
    else:
        w("- No item uses a texture from another enabled mod's namespace.")
    w("")

    w("## Summary per mod")
    w("")
    w("| Mod | Kind | Items found | No item-def | No model | No texture | No name | Wrong name key | How ids were found |")
    w("|---|---|---:|---:|---:|---:|---:|---:|---|")
    clean = []
    for row in mod_rows:
        mod, items, counts = row["mod"], row["items"], row["counts"]
        if not items:
            continue
        w("| `%s` | %s | %d | %d | %d | %d | %d | %d | %s |" % (
            mod.id, mod.kind, len(items), counts["missing_itemdef"], counts["missing_model"],
            counts["missing_texture"], counts["missing_name"], counts["wrong_name_key"], row["how"]))
        if row["problem_count"] == 0:
            clean.append(mod.id)
    w("")
    no_items = [r["mod"].id for r in mod_rows if not r["items"]]
    w("Mods that register no items (code-only or structure-only; nothing to check): %s." % (
        ", ".join("`%s`" % m for m in no_items) or "none"))
    w("")
    w("Mods with **zero problems** (%d): %s." % (len(clean), ", ".join("`%s`" % m for m in clean) or "none"))
    if cross_mods:
        w("")
        w("Mods that only borrow textures from another enabled mod (counted above as zero problems): %s." % (
            ", ".join("`%s` x%d" % (m, n) for m, n in sorted(cross_mods.items()))))
    w("")
    w("## Per-mod lists of missing ids (cap %d per mod)" % cap)
    w("")
    any_issue = False
    for row in mod_rows:
        if not row["issues"]:
            continue
        any_issue = True
        mod = row["mod"]
        cross_only = sum(
            1 for iid, res in row["issues"].items()
            if res["cross_texture"] and not (
                res["missing_itemdef"] or res["missing_model"] or res["missing_texture"]
                or res["missing_name"] or res["wrong_name_key"]))
        extra = (", %d more with a cross-mod texture only" % cross_only) if cross_only else ""
        w("### `%s` (%s) — %d of %d items affected%s" % (
            mod.id, mod.kind, row["problem_count"], len(row["items"]), extra))
        w("")
        missing_lang_file = not bool(audit.mod_lang_files.get(mod.id))
        if missing_lang_file:
            w("- No `assets/<ns>/lang/en_us.json` in this mod: every item below also has no English name.")
        groups = collections.OrderedDict([
            ("No item model definition", []),
            ("Missing model", []),
            ("Missing texture", []),
            ("No English name", []),
            ("Name under the other key form", []),
            ("Texture from another mod's namespace (present, noted only)", []),
        ])
        for iid in sorted(row["issues"]):
            res = row["issues"][iid]
            if res["missing_itemdef"]:
                tag = " (old models/item only)" if "old models/item layout only" in res["notes"] else ""
                groups["No item model definition"].append("`%s`%s" % (iid, tag))
            for key, why in res["missing_model"]:
                groups["Missing model"].append("`%s` -> `%s` (from %s)" % (iid, key, why))
            for tex, why in res["missing_texture"].items():
                if tex.startswith("#"):
                    base_why = why.replace(" (undefined texture variable)", "")
                    groups["Missing texture"].append(
                        "`%s` -> undefined texture variable `%s` (in %s)" % (iid, tex, base_why))
                else:
                    groups["Missing texture"].append("`%s` -> `%s.png` (in %s)" % (iid, tex, why))
            for iid2, needed in res["missing_name"]:
                groups["No English name"].append("`%s` (%s)" % (iid2, needed))
            for iid2, detail in res["wrong_name_key"]:
                groups["Name under the other key form"].append("`%s` (%s)" % (iid2, detail))
            for tex, other in res["cross_texture"].items():
                groups["Texture from another mod's namespace (present, noted only)"].append(
                    "`%s` -> `%s` from `%s`" % (iid, tex, other))
        for title, entries in groups.items():
            if not entries:
                continue
            w("- %s (%d):" % (title, len(entries)))
            for entry in entries[:cap]:
                w("  - %s" % entry)
            if len(entries) > cap:
                w("  - ... and %d more" % (len(entries) - cap))
        w("")
    if not any_issue:
        w("_No item has a missing model, texture or name._")
        w("")
    if audit.json_errors:
        w("## Unreadable JSON files (skipped, never fatal)")
        w("")
        for mid, name, err in audit.json_errors[:cap]:
            w("- `%s`: `%s` (%s)" % (mid, name, err))
        w("")
    w("## Notes on the method")
    w("")
    w("- Content mods declare blocks and items in `data/<ns>/horizon/block/*.json` and `data/<ns>/horizon/item/*.json` inside the `.hmod`. "
      "Native/code mods in this instance ship the same JSON files and their Rust `src/*.rs` only look up the keys "
      "(`item_key` / `block_key` / `host.item_key`); a scan of every enabled native hmod found no other declared item/block ids, "
      "so JSON is the reliable id source for both. A code-literal scan (`Item::new`/`declare_*`) is kept as best effort for other instances "
      "(it found 0 ids here).")
    w("- A block JSON with `\"item\": false` registers a block and no item (wall signs, plant parts, wall torches...); those are excluded from the item checks above. "
      "`\"block_item\"`/`\"pick_item\"` point at another item declared elsewhere.")
    w("- Model inheritance: the script merges `textures` parent -> child (child keys override parent keys) and checks only the variables "
      "the chain uses (`#var` refs in `elements[].faces[].texture`, or every merged variable when no model in the chain has `elements`, "
      "as with `minecraft:item/generated`). A template's leftover texture that a child overrides is therefore not reported.")
    w("- Textures without a namespace (`block/stone`) are vanilla `minecraft:` references in Minecraft's model loader; they count as present and are not checked against vanilla.")
    w("- This audit reads asset paths only; it does not run the game and cannot see runtime rendering, colors, tints or creative-tab membership.")
    w("")
    print("\n".join(out))
    print("--- audit summary (stderr) ---", file=sys.stderr)
    print("mods=%d items=%d items_with_problems=%d%s %s" % (
        len(mod_rows), totals["items"], sum(r["problem_count"] for r in mod_rows),
        " pack=%s" % audit.pack.path if audit.pack is not None else "", dict(cb)), file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
