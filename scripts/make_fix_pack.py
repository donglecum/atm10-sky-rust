#!/usr/bin/env python3
"""Build the "ATM10 Community fixes" resource pack from the installed .hmod files.

Reads the enabled .hmod files of a Horizon instance (zip, read-only; never
modifies them) with the same logic as audit_assets.py, then writes ONE resource
pack folder (default packs/atm10-community-fixes) and its .zip:

  Cause 1  old 1.21.1 layout (models/item only)  -> assets/<ns>/items/<id>.json
  Cause 2  no drawable model at all              -> items/ definition pointing at an
                                                    existing block model, a variant
                                                    model, or model+textures copied
                                                    from the ATM10 mod jar
  Cause 3  broken model / texture reference      -> corrected JSON override or a
                                                    texture copied from the ATM10 jar
  Cause 4  missing en_us name                    -> assets/<ns>/lang/en_us.json with
                                                    ONLY the missing keys (lang files
                                                    merge across packs in Horizon),
                                                    names from the ATM10 jar's lang
                                                    file or derived from the id

Original Java jars are only ever opened for their data/asset files (D-013).
Never reads .class files. Missing jars are reported, never downloaded; get them
with the URLs in JAR_SOURCES below (or the printed SOURCES.md).

Usage (standard library only; run isolated):
    python -I scripts/make_fix_pack.py [--instance DIR] [--downloads DIR]
                                       [--out DIR] [--zip PATH] [--cap N]
"""

import argparse
import collections
import hashlib
import json
import os
import re
import shutil
import sys
import zipfile

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)
import audit_assets as A  # noqa: E402  (same folder, read-only import)

PROJECT = os.path.dirname(SCRIPT_DIR)
DEFAULT_DOWNLOADS = os.path.join(os.path.expanduser("~"), "hzn", "_downloads")
DEFAULT_OUT = os.path.join(PROJECT, "packs", "atm10-community-fixes")
DEFAULT_ZIP = os.path.join(PROJECT, "packs", "atm10-community-fixes.zip")
PACK_DESCRIPTION = "ATM10 Community: missing item models and names"

# 26.3 resource pack format: client.jar version.json says
#   pack_version.resource_major = 97, resource_minor = 1
# (the same numbers as horizon-core/src/version.rs RESOURCE_PACK_FORMAT = (97, 1)).
# pack.mcmeta uses 26.3's min_format/max_format range shape (packs.rs
# validate_pack_range: with a current major > 64 both are mandatory and
# pack_format must lie inside the range).
PACK_FORMAT = 97
PACK_MINOR = 1

# ATM10 versions from tracker/atm10-tracker.csv. Only consulted for asset/lang
# files, never downloaded by this script.
JAR_SOURCES = {
    "ars_nouveau": (
        "ars_nouveau-1.21.1-5.13.3.jar",
        "https://cdn.modrinth.com/data/TKB6INcv/versions/yWDnir1o/ars_nouveau-1.21.1-5.13.3.jar",
        "5.13.3",
    ),
    "chipped": (
        "chipped-neoforge-1.21.1-4.0.2.jar",
        "https://cdn.modrinth.com/data/BAscRYKm/versions/eqVowbGc/chipped-neoforge-1.21.1-4.0.2.jar",
        "4.0.2",
    ),
    "naturesaura": (
        "NaturesAura-41.10.jar",
        "https://cdn.modrinth.com/data/4cJkN3aF/versions/kJ1hHmK0/NaturesAura-41.10.jar",
        "41.10",
    ),
    "oritech": (
        "oritech-neoforge-1.21.1-1.2.13.jar",
        "https://cdn.modrinth.com/data/4sYI62kA/versions/BR0KKypH/oritech-neoforge-1.21.1-1.2.13.jar",
        "1.2.13",
    ),
    "refinedstorage": (
        "refinedstorage-neoforge-2.0.9.jar",
        "https://cdn.modrinth.com/data/KDvYkUg3/versions/lHHiI26k/refinedstorage-neoforge-2.0.9.jar",
        "2.0.9",
    ),
    "regions_unexplored": (
        "regions_unexplored-neoforge-1.21.1-0.5.9.jar",
        "https://cdn.modrinth.com/data/Tkikq67H/versions/KrbwbPuJ/regions_unexplored-neoforge-1.21.1-0.5.9.jar",
        "0.5.9",
    ),
}

