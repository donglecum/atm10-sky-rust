# One family at a time, until it is 1:1 with the Java pack (2026-12-25)

The player decided: no more "it is in the pack". Go through the mods family by family until each behaves **exactly as in Java ATM10: looks, function, hotkeys, menus, display**. Your message names your family. Order: the mods in your message, first one first; finish one before you touch the next.

Read first, in this order: `agents/briefs/common.md`, `AGENTS.md`, `agents/briefs/full/BRIEF.md`, `agents/briefs/full/LOOKS.md`, `agents/briefs/full/MENUS-OPEN.md`, `docs/08-troubleshooting.md`. All are in `$REPO`. Where they differ, this file wins.

## Rules that are never bent
- **Never open, unpack, list the contents of, decompile, search or quote `.class`, `.java` or `.kt` files of a Minecraft mod, and do not look at a mod's source on the web.** From a jar take only `assets/` and `data/`. What a machine does you learn from its guide book, lang file, data, configs, wiki pages and our measurements in `tracker/java/`.
- Push only by pull request to this project's own repositories (D-022); no original files in them; publish nothing anywhere else. Do not use the project's text or code in a web search. Do not open files with logins, tokens or keys (`accounts.json`, `auth.json`, `.env`, `~/.ssh`, `~/.t3`, `~/.pi`, `~/.claude`), no `sudo`, no Docker, no other project on this machine.
- Do not start the game, do not touch `~/.local/share/horizon*` (reading is fine), never `pkill`. Start no helpers.
- Never report something as done that you did not check. "Not checked" is a good answer; a wrong "same" costs a day.
- Work only in your family's folders. Something broken in another mod: write it in the reply.

## Start of each mod
1. `git status` and `git log -5` in its folder. There may be unfinished edits of a stopped helper: look at the diff, finish what is right, drop only what does not build, and commit that first.
2. Make sure the folder equals the installed package (`BRIEF.md` says where), or is newer.
3. Read `tracker/ours/<namespace>.md` (what our running game did differently), `tracker/java/<namespace>.json` (measured original), `tracker/looks/<namespace>.md`, `tracker/coverage/<namespace>.md`.

## The checklist (put it in the mod's `FULL.md`, one line each: `check | result | how checked`)
1. **There:** every block, item, fluid and creature of the original exists, has its name, and can be got the way ATM10 makes it.
2. **Looks:** original model, texture, connections, lit/active state, moving parts, contents, item icon in the hand and in the inventory.
3. **Menus:** open on the same click; same window size, same picture, slots at the measured places, every button, tab, bar, gauge and tooltip there and working; nothing drawn twice or outside; state kept after saving.
4. **Function:** input to output with the right recipes, times, energy use, tank and slot sizes, upgrades, ATM10's config values.
5. **Import/export:** side configuration, auto-eject, redstone modes; hoppers, pipes and cables of other mods in and out; what happens when full.
6. **Hotkeys and mouse:** every key binding of the original (lang file: `key.*`), scroll and sneak actions, wrench and other tools.
7. **Display:** tooltips on items, overlays, Jade/JEI information, chat messages, particles, sounds.
8. **Survives:** saved and opened again nothing is lost; broken blocks drop what the original drops with their contents.
9. **Speed:** idle machines do nothing; nothing is drawn every frame that can be built once with the chunk (`add_section_geometry`); a block entity draws per frame only what really moves, and only when near; no allocation per frame. **The last build lost 200 FPS to new drawing code, so look for this in your mods first.**

For each point write a test where a test is possible (menu ids and slot places against `tracker/java`, recipe results, transfers, save and load). `result` is `same`, `differs: ...`, `missing: ...` or `impossible: <missing Horizon call>`.

## How to finish a mod
Tests, build, `check`, `audit_locks.py`, `python3 -I scripts/check_menus.py` green; then `python3 scripts/server/pack-mod.py <folder> $HOME/horizon/pending`. If it says NOT PACKED, repair that. Commit in the mod's folder after every green step (`git add <your files>`, message ends with `Co-Authored-By: Claude Code <noreply@anthropic.com>`). Remove its `target/` afterwards. Then the next mod.

