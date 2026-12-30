#!/usr/bin/env python3
"""Compare Mekanism enrichment outputs in the Java final dump with Horizon data.

The Java oracle writes one or more ``recipes_N.json`` files.  The Horizon side
may be a directory containing ``.hmod`` packages and/or the loose jar archives
made by ``scripts/server/slim.py``.  This tool only reports differences.  It
does not rewrite a recipe or a package.

Only recipes whose type is exactly ``mekanism:enriching`` are selected.  An
item output is represented by its item id and count.  A different shape is
kept in the ``unsupported`` section so it cannot be mistaken for a mismatch.
"""

from __future__ import annotations

import argparse
import glob
import json
import re
import sys
import zipfile
from pathlib import Path
from typing import Any, Iterable


ENRICHING = "mekanism:enriching"
RECIPE_MEMBER = re.compile(r"^data/([^/]+)/recipe/(.+)\.json$")
RECIPE_EXPORT = re.compile(r"^recipes_\d+\.json$")
ID = re.compile(r"^[a-z0-9_.-]+:[a-z0-9_./-]+$")


def _as_paths(value: str | Path, *, exported: bool = False) -> list[Path]:
    """Expand a file, directory, or glob into sorted paths."""

    text = str(value)
    candidates: list[Path] = []
    for part in text.split(","):
        p = Path(part).expanduser()
        if p.is_dir():
            pattern = "recipes_*.json" if exported else "*"
            candidates.extend(x for x in p.rglob(pattern) if x.is_file())
        elif p.is_file():
            candidates.append(p)
        else:
            candidates.extend(Path(x) for x in glob.glob(part, recursive=True) if Path(x).is_file())
    out = sorted(set(candidates), key=lambda p: str(p))
    if exported:
        # A directory is expected to contain only the numbered oracle files.
        # An explicitly named file is accepted even when it has another name,
        # which is useful for a small fixture or a saved oracle shard.
        explicit = [Path(x).expanduser() for x in text.split(",") if Path(x).expanduser().is_file()]
        if not explicit:
            out = [p for p in out if RECIPE_EXPORT.fullmatch(p.name)]
    return out


def _output_stack(recipe: Any) -> tuple[dict[str, Any] | None, str | None]:
    """Read the one item output used by Mekanism enriching recipes.

    The final codec and Horizon data both use ``output`` with an ``id`` and
    optional ``count``.  ``result`` and ``item`` spellings are accepted because
    they are harmless data-only variants.  Lists, chemical outputs, malformed
    ids, and non-integral counts are deliberately reported as unsupported.
    """

    if not isinstance(recipe, dict):
        return None, "recipe is not an object"
    key = next((k for k in ("output", "result", "main_output", "item_output") if k in recipe), None)
    if key is None:
        return None, "missing item output field"
    value = recipe[key]
    if not isinstance(value, dict):
        return None, f"{key} is not an item stack object"
    item_id = value.get("id", value.get("item"))
    if not isinstance(item_id, str) or not ID.fullmatch(item_id):
        return None, f"{key} has no valid item id"
    count = value.get("count", 1)
    if isinstance(count, bool) or not isinstance(count, int) or count < 1:
        return None, f"{key} has unsupported count {count!r}"
    stack: dict[str, Any] = {"id": item_id, "count": count}
    # Components are part of an item stack's identity.  Keep them when they
    # are present, while leaving other recipe-level fields out of this check.
    if "components" in value:
        if not isinstance(value["components"], dict):
            return None, f"{key} has unsupported components"
        stack["components"] = value["components"]
    return stack, None


def _recipe_type(recipe: Any) -> str | None:
    if not isinstance(recipe, dict):
        return None
    value = recipe.get("type")
    return value if isinstance(value, str) else None


def _record_unsupported(bucket: dict[str, list[dict[str, Any]]], side: str, rid: str | None, source: str, reason: str) -> None:
    bucket[side].append({"id": rid, "source": source, "reason": reason})


