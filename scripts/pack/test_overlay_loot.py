"""Exercise generation and repeated installation in a disposable instance."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile


class OverlayLootTest(unittest.TestCase):
    def test_budding_drop_survives_reinstall(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            env = dict(os.environ, HOME=tmp)
            scripts = root / "scripts/pack"
            scripts.mkdir(parents=True)
            for name in ("make.py", "overlay.py"):
                shutil.copy(Path(__file__).with_name(name), scripts)
            shutil.copy(Path(__file__).parents[1] / "fix_loot.py", scripts.parent)
            tool = Path("horizon/tools-src/loot-upgrade/target/release/loot-upgrade")
            (root / tool).parent.mkdir(parents=True)
            (root / tool).symlink_to(Path.home() / tool)
            package = root / ".local/share/horizon/instances/atm10-next/horizon-mods/geore.hmod"
            package.parent.mkdir(parents=True)
            table = "loot_table/blocks/budding_silver.json"
            entry = "data/geore/" + table
            with ZipFile(package, "w") as archive:
                archive.writestr(entry, '{"type":"minecraft:block"}')
            out = root / "mods-src/skypack"
            out.mkdir(parents=True)
            (out / "horizon-mod.toml").write_text('side = "both"\n')
            db = dict(recipes={}, items=[], tags={}, mods=["geore"], foreign=[])
            pool = dict(rolls=1, conditions=[{"condition": "minecraft:survives_explosion"}],
                        entries=[{"type": "minecraft:item", "name": "geore:budding_silver"}])
            kube = dict(tags=[], removed=[], added={}, notes=[], errors=[],
                        other={"geore:" + table: {"type": "minecraft:block", "pools": [pool]}})
            for name, value in (("db", db), ("kube", kube)):
                (root / name).write_text(json.dumps(value))

            def run(name, *args):
                subprocess.run([sys.executable, scripts / name, *args], cwd=root,
                               env=env, check=True, stdout=subprocess.PIPE)

            run("make.py", "db", "kube", "source", out)
            run("overlay.py")
            first = package.read_bytes()
            run("overlay.py")
            self.assertEqual(first, package.read_bytes())
            with ZipFile(package) as archive:
                installed, = json.loads(archive.read(entry))["pools"]
            self.assertNotIn("conditions", installed)
            self.assertEqual(installed["condition"], {"type": "minecraft:survives_explosion"})
            self.assertEqual(installed["entries"], pool["entries"])
            self.assertEqual(installed["rolls"], 1)


if __name__ == "__main__":
    unittest.main()
