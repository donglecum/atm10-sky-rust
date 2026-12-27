# A mod of ATM10 To the Sky that we do not have yet, built from nothing (2026-12-25)
Read in this order: `agents/briefs/full/ONE-TO-ONE.md` (rules, never bent; mistakes already made), `agents/briefs/full/ONE-MOD.md` (order of work: SPEC.md first, then build, then prove), `agents/briefs/new-port-native.md` (how a new package is made), `agents/briefs/full/LOOKS.md`.
- Your folder: `mods-src/<mod id>` (new; `git init` there, first commit = empty package that builds; `.gitignore` with `target/` and `.horizon/`). Copy the skeleton (`Cargo.toml`, `horizon-mod.toml`, `Cargo.lock`) from `mods-src/ironfurnaces` or its `_upstream` folder and change ids. Pin and SDK stay as there.
- The original's pictures, models, names, recipes, loot, tags: `mods-src/_jars/<mod id>/{assets,data}` (that is all you get of the jar; never fetch the jar or its source code). Copy assets and data into the package and convert what Horizon wants differently (as the other mods do).
- What ATM10 To the Sky changes: `~/horizon/work/sky/{config,defaultconfigs,kubejs}`: `grep -rl <mod id>` there. **For this mod the Sky pack's numbers and recipes are the right ones.**
- Behaviour: lang file, guide, configs, official wiki and project page (Modrinth, CurseForge). No code of the original, no decompiled text.
- Other mods it works with exist in `mods-src/*` and `mods-src/_upstream/*`: look there how a crafting grid menu, a tank, a multi-block, an energy buffer, a growing progress bar is done, and copy that way of working.
- Recipes that need a mod we do not have: carry them when the item exists; list the others in NOTES.md.
Order: 1. SPEC.md; 2. all blocks and items with looks, names, loot, tags, recipes, creative tab; 3. machines and menus, the parts the ATM Star needs first; 4. automation; 5. the rest. Commit after every step, pack after 2 and after every machine that works, so the lead can try it.
Do not stop to ask; "large" is no reason to stop. When your memory gets full: commit, write in PORT.md what is done and what is next, pack, and say which item is next.
Final reply, max 25 lines: done / open by name, the proving tests, what is packed, models named only in code, three clicks for the lead.

## Added 2026-12-26 (lead): what the first nine new mods taught
- **Package names**: `assets/` and `data/` may hold only `<your id>`, `minecraft` and `c`. A tag of another mod (`create:brittle`, `allthemods:…`) goes into NOTES.md under "tags for other mods" as a ready JSON line; no `namespaces = […]` in the manifest. Two packages with one name stop the whole build.
- **Numbers nobody states** (energy, times, ranges, chances): do not hide them in the code. One file `MEASURE.md`: one line each with your value and HOW to see it in the running original (block, item, what to place or click, what to read off). The lead measures them in the Java game and sends the results; a good line is worth more than a good guess.
- `NOTES.md` exists always, with "assumed" and "open". `git add` new files before `~/horizon/bin/mod-commit <dir> "<message>" <paths>` (it commits as the right author; plain `git commit` has none here).
- Ask a recipe for its `ingredient` FIELD, never for the whole file. Register every recipe type. Read numbers with `as_f64`.
- A machine a hopper cannot reach is no machine: `ModContainer.faces` must name the slots, `can_place_item` what goes where.
- Saved numbers in item components as an int when they fit (a recipe's JSON is read as an int; a long does not match it).
- The engine tells `living_drops` nothing of a dying Ender Dragon: use `living_death` for it.
- Idle blocks cost nothing: no tick, or an early return before any world read; never write block states or saved data that did not change.
- A dice roll in a server hook: `level.with_random(host, |r| …)`.