def _load_exported(paths: Iterable[Path]) -> tuple[dict[str, dict[str, Any]], dict[str, list[dict[str, Any]]]]:
    recipes: dict[str, dict[str, Any]] = {}
    unsupported: dict[str, list[dict[str, Any]]] = {"exported": []}
    for path in paths:
        source = str(path)
        try:
            document = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            _record_unsupported(unsupported, "exported", None, source, f"cannot read JSON: {exc}")
            continue
        if not isinstance(document, dict):
            _record_unsupported(unsupported, "exported", None, source, "recipe shard is not an object")
            continue
        for rid, recipe in document.items():
            if not isinstance(rid, str) or not ID.fullmatch(rid):
                _record_unsupported(unsupported, "exported", rid if isinstance(rid, str) else None, source, "invalid recipe id")
                continue
            if _recipe_type(recipe) != ENRICHING:
                continue
            output, reason = _output_stack(recipe)
            if output is None:
                _record_unsupported(unsupported, "exported", rid, source, reason or "unsupported output")
                continue
            _merge_recipe(recipes, unsupported["exported"], rid, output, source)
    return recipes, unsupported


def _archive_paths(paths: Iterable[str | Path]) -> list[Path]:
    found: set[Path] = set()
    for value in paths:
        for path in _as_paths(value):
            if path.is_file() and path.suffix.lower() in {".hmod", ".jar", ".zip"}:
                found.add(path)
            elif path.is_dir():
                found.update(x for x in path.rglob("*") if x.is_file() and x.suffix.lower() in {".hmod", ".jar", ".zip"})
    return sorted(found, key=lambda p: str(p))


def _load_horizon(paths: Iterable[str | Path]) -> tuple[dict[str, dict[str, Any]], dict[str, list[dict[str, Any]]]]:
    recipes: dict[str, dict[str, Any]] = {}
    unsupported: dict[str, list[dict[str, Any]]] = {"horizon": []}
    for archive in _archive_paths(paths):
        try:
            z = zipfile.ZipFile(archive)
        except (OSError, zipfile.BadZipFile) as exc:
            _record_unsupported(unsupported, "horizon", None, str(archive), f"cannot read archive: {exc}")
            continue
        with z:
            for member in sorted(z.namelist()):
                match = RECIPE_MEMBER.fullmatch(member)
                if not match:
                    continue
                rid = f"{match.group(1)}:{match.group(2)}"
                source = f"{archive}!{member}"
                try:
                    recipe = json.loads(z.read(member))
                except (UnicodeError, json.JSONDecodeError) as exc:
                    _record_unsupported(unsupported, "horizon", rid, source, f"cannot read JSON: {exc}")
                    continue
                if _recipe_type(recipe) != ENRICHING:
                    continue
                output, reason = _output_stack(recipe)
                if output is None:
                    _record_unsupported(unsupported, "horizon", rid, source, reason or "unsupported output")
                    continue
                _merge_recipe(recipes, unsupported["horizon"], rid, output, source)
    return recipes, unsupported


def _merge_recipe(recipes: dict[str, dict[str, Any]], unsupported: list[dict[str, Any]], rid: str, output: dict[str, Any], source: str) -> None:
    """Keep one output per id and flag conflicting archive copies."""

    old = recipes.get(rid)
    if old is None:
        recipes[rid] = {"output": output, "source": source}
        return
    if old["output"] == output:
        old.setdefault("sources", []).append(source)
        return
    unsupported.append({"id": rid, "source": source, "reason": "conflicting duplicate recipe id", "output": output, "other": old["output"]})
    # Remove the id from the comparable set.  A conflict must not be silently
    # selected by archive traversal order.
    recipes.pop(rid, None)


