#!/usr/bin/env python3
"""Report installed Horizon pack recipes that the pinned vanilla reader refuses.

The instance is opened read-only. Package recipe data is read from .hmod files
and from jars whose SHA-512 is named in the package's horizon-mod.toml.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import tomllib
import zipfile
from collections import defaultdict
from pathlib import Path

INSTANCE = Path.home() / ".local/share/horizon/instances/sky-combined"
VANILLA_TYPES = {
    "minecraft:crafting_shaped", "minecraft:crafting_shapeless",
    "minecraft:smelting", "minecraft:blasting", "minecraft:smoking",
    "minecraft:campfire_cooking", "minecraft:stonecutting",
    "minecraft:smithing_transform", "minecraft:smithing_trim",
}


def is_audit_file(name: str) -> bool:
    return name == "horizon-mod.toml" or (name.startswith("src/") and name.endswith(".rs")) or (
        name.endswith(".json")
        and (name.startswith("assets/") and "/items/" in name
             or name.startswith("data/") and any(part in name for part in (
                 "/recipe/", "/recipe_filter/", "/tags/item/",
                 "/horizon/item/", "/horizon/block/")))
    )


def canonical(value: str) -> str:
    if ":" not in value:
        return "minecraft:" + value
    return value


def read_packages(instance: Path):
    """Yield (display name, files mapping) for each installed hmod and jar."""
    seen_jars: set[str] = set()
    for folder in (instance / "horizon-mods", instance / "horizon-native-mods"):
        for package in sorted(folder.glob("*.hmod")):
            try:
                with zipfile.ZipFile(package) as archive:
                    files = {n: archive.read(n) for n in archive.namelist() if is_audit_file(n)}
            except (OSError, zipfile.BadZipFile) as exc:
                print(f"PACKAGE-ERROR {package.name}: {exc}", file=sys.stderr)
                continue
            yield package.name, files
            manifest = files.get("horizon-mod.toml")
            if not manifest:
                continue
            try:
                meta = tomllib.loads(manifest.decode("utf-8"))
            except (UnicodeDecodeError, tomllib.TOMLDecodeError):
                continue
            for jar_spec in meta.get("jar", []):
                digest = jar_spec.get("sha512") if isinstance(jar_spec, dict) else None
                if not digest or digest in seen_jars:
                    continue
                jar_path = instance / "jars" / (digest + ".jar")
                if not jar_path.is_file():
                    print(f"JAR-MISSING {package.name}: {digest}", file=sys.stderr)
                    continue
                digest_state = hashlib.sha512()
                with jar_path.open("rb") as stream:
                    for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                        digest_state.update(chunk)
                actual = digest_state.hexdigest()
                if actual != digest:
                    print(f"JAR-HASH-MISMATCH {jar_path.name}", file=sys.stderr)
                    continue
                seen_jars.add(digest)
                try:
                    with zipfile.ZipFile(jar_path) as archive:
                        files = {n: archive.read(n) for n in archive.namelist() if is_audit_file(n)}
                except (OSError, zipfile.BadZipFile) as exc:
                    print(f"JAR-ERROR {jar_path.name}: {exc}", file=sys.stderr)
                    continue
                yield jar_path.name, files


CONVENTION_TAGS = Path.home() / "horizon-refs/horizon/crates/horizon-core/src/convention_tags.rs"
# Ingredient kinds a mod answers in code (its `ingredient` hook reads `event.kind`).
MOD_KINDS: set[str] = set()


def convention_tags():
    """The common item tags the engine carries itself: {tag: values}."""
    try:
        text = CONVENTION_TAGS.read_text(encoding="utf-8")
    except OSError:
        return {}
    return {
        tag: re.findall(r'"([^"]+)"', values)
        for tag, values in re.findall(r'[A-Z_]+: "([a-z0-9_]+:[a-z0-9_/]+)" => \[([^\]]*)\]', text)
    }


def learn_kinds(entries):
    for name, raw in entries.items():
        if name.endswith(".rs") and b"IngredientEvent" in raw:
            text = raw.decode("utf-8", "replace")
            MOD_KINDS.update(re.findall(r'"([a-z0-9_]+:[a-z0-9_/]+)"', text))


def resource_files(files):
    for source, entries in files:
        for name, data in entries.items():
            if name.startswith("data/") and name.endswith(".json"):
                yield source, name, data


def collect(packages):
    item_ids: set[str] = set()
    loaded_mod_ids: set[str] = set()
    tag_files: dict[str, list[tuple[str, object]]] = defaultdict(list)
    recipes: dict[str, tuple[str, object]] = {}
    filters: list[tuple[str, object]] = []
    custom_types: dict[str, list[str]] = defaultdict(list)
    bad_json = []
    for tag, values in convention_tags().items():
        tag_files[tag].append(("engine", {"values": values}))
    for source, entries in packages:
        learn_kinds(entries)
        manifest = entries.get("horizon-mod.toml")
        if manifest:
            try:
                meta = tomllib.loads(manifest.decode("utf-8"))
                if isinstance(meta.get("id"), str):
                    loaded_mod_ids.add(meta["id"])
                if isinstance(meta.get("ported_from"), dict) and isinstance(meta["ported_from"].get("id"), str):
                    loaded_mod_ids.add(meta["ported_from"]["id"])
            except (UnicodeDecodeError, tomllib.TOMLDecodeError):
                pass
        for source, name, raw in resource_files([(source, entries)]):
            match = re.fullmatch(r"data/([^/]+)/horizon/(item|block)/(.+)\.json", name)
            if match:
                namespace, kind, path = match.groups()
                if kind == "item":
                    item_ids.add(f"{namespace}:{path}")
                else:
                    try:
                        definition = json.loads(raw)
                    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                        bad_json.append((source, name, str(exc)))
                    else:
                        has_item = name.replace("/horizon/block/", "/horizon/item/") in entries
                        no_block_item = definition.get("item") is False or (
                            isinstance(definition.get("template"), str)
                            and definition["template"].endswith("_plant")
                            and not has_item
                        )
                        if not no_block_item:
                            item_ids.add(f"{namespace}:{path}")
            match = re.fullmatch(r"data/([^/]+)/tags/item/(.+)\.json", name)
            if match:
                try:
                    tag_files[canonical(f"{match[1]}:{match[2]}")].append((source, json.loads(raw)))
                except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                    bad_json.append((source, name, str(exc)))
            if "/recipe_filter/" in name:
                try:
                    filters.append((source, json.loads(raw)))
                except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                    bad_json.append((source, name, str(exc)))
            match = re.fullmatch(r"data/([^/]+)/recipe/(.+)\.json", name)
            if match:
                rid = canonical(f"{match[1]}:{match[2]}")
                try:
                    recipe = json.loads(raw)
                except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                    bad_json.append((source, name, str(exc)))
                    continue
                recipes[rid] = (source, recipe)
                if isinstance(recipe, dict) and isinstance(recipe.get("type"), str):
                    if recipe["type"] not in VANILLA_TYPES and not recipe["type"].startswith("minecraft:crafting_"):
                        custom_types[recipe["type"]].append(rid)
        for name in entries:
            match = re.fullmatch(r"assets/([^/]+)/items/(.+)\.json", name)
            if match:
                item_ids.add(f"{match[1]}:{match[2]}")
    # Vanilla item resources are data-driven. Assets entries exist in the game jar.
    game_jars = [Path.home() / ".local/share/horizon-launcher/minecraft/versions/26.4.1/26.4.1.jar"]
    for jar in game_jars:
        try:
            with zipfile.ZipFile(jar) as archive:
                for name in archive.namelist():
                    if re.fullmatch(r"assets/minecraft/items/.+\.json", name):
                        item_ids.add("minecraft:" + name[len("assets/minecraft/items/"):-5])
                    elif re.fullmatch(r"data/minecraft/tags/item/.+\.json", name):
                        tag_files["minecraft:" + name[len("data/minecraft/tags/item/"):-5]].append((jar.name, json.loads(archive.read(name))))
        except (OSError, zipfile.BadZipFile, json.JSONDecodeError):
            continue
    return item_ids, tag_files, recipes, filters, custom_types, bad_json, loaded_mod_ids


def tag_members(tag: str, tag_files, item_ids, active=None):
    active = active or set()
    if tag in active:
        return set()
    active = active | {tag}
    found = False
    result = set()
    for _, data in tag_files.get(tag, []):
        if not isinstance(data, dict) or not isinstance(data.get("values"), list):
            continue
        found = True
        for entry in data["values"]:
            required = True
            if isinstance(entry, dict):
                value = entry.get("id")
                required = not entry.get("required") is False
            else:
                value = entry
            if not isinstance(value, str):
                continue
            if value.startswith("#"):
                nested = canonical(value[1:])
                members = tag_members(nested, tag_files, item_ids, active)
                if members is None and required:
                    continue
                result |= members or set()
            else:
                value = canonical(value)
                if value in item_ids:
                    result.add(value)
    return result if found else None


TAG_CACHE: dict[str, object] = {}


def ingredient_error(value, item_ids, tag_files):
    if isinstance(value, str):
        if value.startswith("#"):
            tag = canonical(value[1:])
            if tag not in TAG_CACHE:
                TAG_CACHE[tag] = tag_members(tag, tag_files, item_ids)
            members = TAG_CACHE[tag]
            return None if members else f"missing or empty item tag #{tag}"
        item = canonical(value)
        return None if item in item_ids else f"unknown item {item}"
    if isinstance(value, list):
        errors = [ingredient_error(v, item_ids, tag_files) for v in value]
        return None if any(e is None for e in errors) else (errors[0] if errors else "empty ingredient list")
    # At this Horizon pin ingredient inputs are a string, list, or supported
    # NeoForge object shape. Vanilla 1.21-style {item/tag: ...} is not read.
    if isinstance(value, dict):
        if value.get("type") in MOD_KINDS:
            return None
        if "item" in value or "tag" in value:
            return "legacy {item/tag: ...} ingredient object"
        kind = value.get("type", value.get("neoforge:ingredient_type"))
        if kind in ("neoforge:compound", "neoforge:intersection"):
            children = value.get("children", value.get("ingredients"))
            return ingredient_error(children, item_ids, tag_files)
        if kind == "neoforge:difference":
            for key in ("base", "subtracted"):
                error = ingredient_error(value.get(key), item_ids, tag_files)
                if error:
                    return f"{key}: {error}"
            return None
        if kind == "neoforge:custom_display":
            return ingredient_error(value.get("base"), item_ids, tag_files)
        if "items" in value:
            return ingredient_error(value["items"], item_ids, tag_files)
        if "children" in value:
            return ingredient_error(value["children"], item_ids, tag_files)
    return "ingredient has an unsupported or missing shape"


def condition_passes(condition, loaded_mod_ids):
    if not isinstance(condition, dict):
        return None
    kind = condition.get("type")
    if kind == "neoforge:true":
        return True
    if kind == "neoforge:false":
        return False
    if kind == "neoforge:mod_loaded":
        modid = condition.get("modid")
        return modid in loaded_mod_ids if isinstance(modid, str) else None
    if kind == "neoforge:not":
        result = condition_passes(condition.get("value"), loaded_mod_ids)
        return None if result is None else not result
    if kind in ("neoforge:and", "neoforge:or"):
        values = condition.get("values")
        if not isinstance(values, list):
            return None
        outcomes = [condition_passes(value, loaded_mod_ids) for value in values]
        if kind == "neoforge:and":
            if False in outcomes:
                return False
            return True if all(value is True for value in outcomes) else None
        if True in outcomes:
            return True
        return False if all(value is False for value in outcomes) else None
    return None


def index_filters(filters):
    """Removal rows once as sets and prefixes: (exact ids, id prefixes, exact types, type prefixes)."""
    exact = {"id": set(), "type": set()}
    prefix = {"id": set(), "type": set()}
    for _, data in filters:
        rows = data.get("filters", []) if isinstance(data, dict) else []
        for row in rows if isinstance(rows, list) else []:
            if not isinstance(row, dict) or row.get("remove") is not True:
                continue
            pattern = row.get("id") or row.get("type")
            if not isinstance(pattern, str):
                continue
            kind = "id" if "id" in row else "type"
            exact[kind].add(pattern)
            if pattern.endswith("*"):
                prefix[kind].add(pattern[:-1])
    return exact, {kind: tuple(values) for kind, values in prefix.items()}


def active_recipe(rid, recipe, index, loaded_mod_ids):
    exact, prefix = index
    kind = str(recipe.get("type", "")) if isinstance(recipe, dict) else ""
    for name, target in (("id", rid), ("type", kind)):
        if target in exact[name] or target.startswith(prefix[name]):
            return False
    conditions = recipe.get("neoforge:conditions", []) if isinstance(recipe, dict) else []
    if isinstance(conditions, list) and any(condition_passes(c, loaded_mod_ids) is False for c in conditions):
        return False
    return True


def inspect_recipe(rid, recipe, item_ids, tag_files):
    if not isinstance(recipe, dict):
        return ["recipe is not an object"]
    kind = recipe.get("type")
    if kind not in VANILLA_TYPES:
        return []
    problems = []

    def ing(path, value):
        error = ingredient_error(value, item_ids, tag_files)
        if error:
            problems.append(f"{path}: {error}")

    def result(value):
        if isinstance(value, str):
            item = canonical(value)
        elif isinstance(value, dict) and isinstance(value.get("id"), str):
            item = canonical(value["id"])
            count = value.get("count", 1)
            if not isinstance(count, int) or not 1 <= count <= 99:
                problems.append("result.count is outside 1..99")
        else:
            problems.append("result is not an item id or {id: ...}")
            return
        # Template::parse retains an identifier without resolving it against
        # the item registry. The engine can therefore load a recipe whose
        # result item is absent; do not label that as a parse refusal here.

    if kind == "minecraft:crafting_shaped":
        pattern, key = recipe.get("pattern"), recipe.get("key")
        if not isinstance(pattern, list) or not pattern or len(pattern) > 3 or not all(isinstance(x, str) for x in pattern):
            problems.append("pattern must have 1..3 string rows")
        elif len({len(row) for row in pattern}) != 1 or len(pattern[0]) > 3 or not pattern[0]:
            problems.append("pattern rows must have equal width 1..3")
        if not isinstance(key, dict):
            problems.append("key is missing or not an object")
        else:
            used = set("".join(pattern)) - {" "} if isinstance(pattern, list) and all(isinstance(x, str) for x in pattern) else set()
            for symbol in sorted(used):
                if symbol not in key:
                    problems.append(f"key has no ingredient for {symbol!r}")
                else:
                    ing(f"key[{symbol!r}]", key[symbol])
        result(recipe.get("result"))
    elif kind == "minecraft:crafting_shapeless":
        inputs = recipe.get("ingredients")
        if not isinstance(inputs, list) or not inputs:
            problems.append("ingredients must be a non-empty list")
        else:
            for i, value in enumerate(inputs):
                ing(f"ingredients[{i}]", value)
        result(recipe.get("result"))
    elif kind in {"minecraft:smelting", "minecraft:blasting", "minecraft:smoking", "minecraft:campfire_cooking"}:
        ing("ingredient", recipe.get("ingredient"))
        result(recipe.get("result"))
    elif kind == "minecraft:stonecutting":
        ing("ingredient", recipe.get("ingredient"))
        result(recipe.get("result"))
    elif kind == "minecraft:smithing_transform":
        for key in ("template", "base", "addition"):
            if key in recipe:
                ing(key, recipe[key])
        if "base" not in recipe:
            problems.append("base is missing")
        result(recipe.get("result"))
    elif kind == "minecraft:smithing_trim":
        for key in ("template", "base", "addition"):
            ing(key, recipe.get(key))
        if "pattern" not in recipe:
            problems.append("pattern is missing")
        result(recipe.get("result"))
    return problems


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--instance", type=Path, default=INSTANCE)
    parser.add_argument("--custom", action="store_true", help="also list the mods' own recipe types")
    args = parser.parse_args()
    packages = list(read_packages(args.instance))
    item_ids, tag_files, recipes, filters, custom_types, bad_json, loaded_mod_ids = collect(packages)
    index = index_filters(filters)
    faults = 0
    for source, name, error in bad_json:
        print(f"BAD-JSON {source}:{name}: {error}")
        faults += 1
    for rid in sorted(recipes):
        source, recipe = recipes[rid]
        if not active_recipe(rid, recipe, index, loaded_mod_ids):
            continue
        issues = inspect_recipe(rid, recipe, item_ids, tag_files)
        if issues:
            faults += 1
            print(f"REFUSED {rid} [{source}]")
            for issue in issues:
                print(f"  - {issue}")
    for kind, ids in sorted(custom_types.items()) if args.custom else ():
        print(f"CUSTOM-READER {kind}: {len(ids)} recipe(s); validate against owning Rust reader")
    print(f"SUMMARY packages={len(packages)} recipes={len(recipes)} vanilla_refused={faults} items={len(item_ids)} tags={len(tag_files)}")
    return 1 if faults else 0


if __name__ == "__main__":
    raise SystemExit(main())
