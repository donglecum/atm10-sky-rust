import json
import tempfile
import unittest
import zipfile
from pathlib import Path

from scripts.pack.compare_enrichment import compare, format_report


def write_archive(path: Path, recipes: dict[str, object]) -> None:
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
        for rid, recipe in recipes.items():
            namespace, recipe_path = rid.split(":", 1)
            member = f"data/{namespace}/recipe/{recipe_path}.json"
            archive.writestr(member, json.dumps(recipe))


class CompareEnrichmentTests(unittest.TestCase):
    def test_matches_by_exact_id_and_reports_mismatch_and_absent(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            exported = root / "final"
            exported.mkdir()
            (exported / "recipes_0.json").write_text(
                json.dumps(
                    {
                        "mekanism:match": {
                            "type": "mekanism:enriching",
                            "output": {"id": "alltheores:aluminum_dust", "count": 2},
                        },
                        "mekanism:mismatch": {
                            "type": "mekanism:enriching",
                            "output": {"id": "alltheores:aluminum_dust", "count": 2},
                        },
                        "mekanism:unsupported": {
                            "type": "mekanism:enriching",
                            "output": [{"id": "alltheores:aluminum_dust", "count": 2}],
                        },
                        "mekanism:ignored": {
                            "type": "mekanism:crushing",
                            "output": {"id": "xycraft_machines:aluminum_dust", "count": 2},
                        },
                    }
                ),
                encoding="utf-8",
            )
            package = root / "package.hmod"
            write_archive(
                package,
                {
                    "mekanism:match": {
                        "type": "mekanism:enriching",
                        "output": {"id": "alltheores:aluminum_dust", "count": 2},
                    },
                    "mekanism:mismatch": {
                        "type": "mekanism:enriching",
                        "output": {"id": "xycraft_machines:aluminum_dust", "count": 2},
                    },
                    "mekanism:horizon_only": {
                        "type": "mekanism:enriching",
                        "output": {"id": "alltheores:tin_dust", "count": 2},
                    },
                    "mekanism:unsupported": {
                        "type": "mekanism:enriching",
                        "output": {"chemical": "mekanism:oxygen"},
                    },
                },
            )
            report = compare(exported, package)

        self.assertEqual(
            report["counts"],
            {
                "exported_enrichment": 2,
                "horizon_enrichment": 3,
                "matched": 1,
                "mismatches": 1,
                "absent_in_horizon": 0,
                "absent_in_exported": 1,
                "unsupported_exported": 1,
                "unsupported_horizon": 1,
            },
        )
        self.assertEqual(report["mismatches"][0]["id"], "mekanism:mismatch")
        self.assertEqual(report["mismatches"][0]["expected"]["output"]["id"], "alltheores:aluminum_dust")
        self.assertEqual(report["mismatches"][0]["actual"]["output"]["id"], "xycraft_machines:aluminum_dust")
        self.assertEqual(report["absent_in_exported"], ["mekanism:horizon_only"])
        self.assertEqual(report["unsupported"]["exported"][0]["id"], "mekanism:unsupported")
        self.assertIn("mekanism:mismatch", format_report(report))

    def test_reads_jar_archives_and_deduplicates_identical_recipe_ids(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            exported = root / "recipes_0.json"
            exported.write_text(
                json.dumps(
                    {
                        "xycraft_machines:compat/mek/processing/aluminum/dust/from_ore": {
                            "type": "mekanism:enriching",
                            "output": {"id": "alltheores:aluminum_dust", "count": 2},
                        }
                    }
                ),
                encoding="utf-8",
            )
            jars = root / "jars"
            jars.mkdir()
            recipe = {
                "type": "mekanism:enriching",
                "output": {"item": "alltheores:aluminum_dust", "count": 2},
            }
            write_archive(jars / "one.jar", {"xycraft_machines:compat/mek/processing/aluminum/dust/from_ore": recipe})
            write_archive(jars / "two.jar", {"xycraft_machines:compat/mek/processing/aluminum/dust/from_ore": recipe})
            report = compare(exported, jars)

        self.assertEqual(report["counts"]["matched"], 1)
        self.assertEqual(report["counts"]["mismatches"], 0)
        self.assertEqual(report["counts"]["unsupported_horizon"], 0)

    def test_conflicting_third_copy_cannot_restore_a_match(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            with self.assertRaises(ValueError):
                compare(root, root)
            rid = "test:dust"
            recipe = {"type": "mekanism:enriching", "output": {"id": "test:dust"}}
            (root / "recipes_0.json").write_text(json.dumps({rid: recipe}))
            for i, item in enumerate(("test:dust", "test:other", "test:dust")):
                write_archive(root / f"{i}.jar", {rid: {**recipe, "output": {"id": item}}})
            result = compare(root, root)
            self.assertEqual(result["matched"], [])
            self.assertEqual(result["absent_in_horizon"], [])
            self.assertEqual(result["counts"]["unsupported_horizon"], 1)

    def test_bad_exported_shard_is_unsupported_and_does_not_become_absent(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            exported = root / "recipes_0.json"
            exported.write_text("[not a recipe map]", encoding="utf-8")
            package = root / "empty.hmod"
            write_archive(package, {})
            report = compare(exported, package)

        self.assertEqual(report["counts"]["unsupported_exported"], 1)
        self.assertEqual(report["counts"]["absent_in_horizon"], 0)


if __name__ == "__main__":
    unittest.main()