def compare(exported: str | Path | Iterable[str | Path], horizon: Iterable[str | Path] | str | Path) -> dict[str, Any]:
    """Return a structured report for exported recipes versus Horizon archives."""

    exported_values = [exported] if isinstance(exported, (str, Path)) else list(exported)
    horizon_values = [horizon] if isinstance(horizon, (str, Path)) else list(horizon)
    shards = [p for value in exported_values for p in _as_paths(value, exported=True)]
    archives = _archive_paths(horizon_values)
    if not shards or not archives:
        raise ValueError("Need both numbered recipe exports and Horizon archives")
    java, bad_java = _load_exported(shards)
    ours, bad_ours = _load_horizon(archives)
    # An unreadable or conflicting output is not evidence of a missing recipe.
    unknown_java = {r["id"] for r in bad_java["exported"]}
    unknown_ours = {r["id"] for r in bad_ours["horizon"]}
    for rid in unknown_java:
        java.pop(rid, None)
    for rid in unknown_ours:
        ours.pop(rid, None)
    java_ids, ours_ids = set(java), set(ours)
    both = java_ids & ours_ids
    mismatches = []
    matched = []
    for rid in sorted(both):
        expected, actual = java[rid], ours[rid]
        if expected["output"] == actual["output"]:
            matched.append(rid)
        else:
            mismatches.append({"id": rid, "expected": expected, "actual": actual})
    absent_java = sorted(java_ids - ours_ids - unknown_ours) if None not in unknown_ours else []
    absent_ours = sorted(ours_ids - java_ids - unknown_java) if None not in unknown_java else []
    unsupported_exported = _unique_unsupported(bad_java["exported"])
    unsupported_horizon = _unique_unsupported(bad_ours["horizon"])
    report: dict[str, Any] = {
        "counts": {
            "exported_enrichment": len(java),
            "horizon_enrichment": len(ours),
            "matched": len(matched),
            "mismatches": len(mismatches),
            "absent_in_horizon": len(absent_java),
            "absent_in_exported": len(absent_ours),
            "unsupported_exported": len(unsupported_exported),
            "unsupported_horizon": len(unsupported_horizon),
        },
        "matched": matched,
        "mismatches": mismatches,
        "absent_in_horizon": absent_java,
        "absent_in_exported": absent_ours,
        "unsupported": {"exported": unsupported_exported, "horizon": unsupported_horizon},
    }
    return report


def _unique_unsupported(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    seen: set[tuple[Any, ...]] = set()
    out = []
    for record in records:
        key = (record.get("id"), record.get("reason"), record.get("source"))
        if key not in seen:
            seen.add(key)
            out.append(record)
    return out


def format_report(report: dict[str, Any]) -> str:
    counts = report["counts"]
    lines = [
        "Mekanism enrichment comparison",
        "  " + ", ".join(f"{key}={value}" for key, value in counts.items()),
    ]
    for key, title in (("mismatches", "MISMATCH"), ("absent_in_horizon", "ABSENT IN HORIZON"), ("absent_in_exported", "ABSENT IN EXPORTED")):
        entries = report[key]
        if not entries:
            continue
        lines.append(title)
        for entry in entries:
            if isinstance(entry, str):
                lines.append(f"  {entry}")
            else:
                lines.append(f"  {entry['id']}: expected {entry['expected']['output']} got {entry['actual']['output']}")
    for side, title in (("exported", "UNSUPPORTED EXPORTED"), ("horizon", "UNSUPPORTED HORIZON")):
        entries = report["unsupported"][side]
        if not entries:
            continue
        lines.append(title)
        lines.extend(f"  {entry.get('id') or '<unknown>'}: {entry['reason']} ({entry['source']})" for entry in entries)
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("exported", help="directory or file containing recipes_N.json")
    parser.add_argument("horizon", nargs="+", help="Horizon package/archive directory or file")
    parser.add_argument("--json", dest="json_path", help="also write the structured report here")
    args = parser.parse_args(argv)
    try:
        report = compare(args.exported, args.horizon)
    except ValueError as exc:
        parser.error(str(exc))
    print(format_report(report))
    if args.json_path:
        Path(args.json_path).write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return 1 if report["counts"]["mismatches"] or report["counts"]["absent_in_horizon"] or report["counts"]["unsupported_horizon"] or report["counts"]["unsupported_exported"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
