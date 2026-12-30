#!/usr/bin/env python3
"""Validate the black-box export written by ``scripts/java/zz_final.js``.

The exporter writes two sets of numbered object chunks (``recipes_N.json`` and
``loot_N.json``), one ``*_bad.json`` object per set, and a ``tags.json`` object.
The game log is part of the export contract because it records the number of
registry entries seen and whether the exporter completed.  This module checks
both the files and that contract without importing or starting a game.

Usage::

    python3 scripts/java/validate_final.py INSTANCE_OR_FINAL_DIR [--log LOG]

``INSTANCE_OR_FINAL_DIR`` may be the instance directory or the directory that
contains ``recipes_0.json``.  The log is discovered in the usual instance
locations when ``--log`` is omitted.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable


CHUNK_SIZE = 5000
KINDS = ("recipes", "loot")
TAG_KINDS = ("item", "block", "fluid", "entity_type")
_CHUNK_RE = re.compile(r"^(recipes|loot)_(\d+)\.json$")
_FINAL_READ_RE = re.compile(
    r"\bFINAL\s+(recipes|loot)\s+(\d+)\s+read,\s+(\d+)\s+not\s+writable\b",
    re.IGNORECASE,
)
_FINAL_TAG_RE = re.compile(r"\bFINAL\s+tags\s+(item|block|fluid|entity_type)\s+(\d+)\b", re.IGNORECASE)


class DuplicateKey(ValueError):
    """Raised when a JSON object contains a duplicate key."""

    def __init__(self, key: str):
        super().__init__(f"duplicate JSON key {key!r}")
        self.key = key


def _object_pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for key, value in pairs:
        if key in out:
            raise DuplicateKey(key)
        out[key] = value
    return out


def _read_json(path: Path) -> Any:
    """Read JSON while retaining duplicate-key errors instead of overwriting."""

    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle, object_pairs_hook=_object_pairs)


@dataclass
class Validation:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    summary: dict[str, Any] = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        return not self.errors

    def error(self, message: str) -> None:
        self.errors.append(message)


@dataclass
class LogInfo:
    reads: dict[str, tuple[int, int]] = field(default_factory=dict)
    tags: dict[str, int] = field(default_factory=dict)
    done: bool = False
    failed: list[str] = field(default_factory=list)


def _find_final_dir(path: Path) -> Path | None:
    """Resolve either an instance directory or an already extracted final dir."""

    candidates = [path, path / "kubejs" / "final"]
    for candidate in candidates:
        if candidate.is_dir() and (
            (candidate / "tags.json").exists()
            or any(candidate.glob("recipes_*.json"))
            or any(candidate.glob("loot_*.json"))
        ):
            return candidate
    return None


def _find_log(instance_or_final: Path, final_dir: Path | None) -> Path | None:
    candidates = [
        instance_or_final / "logs" / "latest.log",
        instance_or_final / "logs" / "kubejs" / "server.log",
        instance_or_final / "latest.log",
        instance_or_final / "server.log",
    ]
    if final_dir is not None:
        candidates.extend(
            [
                final_dir.parent.parent / "logs" / "latest.log",
                final_dir.parent.parent / "logs" / "kubejs" / "server.log",
            ]
        )
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    return None


def _parse_log(path: Path, result: Validation) -> LogInfo:
    info = LogInfo()
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError as exc:
        result.error(f"cannot read log {path}: {exc}")
        return info

    info.done = bool(re.search(r"\bFINAL\s+done\b", text, re.IGNORECASE))
    info.failed = re.findall(r"[^\n]*\bFINAL\s+failed\b[^\n]*", text, re.IGNORECASE)
    for match in _FINAL_READ_RE.finditer(text):
        kind = match.group(1).lower()
        value = (int(match.group(2)), int(match.group(3)))
        if kind in info.reads and info.reads[kind] != value:
            result.error(f"log has conflicting FINAL {kind} counts")
        info.reads[kind] = value
    for match in _FINAL_TAG_RE.finditer(text):
        kind = match.group(1).lower()
        value = int(match.group(2))
        if kind in info.tags and info.tags[kind] != value:
            result.error(f"log has conflicting FINAL tags {kind} counts")
        info.tags[kind] = value
    if info.failed:
        result.error(f"log contains FINAL failed marker in {path}")
    if not info.done:
        result.error(f"log has no FINAL done marker: {path}")
    for kind in KINDS:
        if kind not in info.reads:
            result.error(f"log has no FINAL {kind} read count")
    for kind in TAG_KINDS:
        if kind not in info.tags:
            result.error(f"log has no FINAL tags {kind} count")
    return info


def _chunk_files(final_dir: Path, kind: str) -> list[tuple[int, Path]]:
    found: list[tuple[int, Path]] = []
    for path in final_dir.iterdir():
        match = _CHUNK_RE.fullmatch(path.name)
        if match and match.group(1) == kind:
            found.append((int(match.group(2)), path))
    return sorted(found)


def _validate_chunks(final_dir: Path, kind: str, result: Validation) -> tuple[set[str], int]:
    chunks = _chunk_files(final_dir, kind)
    good_ids: set[str] = set()
    total = 0
    if not chunks:
        result.error(f"missing {kind}_N.json chunks in {final_dir}")
        return good_ids, total
    expected_indices = list(range(chunks[-1][0] + 1))
    actual_indices = [index for index, _ in chunks]
    if actual_indices != expected_indices:
        result.error(f"{kind} chunk indices are not contiguous: {actual_indices}")

    counts: list[int] = []
    for index, path in chunks:
        try:
            data = _read_json(path)
        except (OSError, json.JSONDecodeError, DuplicateKey) as exc:
            result.error(f"invalid {path.name}: {exc}")
            counts.append(0)
            continue
        if not isinstance(data, dict):
            result.error(f"{path.name} must contain a JSON object")
            counts.append(0)
            continue
        counts.append(len(data))
        for entry_id, value in data.items():
            if not entry_id:
                result.error(f"{path.name} contains an empty entry id")
            if entry_id in good_ids:
                result.error(f"duplicate {kind} id across chunks: {entry_id}")
            good_ids.add(entry_id)
            if not isinstance(value, dict):
                result.error(f"{path.name} entry {entry_id!r} must be a JSON object")
        total += len(data)

    # finalWrite flushes every full chunk and then writes one extra empty chunk
    # when the successful count is an exact multiple of CHUNK_SIZE.  That empty
    # tail is valid.  An empty chunk anywhere else is not.
    empty_indices = [index for (index, _), count in zip(chunks, counts) if count == 0]
    if empty_indices:
        if empty_indices != [chunks[-1][0]]:
            result.error(f"empty {kind} chunk is not the final chunk: {empty_indices}")
        elif total % CHUNK_SIZE != 0:
            result.error(f"empty final {kind} chunk requires a multiple of {CHUNK_SIZE} entries")
        elif total and counts[-2] != CHUNK_SIZE:
            result.error(f"empty final {kind} chunk follows a non-full chunk")
        elif not total and len(chunks) != 1:
            result.error(f"zero-entry {kind} export must contain only chunk 0")
    for count, (index, path) in zip(counts[:-1], chunks[:-1]):
        if count != CHUNK_SIZE:
            result.error(f"{path.name} has {count} entries, expected {CHUNK_SIZE}")
    if counts[-1] > CHUNK_SIZE:
        result.error(f"{kind}_{chunks[-1][0]}.json has more than {CHUNK_SIZE} entries")
    return good_ids, total


def _validate_bad(final_dir: Path, kind: str, result: Validation) -> tuple[set[str], int]:
    path = final_dir / f"{kind}_bad.json"
    if not path.is_file():
        result.error(f"missing {path.name}")
        return set(), 0
    try:
        data = _read_json(path)
    except (OSError, json.JSONDecodeError, DuplicateKey) as exc:
        result.error(f"invalid {path.name}: {exc}")
        return set(), 0
    if not isinstance(data, dict):
        result.error(f"{path.name} must contain a JSON object")
        return set(), 0
    bad_ids = set(data)
    for entry_id, message in data.items():
        if not entry_id:
            result.error(f"{path.name} contains an empty entry id")
        if not isinstance(message, str):
            result.error(f"{path.name} entry {entry_id!r} must be a string error")
    return bad_ids, len(data)


def _validate_tags(final_dir: Path, log: LogInfo, result: Validation) -> int:
    path = final_dir / "tags.json"
    if not path.is_file():
        result.error(f"missing {path.name}")
        return 0
    try:
        data = _read_json(path)
    except (OSError, json.JSONDecodeError, DuplicateKey) as exc:
        result.error(f"invalid {path.name}: {exc}")
        return 0
    if not isinstance(data, dict):
        result.error("tags.json must contain an object by registry kind")
        return 0
    total = 0
    for kind in TAG_KINDS:
        registry = data.get(kind)
        if registry is None:
            result.error(f"tags.json is missing registry kind {kind}")
            continue
        if not isinstance(registry, dict):
            result.error(f"tags.json {kind} must contain an object of tags")
            continue
        total += len(registry)
        if kind in log.tags and log.tags[kind] != len(registry):
            result.error(
                f"tags.json {kind} has {len(registry)} tags, log reports {log.tags[kind]}"
            )
        for tag_id, members in registry.items():
            if not tag_id:
                result.error(f"tags.json {kind} contains an empty tag id")
            if not isinstance(members, list):
                result.error(f"tags.json {kind} tag {tag_id!r} must contain a list")
                continue
            seen: set[str] = set()
            for member in members:
                if not isinstance(member, str) or not member:
                    result.error(f"tags.json {kind} tag {tag_id!r} has a malformed member")
                    continue
                elif member in seen:
                    result.error(f"duplicate member {member!r} in {kind} tag {tag_id}")
                seen.add(member)
    return total


def validate_export(path: str | Path, log_path: str | Path | None = None) -> Validation:
    """Validate an export directory and return a structured result.

    ``path`` is either the instance directory or its ``kubejs/final``
    directory.  A log is required so that a set of stale files cannot be
    mistaken for a completed export.  Pass ``log_path`` to select it
    explicitly, otherwise the usual instance log locations are searched.
    """

    source = Path(path)
    result = Validation()
    final_dir = _find_final_dir(source)
    if final_dir is None:
        result.error(f"cannot find export files below {source}")
        return result
    log = Path(log_path) if log_path is not None else _find_log(source, final_dir)
    if log is None:
        result.error(f"cannot find exporter log below {source}; pass --log")
        log_info = LogInfo()
    else:
        log_info = _parse_log(log, result)

    for kind in KINDS:
        good_ids, good_count = _validate_chunks(final_dir, kind, result)
        bad_ids, bad_count = _validate_bad(final_dir, kind, result)
        overlap = good_ids & bad_ids
        if overlap:
            result.error(f"{kind} ids appear in both good and bad data: {sorted(overlap)[:3]}")
        if kind in log_info.reads:
            read_count, log_bad = log_info.reads[kind]
            if read_count != good_count + bad_count:
                result.error(
                    f"log reports {read_count} {kind} entries, files contain "
                    f"{good_count} good + {bad_count} bad"
                )
            if log_bad != bad_count:
                result.error(f"log reports {log_bad} bad {kind} entries, file has {bad_count}")
        result.summary[kind] = {"read": len(good_ids) + len(bad_ids), "good": good_count, "bad": bad_count}
    result.summary["tags"] = _validate_tags(final_dir, log_info, result)
    result.summary["directory"] = str(final_dir)
    return result


def _main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path, help="instance directory or kubejs/final directory")
    parser.add_argument("--log", type=Path, help="exporter log file, when not in a standard instance location")
    args = parser.parse_args(argv)
    result = validate_export(args.path, args.log)
    if result.ok:
        print(json.dumps({"ok": True, **result.summary}, sort_keys=True))
        return 0
    for error in result.errors:
        print(f"ERROR: {error}", file=sys.stderr)
    if result.summary:
        print(json.dumps({"ok": False, **result.summary}, sort_keys=True))
    return 1


if __name__ == "__main__":
    raise SystemExit(_main())
