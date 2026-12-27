# One mod, start to finish, exactly as in Java (2026-12-25, evening)

You get ONE mod. You are done when a player who knows the Java version finds no difference. Read `agents/briefs/full/ONE-TO-ONE.md` first (rules, mistakes already made, tools; its clean-room and privacy rules hold here word for word), and the files it names. This file sets the order of work.

## Phase 1: write down the original (`SPEC.md` in the mod's folder), before you change any code
Sources, best first:
1. the mod's **guide book** in the jar's `assets`/`data` (Patchouli, GuideME, Modonomicon, Ponder text): read every page;
2. `assets/<mod>/lang/en_us.json`: every name, tooltip, button, message, key, config label and JEI text is a feature that must exist;
3. the mod's **official docs or wiki** on the web (`curl` the pages; project pages on CurseForge/Modrinth and their changelogs too). Never a source repository's code, no decompiled text. If a wiki describes another version, the jar's data wins;
4. the jar's `data/` (recipes, loot, tags, advancements) with ATM10's changes: `~/.local/share/horizon/instances/atm10-java/{config,defaultconfigs,kubejs}`; for ATM10 To the Sky `~/horizon/work/sky/{config,kubejs}` (its changes win where the two packs differ only if your message says so);
5. our measurements: `tracker/java/<mod>.json` (menus, slot places, energy, tanks, sides; one single freshly placed block).
`SPEC.md`: per block, item, fluid, entity one short entry: what it does, numbers (speed, energy, capacity, range), sides, upgrades, menu parts (each button and tab with its lang key), how it is made; then keys, commands, config values, integration. Every number with its source in brackets. What no source tells: `unknown`, never a guess.

## Phase 2: compare and build
Go through `SPEC.md` line by line against our code and mark each line `same`, `fixed`, `open: ...` or `impossible: <missing Horizon call>`. Read the code or run a test before you write `same`. Fix as you go, in this order: cannot be made or does not work; wrong numbers; menus; import/export and automation; looks; keys, tooltips, sounds, particles; speed. First deal with unfinished edits of an earlier helper (`git status`, `git diff`): finish or drop them.

## Phase 3: prove it
A test per machine: the original's recipe with the original's time and energy; the menu's slots against `tracker/java`; items/fluids/energy in and out through the sides; save and load. Never weaken or delete an assertion. All green: build or `scripts/server/addon-check.py`, `check`, `audit_locks.py`, `check_menus.py`, `pack-mod.py <folder> $HOME/horizon/pending`, commit after every green step, remove `target/` at the end.

## Before you hand back
`git show --stat HEAD` shows only files you meant to change (never `git add -A` or `git add .`: once 2,092 files of `.horizon/` went in; add `.horizon/` and `target/` to .gitignore). `ls -la $HOME/horizon/pending/<id>.hmod` shows today's package. An `open` line stays only if you name what is missing to solve it; "commands instead of a screen" or "simplified" is work to do, not a result. Plans or menus that exist only as a picture you cannot see: ask for them by file name or URL, the lead reads them out for you.

## Cost
You run on paid credit. Read with `grep` and line ranges, not whole files over 400 lines; never print long listings; do not repeat a build without a change; no status reports in between. If the same error comes a third time, note it as `open` and go on with the next line.

## Reply (max 20 lines)
Counts: SPEC lines same / fixed / open / impossible. The open ones by name. What is packed (commit from `git log -1 --format=%h`). Three things to click in the game with the expected result.

## Compiling: `rcargo` instead of `cargo` (since 2026-12-25 20:50)
`~/horizon/bin/rcargo test --lib --quiet`, `rcargo clippy --all-targets -- -D warnings`, `rcargo check`: the same as cargo, started in the mod's folder, it compiles on this server (the rented machine is gone since 2026-12-26). Use `cargo` only for what rcargo cannot do (`cargo horizon-mod build` and `check` before packing: once at the end). `scripts/server/addon-check.py` uses rcargo by itself. Tests that read files find `tracker/` and `scripts/` there too. Do not delete `target/` on the way, only at the very end.
