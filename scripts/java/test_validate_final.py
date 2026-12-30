#!/usr/bin/env python3
"""Disposable tests for validate_final.py."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

if __package__:
    from .validate_final import CHUNK_SIZE, validate_export
else:
    from validate_final import CHUNK_SIZE, validate_export


def _write_json(path: Path, value: object) -> None:
    path.write_text(json.dumps(value), encoding="utf-8")


def _fixture(*, recipes: int = 2, loot: int = 1, bad_recipes: int = 0, bad_loot: int = 0) -> tuple[Path, Path]:
    root = Path(tempfile.mkdtemp(prefix="validate-final-"))
    final = root / "kubejs" / "final"
    logs = root / "logs" / "kubejs"
    final.mkdir(parents=True)
    logs.mkdir(parents=True)
    for kind, count, bad_count in (("recipes", recipes, bad_recipes), ("loot", loot, bad_loot)):
        entries = {f"test:{kind}_{i}": {"type": "test:value"} for i in range(count)}
        for start in range(0, count, CHUNK_SIZE):
            _write_json(final / f"{kind}_{start // CHUNK_SIZE}.json", dict(list(entries.items())[start : start + CHUNK_SIZE]))
        if not count:
            _write_json(final / f"{kind}_0.json", {})
        _write_json(final / f"{kind}_bad.json", {f"test:{kind}_bad_{i}": "codec failed" for i in range(bad_count)})
    _write_json(
        final / "tags.json",
        {
            "item": {"test:items": ["test:item"]},
            "block": {"test:blocks": []},
            "fluid": {"test:fluids": ["test:fluid"]},
            "entity_type": {"test:entities": ["test:entity"]},
        },
    )
    (logs / "server.log").write_text(
        f"FINAL recipes {recipes + bad_recipes} read, {bad_recipes} not writable\n"
        f"FINAL loot {loot + bad_loot} read, {bad_loot} not writable\n"
        "FINAL tags item 1\nFINAL tags block 1\nFINAL tags fluid 1\nFINAL tags entity_type 1\n"
        "FINAL done\n",
        encoding="utf-8",
    )
    return root, logs / "server.log"


class ValidateFinalTests(unittest.TestCase):
    def test_valid_small_export(self) -> None:
        root, _ = _fixture(bad_recipes=1, bad_loot=1)
        result = validate_export(root)
        self.assertTrue(result.ok, result.errors)

    def test_valid_exact_multiple_allows_empty_tail(self) -> None:
        root, _ = _fixture(recipes=CHUNK_SIZE, loot=CHUNK_SIZE)
        final = root / "kubejs" / "final"
        _write_json(final / "recipes_1.json", {})
        _write_json(final / "loot_1.json", {})
        result = validate_export(root)
        self.assertTrue(result.ok, result.errors)
        self.assertEqual(json.loads((final / "recipes_1.json").read_text()), {})

    def test_failure_marker_and_missing_done_fail(self) -> None:
        root, log = _fixture()
        log.write_text(log.read_text() + "FINAL failed boom\n", encoding="utf-8")
        result = validate_export(root)
        self.assertFalse(result.ok)
        self.assertTrue(any("FINAL failed" in error for error in result.errors))

    def test_counts_must_match_chunks_and_bad_entries(self) -> None:
        root, log = _fixture(bad_recipes=1)
        log.write_text(log.read_text().replace("FINAL recipes 3 read, 1", "FINAL recipes 99 read, 1"), encoding="utf-8")
        result = validate_export(root)
        self.assertFalse(result.ok)
        self.assertTrue(any("log reports 99" in error for error in result.errors))

    def test_non_multiple_empty_tail_is_rejected(self) -> None:
        root, _ = _fixture(recipes=2)
        _write_json(root / "kubejs" / "final" / "recipes_1.json", {})
        result = validate_export(root)
        self.assertFalse(result.ok)
        self.assertTrue(any("multiple of" in error for error in result.errors))

    def test_duplicate_ids_are_rejected(self) -> None:
        root, _ = _fixture()
        _write_json(root / "kubejs" / "final" / "recipes_1.json", {"test:recipes_0": {"type": "duplicate"}})
        result = validate_export(root)
        self.assertFalse(result.ok)
        self.assertTrue(any("duplicate recipes id" in error for error in result.errors))

    def test_duplicate_json_key_is_rejected(self) -> None:
        root, _ = _fixture()
        (root / "kubejs" / "final" / "recipes_0.json").write_text(
            '{"test:recipes_0":{"type":"a"},"test:recipes_0":{"type":"b"}}', encoding="utf-8"
        )
        result = validate_export(root)
        self.assertFalse(result.ok)
        self.assertTrue(any("duplicate JSON key" in error for error in result.errors))

    def test_malformed_json_and_bad_shape_are_rejected(self) -> None:
        root, _ = _fixture()
        (root / "kubejs" / "final" / "loot_0.json").write_text("{", encoding="utf-8")
        _write_json(root / "kubejs" / "final" / "recipes_bad.json", {"test:bad": {"not": "a string"}})
        result = validate_export(root)
        self.assertFalse(result.ok)
        self.assertTrue(any("invalid loot_0.json" in error for error in result.errors))
        self.assertTrue(any("must be a string error" in error for error in result.errors))

    def test_tags_require_lists_and_reject_duplicate_members(self) -> None:
        root, _ = _fixture()
        tags = json.loads((root / "kubejs" / "final" / "tags.json").read_text())
        tags["item"]["test:items"] = ["test:item", "test:item", {}]
        tags["block"]["test:blocks"] = "not a list"
        _write_json(root / "kubejs" / "final" / "tags.json", tags)
        result = validate_export(root)
        self.assertFalse(result.ok)
        self.assertTrue(any("malformed member" in error for error in result.errors))
        self.assertTrue(any("duplicate member" in error for error in result.errors))
        self.assertTrue(any("must contain a list" in error for error in result.errors))

    def test_missing_log_is_rejected(self) -> None:
        root, log = _fixture()
        log.unlink()
        result = validate_export(root)
        self.assertFalse(result.ok)
        self.assertTrue(any("cannot find exporter log" in error for error in result.errors))


if __name__ == "__main__":
    unittest.main()
