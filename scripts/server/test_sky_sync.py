#!/usr/bin/env python3
"""Focused disposable-fixture tests for scripts/server/sky_sync.py.

Never touches the live instances, pending packages, shared versions or work folders.
"""
from __future__ import annotations

import hashlib
import io
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile

HERE = pathlib.Path(__file__).resolve().parent
SCRIPT = HERE / "sky_sync.py"


def make_hmod(path: pathlib.Path, mod_id: str, files: dict[str, bytes] | None = None) -> bytes:
    path.parent.mkdir(parents=True, exist_ok=True)
    toml = f'id = "{mod_id}"\nname = "{mod_id}"\napi = "0.2"\nside = "both"\n\n[native]\ngame = "26.4.1"\nhorizon = "fe2aeab"\n'
    if mod_id not in ("ftbquests", "skyblockbuilder"):
        toml = toml.replace("\n[native]\ngame = \"26.4.1\"\nhorizon = \"fe2aeab\"\n", "\n")
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("horizon-mod.toml", toml)
        z.writestr(f"data/{mod_id}/horizon/item/probe.json", "{}")
        for name, data in (files or {}).items():
            z.writestr(name, data)
    raw = buf.getvalue()
    path.write_bytes(raw)
    return raw


def make_sky_package(path: pathlib.Path) -> bytes:
    manifest = (
        "chapter_groups.snbt\tchapter_groups.snbt\n"
        "data.snbt\tdata.snbt\n"
        "chapters/chapter_1_starting_out.snbt\tchapters/chapter_1_starting_out.snbt\n"
    )
    return make_hmod(
        path,
        "ftbquests",
        {
            "assets/ftbquests/quest_book/manifest.txt": manifest.encode(),
            "assets/ftbquests/quest_book/data.snbt": b"{ id: \"data\" }",
            "assets/ftbquests/quest_book/chapter_groups.snbt": b"{ }",
            "assets/ftbquests/quest_book/chapters/chapter_1_starting_out.snbt": b"{ id: \"7ADFD864139BF2F2\" }",
        },
    )


def make_skyblockbuilder_package(path: pathlib.Path) -> bytes:
    preset = {
        "dimensions": {
            "minecraft:overworld": {},
            "minecraft:the_nether": {},
            "minecraft:the_end": {},
        }
    }
    return make_hmod(
        path,
        "skyblockbuilder",
        {
            "data/minecraft/tags/worldgen/world_preset/normal.json": b'{"values": ["skyblockbuilder:skyblock"]}',
            "data/skyblockbuilder/worldgen/world_preset/skyblock.json": __import__("json").dumps(preset).encode(),
            "data/skyblockbuilder/worldgen/noise_settings/sky_end.json": b"{}",
            "data/skyblockbuilder/worldgen/density_function/end/main_island.json": b"{}",
            "data/skyblockbuilder/worldgen/density_function/end/sloped_cheese_sky.json": b"{}",
            "assets/skyblockbuilder/lang/en_us.json": b"{}",
        },
    )