# The 1.21.1 item model of ars_nouveau:potion_jar parents block/potion_jar/potion_jar_0
# (the default fill=0 model). The .hmod's blockstate fill=0 names that model
# ars_nouveau:block/potion_jar/source_jar0, while its item model still names the old
# potion_jar0, which does not exist in the .hmod.
PARENT_REROUTES = {
    ("ars_nouveau", "ars_nouveau:block/potion_jar/potion_jar0"):
        "ars_nouveau:block/potion_jar/source_jar0",
}

_jars = {}


def jar_for(ns, downloads):
    folder = os.path.join(downloads, ns)
    if not os.path.isdir(folder):
        return None
    jars = sorted(f for f in os.listdir(folder)
                  if f.endswith(".jar") and not f.endswith("-sources.jar"))
    return os.path.join(folder, jars[0]) if jars else None


def jar_zip(ns, downloads):
    if ns not in _jars:
        path = jar_for(ns, downloads)
        if path is None:
            _jars[ns] = (None, None, set())
        else:
            zf = zipfile.ZipFile(path)
            _jars[ns] = (path, zf, set(zf.namelist()))
    return _jars[ns]


def jar_has(ns, entry, downloads):
    _path, _zf, names = jar_zip(ns, downloads)
    return entry in names


def jar_read(ns, entry, downloads):
    _path, zf, names = jar_zip(ns, downloads)
    if entry not in names:
        return None
    return zf.read(entry)


def jar_lang(ns, downloads):
    entry = "assets/%s/lang/en_us.json" % ns
    raw = jar_read(ns, entry, downloads)
    if raw is None:
        return {}
    try:
        data = json.loads(raw.decode("utf-8"))
    except Exception:
        return {}
    return data if isinstance(data, dict) else {}


def derive_name(path):
    words = [w for w in re.split(r"[_/]+", path) if w]
    return " ".join(w if w.isdigit() else w[:1].upper() + w[1:] for w in words)