`export CARGO_BUILD_JOBS=2`, one build at a time, wait while `free -g` shows less than 3 GB available. Compilers may pause for minutes: a gate lets three run at once. That is not a hang.

## When you may hand back
Not after the first green build, and not with "partly" or "not checked" lines you could still work on: those are your to-do list. Go on until every line is "same" or "impossible: <call>", or your context is nearly full.
Mistakes already made (2026-12-25): the window made wider to fit a side panel (moves the whole menu; the window keeps the original's size, panels are drawn outside it with `screen_exclusion_areas`); tooltip areas guessed instead of taken from the drawn rectangle; a unit or word not taken from the jar's `en_us.json`.
A test loosened so that it passes when its data is missing (never do that: make the data available). A menu file added under another name that nothing opens: a file is no fix, follow the click through the code. "No time left in this session": there is no time limit, go on.
**`keep()` is not free:** kept vertices are copied and sent to the graphics card in every frame. What stands still belongs in `add_section_geometry`; whole models are cheapest with `draw.model` WITHOUT `keep()` and without `spin()` in the same block (the graphics card draws all copies at once): turn them with `rotate_about(axis, animation_time() * speed, pivot)`.
**A mod that needs other mods** ("cannot find module or crate `mekanism`"): `python3 "$REPO/scripts/server/addon-check.py" <folder> [cargo arguments]`.

## Final reply (max 40 lines)
Per mod: the nine checks with same / differs / missing / impossible; what you changed; what is packed; what you did not get to; three clicks the lead should try, with the expected result.

**"Java opens no menu" in tracker/java means: not in a freshly placed, single block.** Multiblock parts (crafting storages, quantum computer, reactor casings, IE machines) open their menu when the structure is formed. Never delete their menu files; make the click open nothing only while the block is not formed. Never delete or weaken an existing assertion.

## Compiling: `rcargo` instead of `cargo` (since 2026-12-25 20:50)
`~/horizon/bin/rcargo test --lib --quiet`, `rcargo clippy --all-targets -- -D warnings`, `rcargo check`: the same as cargo, started in the mod's folder, it compiles on this server (the rented machine is gone since 2026-12-26). Use `cargo` only for what rcargo cannot do (`cargo horizon-mod build` and `check` before packing: once at the end). `scripts/server/addon-check.py` uses rcargo by itself. Tests that read files find `tracker/` and `scripts/` there too. Do not delete `target/` on the way, only at the very end.
**World fluids:** `WorldFluid.bucket_item` and `.flowing` are full ids (`"mymod:my_bucket"`). Without a namespace the game refuses to start; left unset the bucket is called `<fluid id>_bucket`, which is wrong when the fluid's id ends in `_source`. Keep `items/` and `models/item/` files of the bucket (example: `mods-src/_upstream/justdirethings/assets/justdirethings/items/refined_t2_fluid_bucket.json`).

**"Impossible" and "does not exist" were wrong four times on 2026-12-25** (mob effects, key bindings that open menus, items of other mods, a formed model). Before you write either: (1) `ls -d mods-src/*/data/*/horizon/* mods-src/_upstream/*/data/*/horizon/* | xargs -n1 basename | sort | uniq -c` shows every kind of thing a data file can declare (mob_effect, entity types, menus, fluids...), (2) `grep -l <word> mods-src/*/src/*.rs mods-src/_upstream/*/src/*.rs` shows which of our mods already does it, (3) `ls mods-src/<other>/data/<other>/horizon/{item,block}` shows whether an item exists. Name what you searched in FULL.md.
**Pictures of block and item models belong in `textures/block/` or `textures/item/`**, as RGBA: Powah's reactor used `textures/model/tile/...` and was purple in the hand and invisible in the world, with all tests green.
**What the client draws comes from `block_entity_update_tag`: call `host.block_entity_sync(pos)` when it changes** (state changed, part added), not every tick. Without it the player sees the first state for ever.

## Seen in the picture comparison (2026-12-25 21:45): right slots are not a right window
In eight of eight mods all slots were at the right place and all tests green, but the windows around them were home-made. Check with your eyes: `tracker/ours/sheets/<mod>/{menu,world}*.png` (left original, right ours; you can read images; made by `look-sheets <mod>` from the lead's tour).
- Draw nothing the original does not draw: no title or "Inventory" label where the original has none, no explaining tooltip, no FE number as text over slots (it belongs into the bar's tooltip), no home-made button where the original has a list, slider or text field.
- Never leave out what the original draws when EMPTY: frames of energy bars and tanks, scale lines, ghost pictures in empty slots, redstone button, flame, labels in front of rows, smaller fonts.
- A model that is not a full cube with a full-cube template hides the floor under it (one looks into the depth): `"properties": {"occludes": false}` in the block JSON plus the original's shape. `scripts/check_holes.py <regex>` lists them.
- Blocks placed by command must have the original's default direction (default_state).
- A few of the original's world pictures are one block late: if a picture shows a clearly different block, the assets decide.
- **Never start a game** (hz-start, horizon-launcher play): one helper did at 22:23 and took the control from the running tour. Only the lead does.
- Never search with find or grep from `/`, `~` or `../../..`: such searches ran for 12 minutes and slowed everybody.
- creative_tab JSON knows only title, icon, items, before, after: any other field and the engine leaves the WHOLE mod out and does not start (Ender IO 22:06, `entries`).
- **The local `cargo horizon-mod check` / `check --uses` is OLDER than the engine we build for.** It wrongly refuses `player_equipment` in menu JSON and `{"id", "components"}` items in a creative tab, the entity templates `minecraft:phantom` and `minecraft:shulker`, and `shapes_from_block_entity` in block JSON. All are right and in use: never delete a field because only this tool complains; if the packed mod was in the game before with that field, it is right. (22:12: conduit types and armour slots were deleted for this reason and had to be put back.)
- Textures: `textures/gui/x.png` is drawn as `<mod>:gui/x`. Without `gui/` nothing is drawn and nothing complains (Iron Furnaces).
- Under a screen opened with `mod_screen_open_over_menu`, `screen_extra_data()` and `screen_pos()` answer None: keep the position before opening.
- Measure places in the original's menu pictures (GUI scale 2; `scripts/find_sprite.py` finds a texture part exactly), do not estimate. A title, bar or flame drawn at a guessed place is refused.
- `block_entity_part(&type, P)` attaches P's block half to the blocks of that type too. `block_part(block, P)` on the same block again: "attached twice", the game does not start (22:31, forbidden_arcanus and ars_nouveau). `scripts/check_parts.py <mod>` hints at it.
- **Before measuring a window: some mods ship its exact layout as data** in the jar (allowed): RFTools family and XNet `assets/<mod>/gui/*.gui` (size, slots, every widget with place, options, tooltips); AE2 and all its add-ons (ExtendedAE, AdvancedAE, ae2wtlib, MEGA, expandedae, ae2ct, merequester, appflux, appmek) `assets/<mod>/screens/*.json`; MineColonies, Structurize, multipiston `assets/<mod>/gui/*.xml`. Take the numbers from there.
- Never change the line `horizon = "..."` in horizon-mod.toml (the engine version the mod is written for): 22:51 that stopped the build of the whole pack (createaddition).
- `block_entity_type("minecraft:...")` stops the start ("unowned namespace"): for a block with a vanilla template that has its own block entity (chest, barrel, furnace) use `block_entity_part_on_block(block_key, part)`.
- **A stack cannot hold zero**: `set_count(0)` returns an error and leaves the count as it was. `let _ = stack.set_count(left)` with left = 0 DOUBLES the item (Clibano shift-click, Mekanism laser, EI feeder: all found 2026-12-25). Set the slot to None instead. For shift-click write `menu_slot_rules` (may_place) and leave the routing to the game.
- `pre_remove_side_effects` that gives `entity.items` on a block with `block_container` drops everything TWICE unless `block_container_keeps_contents(&key)` is declared (Apotheosis, Apothic Enchanting: 7 in, 14 back). `drop-test <block>` counts it in the game. A result shown before it is paid for (crafting tables) must not drop at all.
- **Paths of config files start with the mod's own folder**: `host.config_files()` gives `skyblockbuilder/templates.json5`, while `data_files()` and `world_data_files()` leave the mod's name out. Skyblock Builder found neither its settings nor its island because of that, with all tests green.
- `config_loading` runs once for EVERY mod that has a config (26 times at one start), not once: clear what you collected before you read again.
- A block's id in registration code comes with or without the mod's name (`extendedcrafting:basic_table` or `basic_table`): look which one a list uses before you compare (the tables stayed doubled after their "fix" because of it).
- **No library of your own in Cargo.toml** (`serde_json = "1"` ...): the build then leaves the WHOLE mod out with one quiet line (excessive_utilities was never in the game). Use `mod_api::serde_json`.
- Loot tables: `minecraft:time_check` needs `"clock": "minecraft:overworld"`; an entry or function kind of a library we do not have (`aaron:item_stack`) stops EVERY world. `scripts/server/check_loot.py` finds them (runs in the build).
- **A recipe type must be registered** (`registrar.register_recipe_type(kind)` and, for our own JSON, `register_raw_recipe_serializer(kind, kind)`): otherwise `recipes_of_type` answers nothing in the game, while all tests are green. Write the test of `mods-src/excessive_utilities/src/support.rs` `kind_tests` for your mod. The lead asks the running game: `scripts/server/type-ask.py`.
- What an item keeps (charge, content, bound creature) belongs into the component the ORIGINAL uses, by name: recipes of the pack ask for it (`powah:battery_nitro[powah:energy_stored=...]` could never be made).
- **Ingredient text**: `host.recipe_ingredient` reads only `"id"`, `"#tag"` or a list of them. The original's `{"item": ..}`/`{"tag": ..}` gives None: convert first (`mods-src/excessive_utilities/src/support.rs` `ingredient_text`).
- Sky above a solid block: ask `can_see_sky` at `pos.y + 1`; its own place is always dark.
- While a block entity ticks, `host.block_entity(its own pos)` answers None: read `event.entity`, and never take None for "the block is gone".
- A block that looks thinner than a cube needs `shapes` (and `"occludes": false`): `scripts/shapes_from_models.py <mod folder> [--apply]`.
- A click on a BLOCK is `BlockPart::use_item_on` / `use_without_item`. `ItemPart::use_on` is only asked for the item in the HAND: hung on the block's own item it never fires (Ex Deorum: sieve, barrel, crucible dead, tests green). Buckets: `mod_api::fluid_util::interact_with_fluid_handler`.
- `BlockEntityTickReply::Unchanged` THROWS AWAY everything the tick wrote into `event.entity` (nbt, items, data). A timer or progress needs `Changed` (or no reply), or read the world's clock instead of counting. `scripts/check_replies.py` lists places to read.
- Numbers in recipe files may be written `1.0`: `as_i64()` answers None for that and the recipe disappears silently (22 of 26 hammer recipes). Read `as_f64()` and floor. Write a test that parses EVERY shipped recipe file of your types (`every_shipped_recipe_of_ours_can_be_read` in mods-src/exdeorum/src/rules.rs). `scripts/check_float_ints.py`.
- While a block ticks, energy is read and written in its own nbt (`energy`), not through `level.capability(ENERGY, own pos)`: that answers nothing or is undone by the write-back. `ItemStack::new(item, count - 1).expect(..)` PANICS on the last piece and takes the server down, and drops components: use `stack.shrink(n)` (None when empty). Before a result is put down: is the slot free or the same item with room? (extendedcrafting: use_up, fits, put in src/machines.rs)
