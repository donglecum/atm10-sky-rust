# Task: make a group of mods work as they do in standard ATM10

The player's rule (2026-12-24): **"I want everything to work as it would in standard ATM 10."** Our ports exist and start, but many are simplified. You find what differs and build it. Your message names the group; the mods are listed there, most important first.

**Before anything else read and do `agents/briefs/full/LOOKS.md`: looks, menus and pipes 1:1 with the Java version. It is the player's first wish (2026-12-24 evening).**

Read first: `agents/briefs/common.md`, `agents/briefs/quests/BRIEF.md` (where to work, speed, mistakes that stop the game, how to finish), `agents/briefs/new-port-native.md`, `docs/08-troubleshooting.md`, `AGENTS.md`. Where they differ, this file wins.

## Per mod
1. **Know the original without its code.** Allowed: the jar's data and assets (JSON, lang file incl. every tooltip, guide-book pages, advancements, loot, tags, models), ATM10's `config/`, `defaultconfigs/`, `kubejs/` and quest texts in `$HOME/.local/share/horizon/instances/atm10-java/`, the mod's public wiki/pages. Never `.class` files, source code, or decompiled text (also not on the web).
   **The exact list of what is missing** is `tracker/coverage/<namespace>.md` (ids the original has and the running game does not know, and items that exist but that nothing makes). When you finish a mod every line of it must exist and be obtainable, or be marked impossible / removed by ATM10 itself. `python3 -I scripts/coverage.py <namespace>` counts again (it reads the installed packages and `~/horizon/pending`; ids made only in code need the game: note those in the reply).
   **Recipes standard ATM10 does not have** are in `tracker/invented/<mod>.md`: `shortcut` = we craft what the original makes in a machine or ritual, `differs` = other ingredients (some are only another spelling: skip those). Build the real way, then remove the shortcut in the same commit; never remove one while its result has no other source. **Never invent a recipe, a number or an item.** If you cannot find the original's, say so.
2. **Write `FULL.md`** in the mod folder: one line per feature of the original: `feature | original | ours | state (same / partly / missing / impossible: <missing call>)`. Go through every block, item, entity, enchantment, spell, upgrade, menu, key, config value and recipe type; test claims in PORT.md against our code, do not copy them. Numbers count: speeds, energy, ranges, tank sizes, slot counts, damage and chances have to be ATM10's configured values.
3. **Build the gaps**, in this order: things a quest or a recipe chain needs; machines, tools and gear that do nothing or something else; multiblocks and automation (hoppers, pipes and cables of other mods in and out of machines, redstone); upgrades; menus (all buttons, tooltips, progress bars); sounds, particles, animations; the rest.
4. Look for silent failures: a recipe type no machine reads, a block without a loot table, an item without a name or texture, a machine that loses its content when the world is saved and opened again. Fix them and keep a test for each.
5. Update `FULL.md` with the final state. Never write "same" for something you did not check in the code or a test.

**Do not hand back after the first green build.** You are done when every line of every `FULL.md` of your mods says "same" or "impossible: <missing call>". Commit and pack in between, then go on with the next gap. Hand back earlier only when you are truly stuck or your context is nearly full; then name the exact lines that are left. Better five mods truly finished than ten half. "Impossible" needs the name of the missing Horizon call (look it up with the tool's `hooks --all`).

## Working together
- Other helpers commit in some of these folders at the same time (recipe and loot JSON for quest items). Start with `git status` and `git log -5`; commit only files you changed (`git add <files>`, never `-A`); never reset, stash or restore someone's work.
- About a dozen helpers share this machine (12 cores, 30 GB). `export CARGO_BUILD_JOBS=2`, one build at a time, and before each build wait while `free -g` shows less than 3 GB available. Delete a mod's `target/` when that mod is finished.
- **Block textures are limited:** the graphics card holds 32,768 for the whole pack, about 24,400 are used (2026-12-24). Use a texture that already exists (vanilla's, or the same picture of another mod of the pack) instead of a copy, colour grey textures with a tint instead of one file per colour, and say in the reply how many block textures you added.
- **Block states are limited too:** all mods together may have 1,048,576; tonight we went over it and the game refused to start. Every property multiplies. Give a block only the properties and values the original has (`state` in tracker/java shows them), never store parts, contents or connections of a cable as states if the original does not: keep them in the block entity and draw them with `add_section_geometry`. `python3 -I scripts/states.py <package>` counts; say the number before and after when you add blocks or properties.
- Check that the folder's `horizon-mod.toml` is the installed package's (native, right pin) before you pack.
- **Things that stopped the whole pack today:** the same part given to `block_part` and to the block entity (keep only the block entity's; `python3 scripts/twice.py <mod>`), a container or menu with 0 or more than 256 slots, a template that is not a vanilla block (`scripts/check_templates.py`). `pack-mod.py` now refuses these; if it says NOT PACKED, repair it.
- Never start the game and never touch the instances. Start no helpers of your own.
- Pack a mod into `$HOME/horizon/pending` only when its tests, build, `check` and `audit_locks.py` are green. A half-finished package in there breaks the whole pack.

## Final reply (max 50 lines)
Per mod: features same / partly / missing / impossible (numbers before and after), what you built, what is still different, and 3 clicks or commands with the expected result for the lead's test. Say plainly what you did not get to.