def put_json(files, path, data):
    files[path] = (json.dumps(data, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def load_json(audit, files, path):
    if path in files:
        return json.loads(files[path].decode("utf-8"))
    src = audit.find(path)
    if src is None:
        return None
    data = src.json(path)
    if isinstance(data, tuple):
        return None
    return data


def norm_ref(text, default_ns):
    return A.norm_id(text, default_ns)


def model_path_of(model_key):
    mns, mpath = model_key.split(":", 1)
    return "assets/%s/models/%s.json" % (mns, mpath)


def texture_path_of(tex_key):
    tns, tpath = tex_key.split(":", 1)
    return "assets/%s/textures/%s.png" % (tns, tpath)


def texture_exists(audit, files, value):
    tns, tpath = norm_ref(value, "minecraft")
    if tns == "minecraft":
        return True
    tfile = "assets/%s/textures/%s.png" % (tns, tpath)
    return tfile in files or audit.find(tfile) is not None


def itemdef_path_for(audit, iid, decl):
    ns, _path = iid.split(":", 1)
    comps = decl.get("components") if isinstance(decl.get("components"), dict) else {}
    model_id = iid
    comp_model = comps.get("minecraft:item_model")
    if isinstance(comp_model, str):
        model_id = comp_model
    mns, mpath = norm_ref(model_id, ns)
    return "assets/%s/items/%s.json" % (mns, mpath)


def item_model_refs(audit, files, iid, decl):
    ns, path = iid.split(":", 1)
    idef_path = itemdef_path_for(audit, iid, decl)
    data = load_json(audit, files, idef_path)
    if isinstance(data, dict):
        models, _textures = A.Audit.collect_refs(data)
        return models
    return ["%s:item/%s" % (ns, path)]


def chain_entries(audit, files, root_ref):
    """Follow root_ref and its parents; yield (model_key, model_file, data|None)."""
    default_ns = root_ref.split(":", 1)[0] if ":" in root_ref else "minecraft"
    mns, mpath = norm_ref(root_ref, default_ns)
    cur = "%s:%s" % (mns, mpath)
    seen = set()
    while True:
        if cur in seen:
            break
        seen.add(cur)
        mns, mpath = cur.split(":", 1)
        if mns == "minecraft":
            break
        mfile = "assets/%s/models/%s.json" % (mns, mpath)
        data = load_json(audit, files, mfile)
        if not isinstance(data, dict):
            yield (cur, mfile, None)
            break
        yield (cur, mfile, data)
        parent = data.get("parent")
        if not isinstance(parent, str) or not parent:
            break
        pns, ppath = norm_ref(parent, "minecraft")
        cur = "%s:%s" % (pns, ppath)


def replace_model_ref(node, missing_key, corrected, default_ns):
    """Recursively replace a model reference string; True when something changed."""
    changed = False
    if isinstance(node, dict):
        for key, value in list(node.items()):
            if isinstance(value, str) and ":" in value or (
                    isinstance(value, str) and key in ("model", "parent", "base")):
                if isinstance(value, str):
                    vns, vpath = norm_ref(value, default_ns)
                    if "%s:%s" % (vns, vpath) == missing_key:
                        node[key] = corrected
                        changed = True
                        continue
            if isinstance(value, (dict, list)):
                changed = replace_model_ref(value, missing_key, corrected, default_ns) or changed
    elif isinstance(node, list):
        for i, value in enumerate(node):
            if isinstance(value, str) and ":" in value:
                vns, vpath = norm_ref(value, default_ns)
                if "%s:%s" % (vns, vpath) == missing_key:
                    node[i] = corrected
                    changed = True
                    continue
            if isinstance(value, (dict, list)):
                changed = replace_model_ref(value, missing_key, corrected, default_ns) or changed
    return changed


def model_def(ref):
    return {"model": {"type": "minecraft:model", "model": ref}}


def take_jar_file(files, sources, ns, entry, downloads):
    raw = jar_read(ns, entry, downloads)
    if raw is None:
        return False
    files[entry] = raw
    path, _zf, _names = jar_zip(ns, downloads)
    sources[entry] = (os.path.basename(path), entry)
    return True


def fix_from_jar_model(audit, files, sources, ns, path, idef_path, downloads):
    """Copy a whole item model + its textures from the mod's ATM10 jar."""
    root_entry = "assets/%s/models/item/%s.json" % (ns, path)
    if not jar_has(ns, root_entry, downloads):
        return False
    pending = {}
    pending_sources = {}
    chain = []
    cur = "%s:item/%s" % (ns, path)
    seen = set()
    while True:
        if cur in seen:
            break
        seen.add(cur)
        mns, mpath = cur.split(":", 1)
        if mns == "minecraft":
            break
        mfile = "assets/%s/models/%s.json" % (mns, mpath)
        data = load_json(audit, pending, mfile)
        if not isinstance(data, dict):
            if jar_has(mns, mfile, downloads):
                raw = jar_read(mns, mfile, downloads)
                try:
                    data = json.loads(raw.decode("utf-8"))
                except Exception:
                    return False
                if audit.find(mfile) is None and mfile not in files:
                    pending[mfile] = raw
                    jpath, _zf, _names = jar_zip(mns, downloads)
                    pending_sources[mfile] = (os.path.basename(jpath), mfile)
            else:
                return False
        chain.append(data)
        parent = data.get("parent")
        if not isinstance(parent, str) or not parent:
            break
        pns, ppath = norm_ref(parent, "minecraft")
        cur = "%s:%s" % (pns, ppath)

    merged = {}
    used_vars = set()
    has_elements = False
    for data in reversed(chain):
        tex = data.get("textures")
        if isinstance(tex, dict):
            for k, v in tex.items():
                if isinstance(v, str):
                    merged[k] = v
        elements = data.get("elements")
        if isinstance(elements, list) and elements:
            has_elements = True
            for el in elements:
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
        used_vars.update(merged.keys())

    def resolve(var, depth=0):
        value = merged.get(var)
        if isinstance(value, str) and value.startswith("#") and depth < 16:
            return resolve(value[1:], depth + 1)
        return value

    for var in sorted(used_vars):
        if var == "missing":
            continue
        value = resolve(var)
        if not isinstance(value, str) or not value:
            return False
        tns, tpath = norm_ref(value, "minecraft")
        if tns == "minecraft":
            continue
        tfile = "assets/%s/textures/%s.png" % (tns, tpath)
        if tfile in files or tfile in pending or audit.find(tfile) is not None:
            continue
        if not jar_has(tns, tfile, downloads):
            return False
        jpath, _zf, _names = jar_zip(tns, downloads)
        pending[tfile] = jar_read(tns, tfile, downloads)
        pending_sources[tfile] = (os.path.basename(jpath), tfile)
        if jar_has(tns, tfile + ".mcmeta", downloads):
            pending[tfile + ".mcmeta"] = jar_read(tns, tfile + ".mcmeta", downloads)
            pending_sources[tfile + ".mcmeta"] = (os.path.basename(jpath), tfile + ".mcmeta")

    files.update(pending)
    sources.update(pending_sources)
    put_json(files, idef_path, model_def("%s:item/%s" % (ns, path)))
    return True


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    parser.add_argument("--instance", default=A.DEFAULT_INSTANCE)
    parser.add_argument("--downloads", default=DEFAULT_DOWNLOADS)
    parser.add_argument("--out", default=DEFAULT_OUT)
    parser.add_argument("--zip", default=DEFAULT_ZIP)
    parser.add_argument("--cap", type=int, default=40)
    args = parser.parse_args(argv)

    audit = A.Audit(args.instance)
    files = {}          # pack relative path -> bytes
    sources = {}        # pack path -> (jar filename, entry)
    name_sources = {}   # lang key -> "jar:<filename>" or "derived"
    derived = []        # (key, value)
    unfixed = []        # (item id, kind, detail)
    counts = collections.Counter()
    before_problem = 0
    lang_out = collections.defaultdict(dict)
    missing_jar = sorted(ns for ns in JAR_SOURCES
                         if jar_for(ns, args.downloads) is None)
    if missing_jar:
        print("WARNING: no jar in %s for: %s (names derived, jar assets skipped)"
              % (args.downloads, ", ".join(missing_jar)), file=sys.stderr)

    for mod in sorted(audit.mods.values(), key=lambda m: m.id):
        items, _blocks, _how = audit.collect_ids(mod)
        for iid in sorted(items):
            entry = items[iid]
            res = audit.check_item(mod, iid, entry)
            has_problem = bool(
                res["missing_itemdef"] or res["missing_model"] or res["missing_texture"]
                or res["missing_name"] or res["wrong_name_key"])
            if not has_problem:
                continue
            before_problem += 1
            decl = entry.get("decl") or {}
            ns, path = iid.split(":", 1)
            idef_path = itemdef_path_for(audit, iid, decl)

            # ---------- Cause 1 / 2: missing item model definition ----------
            if res["missing_itemdef"]:
                if "old models/item layout only" in res["notes"]:
                    put_json(files, idef_path, model_def("%s:item/%s" % (ns, path)))
                    counts["C1 old layout item definitions"] += 1
                else:
                    block_model = "assets/%s/models/block/%s.json" % (ns, path)
                    variant = audit.variant_model(ns, path)
                    if audit.find(block_model) is not None:
                        put_json(files, idef_path, model_def("%s:block/%s" % (ns, path)))
                        counts["C2 block-model item definitions"] += 1
                    elif variant:
                        ref = "%s:%s" % (ns, variant[:-5] if variant.endswith(".json") else variant)
                        put_json(files, idef_path, model_def(ref))
                        counts["C2 variant-model item definitions"] += 1
                    elif fix_from_jar_model(audit, files, sources, ns, path, idef_path,
                                            args.downloads):
                        counts["C2 jar-model item definitions"] += 1
                    else:
                        unfixed.append((iid, "no drawable model",
                                        "no block/variant model in the .hmod and no matching "
                                        "model+textures in the ATM10 jar"))
                        counts["C2 not fixable"] += 1

            # ---------- Cause 3a: missing model (definition or parent) ----------
            if res["missing_model"]:
                for missing_key, why in res["missing_model"]:
                    mns = missing_key.split(":", 1)[0]
                    hint = re.search(r"\[file is at models/(.+)\.json\]", why)
                    if why.startswith("itemdef"):
                        corrected = "%s:%s" % (mns, hint.group(1)) if hint else None
                        if (corrected is None
                                or (audit.find(model_path_of(corrected)) is None
                                    and model_path_of(corrected) not in files)):
                            unfixed.append((iid, "missing item model",
                                            "%s (no existing model to point at)" % missing_key))
                            counts["C3 missing itemdef model not fixable"] += 1
                            continue
                        data = load_json(audit, files, idef_path)
                        if isinstance(data, dict) and replace_model_ref(
                                data, missing_key, corrected, ns):
                            put_json(files, idef_path, data)
                            counts["C3 item definition rerouted"] += 1
                        else:
                            unfixed.append((iid, "missing item model",
                                            "%s (could not rewrite item definition)" % missing_key))
                            counts["C3 missing itemdef model not fixable"] += 1
                        continue

                    # Missing parent: find the model file whose parent is missing_key.
                    target_file = None
                    target_data = None
                    referrer = why.split(" ", 1)[0]
                    for ref in item_model_refs(audit, files, iid, decl):
                        for _mkey, mfile, mdata in chain_entries(audit, files, ref):
                            if not isinstance(mdata, dict):
                                continue
                            parent = mdata.get("parent")
                            if not isinstance(parent, str):
                                continue
                            # parent is relative to the model's namespace
                            owner_ns = mfile.split("/")[1]
                            pns, ppath = norm_ref(parent, owner_ns)
                            if "%s:%s" % (pns, ppath) == missing_key:
                                target_file, target_data = mfile, mdata
                                break
                        if target_file:
                            break
                    if target_file is None:
                        unfixed.append((iid, "missing parent model",
                                        "%s (parent reference not found in chain)" % missing_key))
                        counts["C3 missing parent not fixable"] += 1
                        continue
                    corrected = None
                    if hint:
                        cand = "%s:%s" % (mns, hint.group(1))
                        # avoid a self/cycle: the hint may just name the referrer model
                        if cand != referrer and (
                                audit.find(model_path_of(cand)) is not None
                                or model_path_of(cand) in files or cand == missing_key):
                            if cand != referrer:
                                corrected = cand
                    if corrected is None:
                        corrected = PARENT_REROUTES.get((mod.id, missing_key))
                    if (corrected is None
                            or (audit.find(model_path_of(corrected)) is None
                                and model_path_of(corrected) not in files)):
                        unfixed.append((iid, "missing parent model",
                                        "%s (no existing model to reparent to)" % missing_key))
                        counts["C3 missing parent not fixable"] += 1
                        continue
                    target_data["parent"] = corrected
                    put_json(files, target_file, target_data)
                    counts["C3 parent model corrected"] += 1

            # ---------- Cause 3b: missing textures/variables ----------
            if res["missing_texture"]:
                refs = item_model_refs(audit, files, iid, decl)
                for tex_key, why in res["missing_texture"].items():
                    hint = re.search(r"\[file is at textures/(.+)\.png\]", why)
                    if hint:
                        tns = tex_key.split(":", 1)[0]
                        new_tex = "%s:%s" % (tns, hint.group(1))
                        changed = False
                        for ref in refs:
                            for _mkey, mfile, mdata in chain_entries(audit, files, ref):
                                if not isinstance(mdata, dict):
                                    continue
                                texmap = mdata.get("textures")
                                if not isinstance(texmap, dict):
                                    continue
                                for k, v in list(texmap.items()):
                                    if isinstance(v, str) and v == tex_key:
                                        texmap[k] = new_tex
                                        put_json(files, mfile, mdata)
                                        changed = True
                                        break
                                if changed:
                                    break
                            if changed:
                                break
                        if changed:
                            counts["C3 texture path corrected"] += 1
                        else:
                            unfixed.append((iid, "missing texture",
                                            "%s (defining model not found)" % tex_key))
                            counts["C3 texture wrong path not fixable"] += 1
                        continue

                    if "undefined texture variable" in why:
                        var = tex_key[1:] if tex_key.startswith("#") else tex_key
                        done = False
                        for ref in refs:
                            for _mkey, mfile, mdata in chain_entries(audit, files, ref):
                                if not isinstance(mdata, dict):
                                    continue
                                uses = False
                                for el in mdata.get("elements") or []:
                                    if not isinstance(el, dict):
                                        continue
                                    for face in (el.get("faces") or {}).values():
                                        if isinstance(face, dict) and face.get("texture") == "#" + var:
                                            uses = True
                                if not uses:
                                    continue
                                texmap = mdata.get("textures")
                                if not isinstance(texmap, dict):
                                    texmap = {}
                                    mdata["textures"] = texmap
                                value = None
                                if ":" in var and texture_exists(audit, files, var):
                                    value = var
                                if value is None:
                                    for k in ("particle", "all", "side", "top", "layer0"):
                                        v = texmap.get(k)
                                        if isinstance(v, str) and not v.startswith("#") \
                                                and texture_exists(audit, files, v):
                                            value = v
                                            break
                                if value is None:
                                    for v in texmap.values():
                                        if isinstance(v, str) and not v.startswith("#") \
                                                and texture_exists(audit, files, v):
                                            value = v
                                            break
                                if value is not None:
                                    texmap[var] = value
                                    put_json(files, mfile, mdata)
                                    counts["C3 texture variable added"] += 1
                                    done = True
                                break
                            if done:
                                break
                        if not done:
                            unfixed.append((iid, "undefined texture variable",
                                            "#%s (no texture to bind)" % var))
                            counts["C3 texture variable not fixable"] += 1
                        continue

                    # Absent texture (or bad namespace): jar file, else reroute via jar model.
                    tns, tpath = norm_ref(tex_key, "minecraft")
                    if tns != "minecraft" and jar_has(tns, texture_path_of(tex_key), args.downloads):
                        take_jar_file(files, sources, tns, texture_path_of(tex_key), args.downloads)
                        meta = texture_path_of(tex_key) + ".mcmeta"
                        if jar_has(tns, meta, args.downloads):
                            take_jar_file(files, sources, tns, meta, args.downloads)
                        counts["C3 texture copied from jar"] += 1
                        continue
                    changed = False
                    for ref in refs:
                        for _mkey, mfile, mdata in chain_entries(audit, files, ref):
                            if not isinstance(mdata, dict):
                                continue
                            texmap = mdata.get("textures")
                            if not isinstance(texmap, dict):
                                continue
                            for k, v in list(texmap.items()):
                                if not isinstance(v, str) or v != tex_key:
                                    continue
                                mm = re.match(r"assets/([^/]+)/", mfile)
                                modns = mm.group(1) if mm else tns
                                raw = jar_read(modns, mfile, args.downloads)
                                if raw is None:
                                    continue
                                try:
                                    jdata = json.loads(raw.decode("utf-8"))
                                except Exception:
                                    continue
                                jtex = jdata.get("textures") if isinstance(jdata, dict) else None
                                cand = jtex.get(k) if isinstance(jtex, dict) else None
                                if isinstance(cand, str) and not cand.startswith("#") \
                                        and cand != tex_key \
                                        and texture_exists(audit, files, cand):
                                    texmap[k] = cand
                                    put_json(files, mfile, mdata)
                                    changed = True
                                    break
                            if changed:
                                break
                        if changed:
                            break
                    if changed:
                        counts["C3 texture rerouted via jar model"] += 1
                    else:
                        unfixed.append((iid, "missing texture",
                                        "%s.png (absent from the .hmod and the ATM10 jar)" % tex_key))
                        counts["C3 texture absent not fixable"] += 1

            # ---------- Cause 4: missing English name ----------
            for iid2, needed in res["missing_name"]:
                mm = re.search(r"`([^`]+)`", needed)
                if not mm:
                    unfixed.append((iid2, "missing name", needed))
                    counts["C4 name not fixable"] += 1
                    continue
                key = mm.group(1)
                parts = key.split(".")
                kns = parts[1] if len(parts) >= 3 and parts[0] in ("item", "block") else ns
                lang = jar_lang(kns, args.downloads)
                if isinstance(lang.get(key), str) and lang[key]:
                    value = lang[key]
                    jpath = jar_for(kns, args.downloads)
                    name_sources[key] = "jar:" + os.path.basename(jpath)
                    counts["C4 names from jar lang"] += 1
                else:
                    value = derive_name(iid2.split(":", 1)[1])
                    name_sources[key] = "derived"
                    derived.append((key, value))
                    counts["C4 names derived from id"] += 1
                lang_out[kns][key] = value

    for kns, keys in sorted(lang_out.items()):
        put_json(files, "assets/%s/lang/en_us.json" % kns, dict(sorted(keys.items())))

    # ---------- write pack folder ----------
    out_dir = os.path.abspath(args.out)
    if os.path.isdir(out_dir):
        shutil.rmtree(out_dir)
    os.makedirs(out_dir)
    mcmeta = {
        "pack": {
            "pack_format": PACK_FORMAT,
            "min_format": [PACK_FORMAT, PACK_MINOR],
            "max_format": [PACK_FORMAT, PACK_MINOR],
            "description": PACK_DESCRIPTION,
        }
    }
    put_json(files, "pack.mcmeta", mcmeta)
    for rel in sorted(files):
        target = os.path.join(out_dir, *rel.split("/"))
        os.makedirs(os.path.dirname(target), exist_ok=True)
        with open(target, "wb") as handle:
            handle.write(files[rel])

    # ---------- audit the pack on top of the instance ----------
    after = A.Audit(args.instance, pack=out_dir)
    after_problem = 0
    after_causes = collections.Counter()
    after_items = []
    for mod in sorted(after.mods.values(), key=lambda m: m.id):
        items, _blocks, _how = after.collect_ids(mod)
        for iid in sorted(items):
            res = after.check_item(mod, iid, items[iid])
            if res["missing_itemdef"] or res["missing_model"] or res["missing_texture"] \
                    or res["missing_name"] or res["wrong_name_key"]:
                after_problem += 1
                if res["missing_itemdef"]:
                    after_causes["no item definition"] += 1
                if res["missing_model"]:
                    after_causes["missing model"] += 1
                if res["missing_texture"]:
                    after_causes["missing texture"] += 1
                if res["missing_name"]:
                    after_causes["missing name"] += 1
                if res["wrong_name_key"]:
                    after_causes["wrong name key"] += 1
                bits = []
                if res["missing_itemdef"]:
                    bits.append("no item definition")
                for key, why in res["missing_model"]:
                    bits.append("missing model %s (%s)" % (key, why))
                for key, why in res["missing_texture"].items():
                    bits.append("missing texture %s (%s)" % (key, why))
                for iid2, needed in res["missing_name"]:
                    bits.append("missing name %s" % needed)
                after_items.append((iid, "; ".join(bits)))

    # ---------- README.md and SOURCES.md ----------
    readme = [
        "# ATM10 Community fixes (resource pack)",
        "",
        "One resource pack that fixes the missing item textures and names of the ATM10",
        "Community Horizon instance WITHOUT editing any `.hmod`. It sits on top of the mods",
        "in `resourcepacks/` (enable it on the Resource Packs screen).",
        "",
        "Generated by `scripts/make_fix_pack.py` from the installed `.hmod` files; it is",
        "private, local-only (D-008) and is not published anywhere.",
        "",
        "## What it fixes",
        "",
        "- Old 1.21.1 asset layout: adds `assets/<ns>/items/<id>.json` for every item that",
        "  only had `assets/<ns>/models/item/<id>.json` (%d)." % counts["C1 old layout item definitions"],
        ("- Items with no drawable model: `items/` definitions pointing at an existing block "
         "model, an existing variant model, or a model+textures copied from the mod's "
         "original ATM10 jar (%d from block models, %d from variant models, %d from jars)." % (
             counts["C2 block-model item definitions"], counts["C2 variant-model item definitions"],
             counts["C2 jar-model item definitions"])),
        ("- Broken model/texture references: corrected item definitions (%d), corrected model "
         "parents (%d), corrected texture paths (%d), added missing texture variables (%d), "
         "textures copied from the original ATM10 jar (%d), textures rerouted via the jar's "
         "own model (%d)." % (
             counts["C3 item definition rerouted"], counts["C3 parent model corrected"],
             counts["C3 texture path corrected"], counts["C3 texture variable added"],
             counts["C3 texture copied from jar"], counts["C3 texture rerouted via jar model"])),
        ("- Missing English names: %d keys added to `assets/<ns>/lang/en_us.json` (%d from the "
         "original ATM10 jar's en_us.json, %d derived from the id). Horizon merges language "
         "files across packs and mods key by key, so only the missing keys are shipped." % (
             counts["C4 names from jar lang"] + counts["C4 names derived from id"],
             counts["C4 names from jar lang"], counts["C4 names derived from id"])),
        "",
        "Audit of the instance before and after adding this pack:",
        "",
        "- Before: %d items with a problem." % before_problem,
        "- After (with `--pack`): %d items still have a problem." % after_problem,
        "",
        "## Still broken (needs assets nobody has)",
        "",
    ]
    if after_items:
        for iid, detail in after_items[:args.cap]:
            readme.append("- `%s`: %s" % (iid, detail))
        if len(after_items) > args.cap:
            readme.append("- ... and %d more" % (len(after_items) - args.cap))
    else:
        readme.append("- None: every item has a model, texture and English name.")
    readme += [
        "",
        "## How it was made / how to rebuild",
        "",
        "1. Original jar assets (data/lang files only, D-013; never `.class` files) were",
        "   downloaded into `~/hzn/_downloads/<modid>/` (see `SOURCES.md`).",
        "2. Rebuild the pack folder and its `.zip`:",
        "",
        "   ```sh",
        "   cd \"$env:USERPROFILE\\Projects\\ATM 10 Rust Port\"",
        "   python -I scripts/make_fix_pack.py",
        "   ```",
        "",
        "3. Check it on top of the mods (read-only; shows before/after problems):",
        "",
        "   ```sh",
        "   python -I scripts/audit_assets.py --pack packs/atm10-community-fixes --cap 30",
        "   ```",
        "",
        "4. Install: copy `packs/atm10-community-fixes.zip` into the instance's",
        "   `resourcepacks/` folder and enable it above the mods.",
        "",
        "Item definition shape and pack.mcmeta format were checked against Horizon's",
        "`docs/resource-packs.md`, `docs/modding/src/how-to/content-mods.md`, and the 26.3",
        "client's own `version.json` (`resource_major` 97, `resource_minor` 1).",
        "",
    ]
    with open(os.path.join(out_dir, "README.md"), "w", encoding="utf-8", newline="\n") as handle:
        handle.write("\n".join(readme))

    src_lines = [
        "# Sources",
        "",
        "Bundled asset files come only from the original mods' ATM10 jars (D-013: assets/data",
        "only; no `.class` file was opened). Names in `en_us.json` overrides are listed below.",
        "",
        "## Original jars consulted",
        "",
        "| Mod | ATM10 version | Jar file | SHA-256 | Source |",
        "|---|---|---|---|---|",
    ]
    for ns in sorted(JAR_SOURCES):
        filename, url, version = JAR_SOURCES[ns]
        path = jar_for(ns, args.downloads)
        if path:
            with open(path, "rb") as handle:
                digest = hashlib.sha256(handle.read()).hexdigest()
            src_lines.append("| `%s` | %s | `%s` | `%s` | %s |" % (
                ns, version, filename, digest, url))
        else:
            src_lines.append("| `%s` | %s | `%s` (not present) | - | %s |" % (
                ns, version, filename, url))
    src_lines += ["", "## Files copied from jars into the pack", ""]
    if sources:
        src_lines += ["| Pack path | Source jar | Jar entry |", "|---|---|---|"]
        for path in sorted(sources):
            jar_name, entry = sources[path]
            src_lines.append("| `%s` | `%s` | `%s` |" % (path, jar_name, entry))
    else:
        src_lines.append("None.")
    src_lines += ["", "## Names taken from jar `en_us.json` files", ""]
    jar_names = [(k, v) for k, v in sorted(name_sources.items()) if v.startswith("jar:")]
    if jar_names:
        for key, source in jar_names:
            src_lines.append("- `%s` (from `%s`)" % (key, source[4:]))
    else:
        src_lines.append("None.")
    src_lines += ["",
                  "## Names derived from the item id (no key in the ATM10 jar's en_us.json)", ""]
    if derived:
        for key, value in derived:
            src_lines.append("- `%s` = \"%s\"" % (key, value))
    else:
        src_lines.append("None.")
    src_lines += ["", "## Not fixed", ""]
    if unfixed:
        for iid, kind, detail in unfixed:
            src_lines.append("- `%s`: %s — %s" % (iid, kind, detail))
        for iid, detail in after_items:
            if not any(u[0] == iid for u in unfixed):
                src_lines.append("- `%s`: %s" % (iid, detail))
    else:
        src_lines.append("None.")
    src_lines.append("")
    with open(os.path.join(out_dir, "SOURCES.md"), "w", encoding="utf-8", newline="\n") as handle:
        handle.write("\n".join(src_lines))

    # ---------- zip (pack.mcmeta at zip root) ----------
    zip_path = os.path.abspath(args.zip)
    os.makedirs(os.path.dirname(zip_path), exist_ok=True)
    if os.path.exists(zip_path):
        os.remove(zip_path)
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for base, _dirs, names in os.walk(out_dir):
            for name in sorted(names):
                full = os.path.join(base, name)
                rel = os.path.relpath(full, out_dir).replace(os.sep, "/")
                zf.write(full, rel)

    # ---------- summary ----------
    print("Pack folder: %s (%d files)" % (out_dir, len(files) + 2))
    print("Pack zip:    %s (%d bytes)" % (zip_path, os.path.getsize(zip_path)))
    print("Fix counts:")
    for key in sorted(counts):
        print("  %-42s %d" % (key, counts[key]))
    print("Items with problems after overlay: %d" % after_problem)
    for key in sorted(after_causes):
        print("  remaining %-32s %d" % (key, after_causes[key]))
    for iid, detail in after_items[:args.cap]:
        print("  STILL BROKEN %s: %s" % (iid, detail))
    if len(after_items) > args.cap:
        print("  ... and %d more" % (len(after_items) - args.cap))
    if missing_jar:
        print("Missing jars for: %s" % ", ".join(missing_jar))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
