# Brief: close the gaps of one mod (ATM10 To the Sky, 1:1 with the Java pack)

Read AGENTS.md first; its rules win. Then your mod's own PORT.md/GAPS.md/HZPORT.md/README.md and docs/08 (error fixes) and docs/11 (test places).

**Evidence you may use:** the original jar's data and assets (recipes, tags, loot, models, textures, lang, guide book pages), the mod's public docs, what
the original game shows when run. **Never** open, decompile, read or search class files or Java/Kotlin source. No value without evidence: note what is
unknown in the port's own gap list and leave that part out.

**Where things are**
- Missing ids: `tracker/sky-gaps/<mod>.md` (asked of the running game on 2026-12-30 at 10:17 PST). **Check the current source first:** later commits on 2026-12-30 added many ids, so an id listed here may already exist; do not re-add it. Missing machine recipes: `tracker/sky-gaps/machine-missing.json` (recipe id -> type, jar).
  An id that only exists in the jar's lang file but in no recipe, loot table, tab or guide page may be a leftover: say so instead of building it.
- Original jars: `~/horizon/work/sky-combined/org/sky/` (read with `unzip -p`, unpack only into your own empty folder).
- Everything the running game knows (items, blocks): `tracker/sky-gaps/known-game.json`.
- Horizon SDK: `~/horizon-refs/horizon` (read only, pinned commit in the mod's horizon-mod.toml; look the API up, never guess a name).
- Already being restored by the lead, do not do it: normal crafting/smelting recipes and machine recipes of the types our ports read from data files
  (`scripts/recipe_repair.py`, `scripts/machine_repair.py`; what they leave out: `tracker/recipe-left.json`, `tracker/machine-left.json`).

**Order of work:** what a player needs to progress (recipe chains, machines, materials, quest items) before decoration. Finish and prove one slice, commit it, go on.
Existing saves must keep working: never rename or remove an id, saved field or component.

**Prove it:** `. ~/.cargo/env`; `cargo test`, `cargo clippy --all-targets -- -D warnings` (or no new warnings where the mod already has some), `cargo horizon-mod build` and `check`,
then play it once in the game. Use your own disposable instance and world, never `atm10`, `atm10-next`, `atm10-to-the-sky`, `sky-combined` or `sky-combined-test`.
One game per machine: server lock `~/horizon/work/sky-deepseek-game.lock`, PC lock `~/horizon/work/pc-game.lock` (docs/11). Wait for a lock with `flock -x -o <lock> bash driver.sh`; never hold it while you
write code, and hold it at most 10 minutes. Builds with `nice -n 10`; other helpers share the machine.

**Do not** touch other mods, `~/horizon/pending`, the trackers, `mods-src/skypack` or the root repository. Commit only in the mod's own git repository
(`git -c user.name=<your model> -c user.email=<model>@localhost`). No push, no publishing, no message to anybody outside.

**Report back** (short, facts only): commit(s), package path and SHA-256, what now works with the numbers you measured, test totals, proof folder under
`~/horizon/work/`, ids that are leftovers and why, what is still missing and why.