class SkySyncTests(unittest.TestCase):
    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp(prefix="sky-sync-test-"))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.slim = self.tmp / "slim"
        self.full = self.tmp / "full"
        self.sky = self.tmp / "sky-dest"
        self.pending = self.tmp / "pending" / "ftbquests.hmod"
        self.pending_sb = self.tmp / "pending" / "skyblockbuilder.hmod"
        self.modlist = self.tmp / "modlist.json"
        self.config = self.tmp / "config_phase.py"
        self.marker = self.tmp / "config-called.txt"

        self.base_ftb = make_hmod(self.slim / "horizon-native-mods" / "ftbquests.hmod", "ftbquests")
        self.base_sb = make_hmod(self.slim / "horizon-native-mods" / "skyblockbuilder.hmod", "skyblockbuilder")
        make_hmod(self.slim / "horizon-native-mods" / "alpha.hmod", "alpha")
        make_hmod(self.slim / "horizon-mods" / "content.hmod", "content")
        make_hmod(self.full / "horizon-native-mods" / "ftbquests.hmod", "ftbquests")
        make_hmod(self.full / "horizon-native-mods" / "skyblockbuilder.hmod", "skyblockbuilder")
        make_hmod(self.full / "horizon-native-mods" / "alpha.hmod", "alpha")
        make_hmod(self.full / "horizon-mods" / "content.hmod", "content")
        (self.full / "horizon-mods.txt").write_text("mod.alpha:true\nmod.content:true\n")
        (self.slim / "jars").mkdir(parents=True, exist_ok=True)
        alpha_jar = "a" * 128 + ".jar"
        stale_ftb_jar = "b" * 128 + ".jar"
        stale_sb_jar = "d" * 128 + ".jar"

        def jar_bytes(label: str) -> bytes:
            b = io.BytesIO()
            with zipfile.ZipFile(b, "w") as z:
                z.writestr("assets/alpha/readme.txt", label)
            return b.getvalue()

        (self.slim / "jars" / alpha_jar).write_bytes(jar_bytes("alpha jar"))
        (self.slim / "jars" / stale_ftb_jar).write_bytes(jar_bytes("stale ftbquests jar"))
        (self.slim / "jars" / stale_sb_jar).write_bytes(jar_bytes("stale skyblockbuilder jar"))
        (self.slim / "slim-state.json").write_text(
            '{"alpha": {"jar": "' + alpha_jar + '"}, "ftbquests": {"jar": "' + stale_ftb_jar
            + '"}, "skyblockbuilder": {"jar": "' + stale_sb_jar + '"}}'
        )
        self.sky_pkg = make_sky_package(self.pending)
        self.sky_sha = hashlib.sha256(self.sky_pkg).hexdigest()
        self.sb_pkg = make_skyblockbuilder_package(self.pending_sb)
        self.sb_sha = hashlib.sha256(self.sb_pkg).hexdigest()
        self.modlist.write_text(
            '{"alpha.jar": {"modId": "alpha"}, "content.jar": {"modId": "content"}, '
            '"SkyblockBuilder-21.1.39.jar": {"modId": "skyblockbuilder"}}'
        )
        self.config.write_text(
            "import os, pathlib, sys\n"
            "pathlib.Path(os.environ['CONFIG_MARKER']).write_text(sys.argv[1] if len(sys.argv)>1 else '')\n"
            "if os.environ.get('CONFIG_FAIL'): sys.exit(9)\n"
        )

    def run_sync(self, expected_sha=True, args=None, **extra_env):
        env = os.environ.copy()
        env.update(
            {
                "SKY_SYNC_FULL": str(self.full),
                "SKY_SYNC_MODLIST": str(self.modlist),
                "SKY_SYNC_FTBQUESTS": str(self.pending),
                "SKY_SYNC_FTBQUESTS_SHA256": self.sky_sha if expected_sha else ("0" * 64),
                "SKY_SYNC_SKYBLOCKBUILDER": str(self.pending_sb),
                "SKY_SYNC_SKYBLOCKBUILDER_SHA256": self.sb_sha,
                "SKY_SYNC_CONFIG": str(self.config),
                "CONFIG_MARKER": str(self.marker),
            }
        )
        env.update(extra_env)
        return subprocess.run(
            [sys.executable, str(SCRIPT), *(args or [str(self.slim), str(self.sky)])],
            capture_output=True,
            text=True,
            env=env,
        )

    def snapshot(self, root: pathlib.Path):
        if not root.exists():
            return None
        return {
            str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(root.rglob("*"))
            if p.is_file() and not p.is_symlink()
        }

    def test_uses_verified_sky_package_preserves_base_and_other_mods(self):
        base_slim = self.snapshot(self.slim)
        base_full = self.snapshot(self.full)
        pending_before = hashlib.sha256(self.pending.read_bytes()).hexdigest()
        pending_sb_before = hashlib.sha256(self.pending_sb.read_bytes()).hexdigest()
        existing_stale = self.sky / "horizon-mods" / "ftbquests.hmod"
        existing_stale.parent.mkdir(parents=True)
        existing_stale.write_bytes(b"old base sky quests")
        existing_stale_sb = self.sky / "horizon-mods" / "skyblockbuilder.hmod"
        existing_stale_sb.write_bytes(b"old base sky skyblockbuilder")
        stale_jar = self.sky / "jars" / ("c" * 128 + ".jar")
        stale_jar.parent.mkdir(parents=True)
        stale_jar.write_bytes((self.slim / "jars" / ("a" * 128 + ".jar")).read_bytes())
        stale_sb_jar = self.sky / "jars" / ("d" * 128 + ".jar")
        stale_sb_jar.write_bytes((self.slim / "jars" / ("d" * 128 + ".jar")).read_bytes())

        proc = self.run_sync()
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("sky_sync:", proc.stdout)
        self.assertIn(self.sky_sha, proc.stdout)
        self.assertIn(self.sb_sha, proc.stdout)
        self.assertEqual((self.sky / "horizon-native-mods" / "ftbquests.hmod").read_bytes(), self.sky_pkg)
        self.assertNotEqual((self.sky / "horizon-native-mods" / "ftbquests.hmod").read_bytes(), self.base_ftb)
        self.assertEqual((self.sky / "horizon-native-mods" / "skyblockbuilder.hmod").read_bytes(), self.sb_pkg)
        self.assertNotEqual((self.sky / "horizon-native-mods" / "skyblockbuilder.hmod").read_bytes(), self.base_sb)
        self.assertFalse(existing_stale.exists(), "stale horizon-mods/ftbquests.hmod must be removed")
        self.assertFalse(existing_stale_sb.exists(), "stale horizon-mods/skyblockbuilder.hmod must be removed")
        self.assertFalse(stale_jar.exists())
        self.assertFalse(stale_sb_jar.exists())
        self.assertTrue((self.sky / "horizon-native-mods" / "alpha.hmod").exists())
        self.assertTrue((self.sky / "horizon-mods" / "content.hmod").exists())
        self.assertTrue((self.sky / "jars" / ("a" * 128 + ".jar")).exists())
        self.assertFalse((self.sky / "jars" / ("b" * 128 + ".jar")).exists(), "stale ftbquests slim jar kept")
        self.assertFalse((self.sky / "jars" / ("d" * 128 + ".jar")).exists(), "stale skyblockbuilder slim jar kept")
        self.assertEqual(self.snapshot(self.slim), base_slim, "base slim fixture changed")
        self.assertEqual(self.snapshot(self.full), base_full, "full base fixture changed")
        self.assertEqual(hashlib.sha256(self.pending.read_bytes()).hexdigest(), pending_before)
        self.assertEqual(hashlib.sha256(self.pending_sb.read_bytes()).hexdigest(), pending_sb_before)
        self.assertEqual(self.marker.read_text(), "sky-dest")
        mods_txt = (self.sky / "horizon-mods.txt").read_text()
        self.assertIn("mod.alpha:true", mods_txt)
        self.assertIn("mod.content:true", mods_txt)
        self.assertIn("mod.ftbquests:true", mods_txt)
        self.assertIn("mod.skyblockbuilder:true", mods_txt)

    def test_repeat_sync_is_idempotent_with_both_overrides(self):
        p1 = self.run_sync()
        self.assertEqual(p1.returncode, 0, p1.stderr)
        quest_dest = self.sky / "horizon-native-mods" / "ftbquests.hmod"
        sb_dest = self.sky / "horizon-native-mods" / "skyblockbuilder.hmod"
        stat1 = quest_dest.stat()
        sb_stat1 = sb_dest.stat()
        first = self.snapshot(self.sky)
        self.assertEqual(hashlib.sha256(quest_dest.read_bytes()).hexdigest(), self.sky_sha)
        self.assertEqual(hashlib.sha256(sb_dest.read_bytes()).hexdigest(), self.sb_sha)
        self.assertFalse((self.sky / "jars" / ("b" * 128 + ".jar")).exists())
        self.assertFalse((self.sky / "jars" / ("d" * 128 + ".jar")).exists())
        p2 = self.run_sync()
        self.assertEqual(p2.returncode, 0, p2.stderr)
        self.assertEqual(self.snapshot(self.sky), first)
        self.assertEqual(quest_dest.stat().st_ino, stat1.st_ino)
        self.assertEqual(sb_dest.stat().st_ino, sb_stat1.st_ino)
        self.assertEqual(quest_dest.read_bytes(), self.sky_pkg)
        self.assertEqual(sb_dest.read_bytes(), self.sb_pkg)
        self.assertEqual(hashlib.sha256(quest_dest.read_bytes()).hexdigest(), self.sky_sha)
        self.assertEqual(hashlib.sha256(sb_dest.read_bytes()).hexdigest(), self.sb_sha)
        self.assertFalse((self.sky / "jars" / ("b" * 128 + ".jar")).exists())
        self.assertFalse((self.sky / "jars" / ("d" * 128 + ".jar")).exists())

    def test_an_old_item_list_does_not_take_a_blocks_drops_or_recipe(self):
        """2026-12-30: GeOre and Reliquary blocks were not in the cached item list and lost their loot tables."""
        import json
        table = lambda i: json.dumps({"pools": [{"rolls": 1, "entries": [{"type": "minecraft:item", "name": i}]}]}).encode()
        recipe = lambda i: json.dumps({"type": "x:y", "neoforge:conditions": [{"type": "neoforge:item_exists", "item": i}]}).encode()
        files = {
            "data/content/horizon/block/rock.json": b'{"template": "minecraft:stone"}',
            "data/content/horizon/block/ghost.json": b'{"template": "minecraft:stone", "item": false}',
            "data/content/loot_table/blocks/rock.json": table("content:rock"),
            "data/content/loot_table/blocks/ghost.json": table("content:ghost"),
            "data/content/recipe/rock.json": recipe("content:rock"),
            "data/content/recipe/ghost.json": recipe("content:ghost"),
        }
        make_hmod(self.slim / "horizon-mods" / "content.hmod", "content", files)
        make_hmod(self.full / "horizon-mods" / "content.hmod", "content", files)
        cache = self.sky / ".horizon-cache" / "mod-content" / "old"
        cache.mkdir(parents=True)
        (cache / "items.json").write_text(json.dumps([f"old:item_{n}" for n in range(10001)]))
        proc = self.run_sync()
        self.assertEqual(proc.returncode, 0, proc.stderr)
        with zipfile.ZipFile(self.sky / "horizon-mods" / "content.hmod") as z:
            names = set(z.namelist())
        self.assertIn("data/content/loot_table/blocks/rock.json", names)
        self.assertNotIn("data/content/loot_table/blocks/ghost.json", names)
        self.assertIn("data/content/recipe/rock.json", names)
        self.assertNotIn("data/content/recipe/ghost.json", names)

    def test_invalid_block_stops_before_changing_destination(self):
        dest = self.sky / "horizon-mods/content.hmod"
        make_hmod(dest, "content")
        before = self.snapshot(self.sky)
        name = "data/content/horizon/block/rock.json"
        for raw in (b"{", b"null", b"[]"):
            with self.subTest(raw=raw):
                make_hmod(self.full / "horizon-mods/content.hmod", "content", {name: raw})
                proc = self.run_sync()
                self.assertEqual(proc.returncode, 2, proc.stderr)
                self.assertIn(name, proc.stderr)
                self.assertEqual(self.snapshot(self.sky), before)

    def test_wrong_sha_rejected_before_overwrite(self):
        sentinel_dir = self.sky / "horizon-native-mods"
        sentinel_dir.mkdir(parents=True)
        sentinel = sentinel_dir / "ftbquests.hmod"
        sentinel.write_bytes(b"keep me")
        sentinel_sb = sentinel_dir / "skyblockbuilder.hmod"
        sentinel_sb.write_bytes(b"keep sb")
        other = self.sky / "horizon-mods" / "content.hmod"
        other.parent.mkdir(parents=True)
        other.write_bytes(b"other keep")
        proc = self.run_sync(expected_sha=False)
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("SHA-256 mismatch", proc.stderr)
        self.assertIn("refusing to overwrite", proc.stderr)
        self.assertEqual(sentinel.read_bytes(), b"keep me")
        self.assertEqual(sentinel_sb.read_bytes(), b"keep sb")
        self.assertEqual(other.read_bytes(), b"other keep")
        self.assertFalse(self.marker.exists(), "later config phase ran after rejected validation")

        proc = self.run_sync(SKY_SYNC_SKYBLOCKBUILDER_SHA256="0" * 64)
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("Sky skyblockbuilder package SHA-256 mismatch", proc.stderr)
        self.assertEqual(sentinel.read_bytes(), b"keep me")
        self.assertEqual(sentinel_sb.read_bytes(), b"keep sb")
        self.assertEqual(other.read_bytes(), b"other keep")
        self.assertFalse(self.marker.exists())

    def test_missing_and_wrong_book_packages_rejected_clearly(self):
        self.pending.unlink()
        proc = self.run_sync()
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("package missing", proc.stderr)
        self.assertFalse(self.sky.exists())

        # Valid zip/TOML/sha but wrong mod id.
        make_hmod(self.pending, "skyblockbuilder")
        self.sky_sha = hashlib.sha256(self.pending.read_bytes()).hexdigest()
        proc = self.run_sync()
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("expected 'ftbquests'", proc.stderr)

        # ftbquests id but not the Sky book (base-style package lacking Sky chapter).
        raw = make_hmod(self.pending, "ftbquests")
        self.sky_sha = hashlib.sha256(raw).hexdigest()
        proc = self.run_sync()
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("missing Sky book files", proc.stderr)

        # Corrupt archive with matching hash.
        self.pending.write_bytes(b"not a zip")
        self.sky_sha = hashlib.sha256(b"not a zip").hexdigest()
        proc = self.run_sync()
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("not a valid zip", proc.stderr)
        self.assertFalse(self.sky.exists())
        self.assertFalse(self.marker.exists())

    def test_missing_empty_or_bad_skyblockbuilder_rejected_before_cleanup(self):
        stale_dir = self.sky / "horizon-native-mods"
        stale_dir.mkdir(parents=True)
        (stale_dir / "skyblockbuilder.hmod").write_bytes(b"old sb")
        (stale_dir / "ftbquests.hmod").write_bytes(b"old ftb")
        other = self.sky / "horizon-mods" / "content.hmod"
        other.parent.mkdir(parents=True)
        other.write_bytes(b"other keep")
        before = self.snapshot(self.sky)

        self.pending_sb.unlink()
        proc = self.run_sync()
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("Sky skyblockbuilder package missing", proc.stderr)
        self.assertEqual(self.snapshot(self.sky), before)
        self.assertFalse(self.marker.exists())

        self.pending_sb.write_bytes(b"")
        proc = self.run_sync()
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("Sky skyblockbuilder package is empty", proc.stderr)
        self.assertEqual(self.snapshot(self.sky), before)

        self.pending_sb.write_bytes(b"not a zip")
        proc = self.run_sync(SKY_SYNC_SKYBLOCKBUILDER_SHA256=hashlib.sha256(b"not a zip").hexdigest())
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("Sky skyblockbuilder package is not a valid zip", proc.stderr)
        self.assertEqual(self.snapshot(self.sky), before)

        raw = make_hmod(self.pending_sb, "ftbquests")
        proc = self.run_sync(SKY_SYNC_SKYBLOCKBUILDER_SHA256=hashlib.sha256(raw).hexdigest())
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("expected 'skyblockbuilder'", proc.stderr)
        self.assertEqual(self.snapshot(self.sky), before)

        raw = make_hmod(self.pending_sb, "skyblockbuilder")
        proc = self.run_sync(SKY_SYNC_SKYBLOCKBUILDER_SHA256=hashlib.sha256(raw).hexdigest())
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("missing Sky worldgen files", proc.stderr)
        self.assertEqual(self.snapshot(self.sky), before)
        self.assertFalse(self.marker.exists())

    def test_empty_sources_and_modlist_leave_destination_alone(self):
        self.sky.mkdir()
        (self.sky / "horizon-mods.txt").write_text("preserve")
        before = self.snapshot(self.sky)
        empty = self.tmp / "empty"
        empty.mkdir()
        for source in (empty, self.tmp / "absent"):
            for proc in (self.run_sync(args=[str(source), str(self.sky)]),
                         self.run_sync(SKY_SYNC_FULL=str(source))):
                self.assertNotEqual(proc.returncode, 0)
                self.assertEqual(self.snapshot(self.sky), before)
        self.modlist.write_text("{}")
        self.assertNotEqual(self.run_sync().returncode, 0)
        self.assertEqual(self.snapshot(self.sky), before)
        self.assertFalse(self.marker.exists())

    def test_source_directories_cannot_be_pruned_as_destinations(self):
        for source in (self.slim, self.full):
            before = self.snapshot(source)
            proc = self.run_sync(args=[str(self.slim), str(source)])
            self.assertNotEqual(proc.returncode, 0)
            self.assertEqual(self.snapshot(source), before)
        self.sky.mkdir()
        (self.sky / "jars").symlink_to(self.slim / "jars", target_is_directory=True)
        before = self.snapshot(self.slim)
        self.assertNotEqual(self.run_sync().returncode, 0)
        self.assertEqual(self.snapshot(self.slim), before)
        self.assertFalse(self.marker.exists())

    def test_destination_aliasing_source_rejected_before_cleanup(self):
        self.sky.mkdir(parents=True)
        other = self.sky / "horizon-mods" / "content.hmod"
        other.parent.mkdir(parents=True)
        other.write_bytes(b"other keep")
        source_before = hashlib.sha256(self.pending_sb.read_bytes()).hexdigest()

        native_dir = self.sky / "horizon-native-mods"
        native_dir.mkdir(parents=True)
        dest = native_dir / "skyblockbuilder.hmod"
        os.symlink(self.pending_sb, dest)
        proc = self.run_sync()
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("aliases the staged skyblockbuilder package", proc.stderr)
        self.assertEqual(hashlib.sha256(self.pending_sb.read_bytes()).hexdigest(), source_before)
        self.assertEqual(other.read_bytes(), b"other keep")
        self.assertTrue(dest.is_symlink())
        self.assertFalse(self.marker.exists())
        dest.unlink()

        # A stale cleanup target hardlinked to the source is also an alias.
        hard = self.sky / "horizon-mods" / "skyblockbuilder.hmod"
        os.link(self.pending_sb, hard)
        proc = self.run_sync()
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("aliases the staged skyblockbuilder package", proc.stderr)
        self.assertEqual(hashlib.sha256(self.pending_sb.read_bytes()).hexdigest(), source_before)
        self.assertTrue(hard.exists())
        self.assertEqual(other.read_bytes(), b"other keep")
        hard.unlink()

        quest_dest = native_dir / "ftbquests.hmod"
        os.symlink(self.pending, quest_dest)
        proc = self.run_sync()
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("aliases the staged ftbquests package", proc.stderr)
        self.assertEqual(hashlib.sha256(self.pending.read_bytes()).hexdigest(), self.sky_sha)
        self.assertEqual(other.read_bytes(), b"other keep")
        self.assertFalse(self.marker.exists())

    def test_does_not_write_through_hardlinked_destination(self):
        self.sky.mkdir(parents=True)
        external = self.tmp / "external-sentinel.hmod"
        external.write_bytes(b"external old base package")
        dest = self.sky / "horizon-native-mods" / "ftbquests.hmod"
        dest.parent.mkdir(parents=True)
        os.link(external, dest)
        proc = self.run_sync()
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(external.read_bytes(), b"external old base package")
        self.assertEqual(dest.read_bytes(), self.sky_pkg)
        self.assertNotEqual(dest.stat().st_ino, external.stat().st_ino)

    def test_later_config_phase_failure_is_reported(self):
        proc = self.run_sync(CONFIG_FAIL="1")
        self.assertNotEqual(proc.returncode, 0)
        self.assertTrue(self.marker.exists())
        self.assertEqual((self.sky / "horizon-native-mods" / "ftbquests.hmod").read_bytes(), self.sky_pkg)
        self.assertEqual((self.sky / "horizon-native-mods" / "skyblockbuilder.hmod").read_bytes(), self.sb_pkg)


if __name__ == "__main__":
    unittest.main()
