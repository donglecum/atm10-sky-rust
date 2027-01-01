# Bugs

Every bug anyone finds, in our ports, in upstream ports we use, in Horizon, or in its tools. **Search before adding.**
Never delete an entry; move it to Fixed with the fix.

## How to add one

Copy the template to the top of **Open**. Use the next free id (`BUG-0001`, `BUG-0002`, ...).

```markdown
### BUG-XXXX: <one-line symptom>
- Found: YYYY-MM-DD by <agent/model or human>
- Component: <our port <mod_id> | upstream port <registry id> | horizon (game) | horizon-port-pack | launcher | our scripts/docs>
- Horizon build: <nightly-YYYY-MM-DD-sha or commit>
- Severity: crash | wrong behaviour | cosmetic | performance | docs
- Steps to reproduce:
  1. ...
- Expected (with evidence tag): ...
- Actual: ... (paste the exact error/log lines)
- Suspected cause: ... (or "unknown")
- Status: open | investigating | fix-in-progress (card) | blocked (why) | reported upstream (<URL>)
- Links: PORT.md row B<n>, task card, issue URL
```

Rules: exact error text, not a paraphrase. One bug per entry. If the bug is in Horizon itself or someone else's
port, draft the upstream report in the entry. The human posts it (docs/09).

## Open

### BUG-0029 (unconfirmed): Mekanism cable does not fill an energy cube behind it
- Reported 2026-12-31 on 4d72ee1 by the Excessive Utilities helper (its NOTES.md, "Other mods' behaviour seen"): an ultimate universal cable powered a smelter, but an ultimate energy cube behind the cable got nothing. Generator straight into the cube works. No log or cube direction recorded.
- Check first which side of the cube touched the cable: the front gives power and may refuse it in the original too. Test all six sides, cable into cube and cube into cable.
- Same report: a Powah cable works between Powah cells but takes nothing from another mod's block. Compare with the original before calling it a bug.
- 2026-12-31, full Sky pack, Basic cube at default sides, ultimate universal cable from a power source: side +z got 40,000 FE, top 1,600, sides +x, -x, -z nothing; a Powah nitro cable gave nothing on any side (`~/horizon/work/night/star/out/result.txt`). With the Mekanism helper, who measures the original's sides.

### BUG-0028 (fixed and staged 2026-12-31, close after the next full Sky pack): PneumaticCraft filled buckets never load into tanks and compressors
- Seen 2026-12-30 on 4d72ee1: a filled bucket did nothing unless an empty bucket already lay in the second slot.
- Fix: pneumaticcraft 85db12b. Played there: compressors, four tanks, lamp, hoppers, reopen; 79 checks passed.
- Held back: the same commit's new pressure chamber drops item data (names, enchantments) on the way in and has no code that returns its contents when the valve is broken. Found by reading the diff, not seen in the game. Back with the helper.
- 2026-12-31: f02b905 and 360d650 keep every component on the way in and give the contents back when a wall or the valve is broken; 31 checks played (named, enchanted, damaged sword), nothing lost or doubled.

### BUG-0027 (closed 2026-12-31: full Sky pack `native-4d72ee1-770ee6df01d6`, new world, no false award at join): New Sky players earn two Mekanism advancements without the gear
- Observed on 4d72ee1 in ~/horizon/work/atm-startup04/out/game-s1.log lines 667-668. Tasty Paste and True Dedication appear at join.
- Cause: the game skips item predicates it does not know, so any item passed. Fix: mekanism 9398e93 awards both from code, only for a full paste canteen or the fully upgraded suit and tool.
- Played 2026-12-30 on 4d72ee1 in a small test game: no award for a fresh join, a book, or a canteen or suit just short; awarded for the real thing. Close after the next full Sky pack shows no award at join.
- Players who already got the two false awards keep them.

### BUG-0026: More Red soldering table extra stacks and hidden shift-clicks (fixed in pending)
- Fixed 2026-12-30 by 6c11453. The empty container list shifted the display by one slot. Shift-click could actually store items in the hidden slot. Size on each load (BUG-0007) and refuse insertion.
- played: 4d72ee1 isolated More Red, MR-DUP-03. Before 14/31 checks passed. After 39/39 including save and reload, hopper, full inventory and break drops. See ~/horizon/work/sky-morered-ss/out/fix.log.
- Shift-click now does nothing. Old hidden stacks remain untested after upgrade. Check the full pack and multiplayer separately.
- Earlier reproduction on fe2aeab in MR-DUP-02. See ~/horizon/work/sky-morered-dup/compare.png.

### BUG-0025 (closed 2026-12-31: Allthemodium ore dug by hand in survival in the full Sky pack, one drop, one tool wear): Three Allthemodium ores do not break in Sky survival
- Found 2026-12-30 on Horizon 4d72ee1 in atm-startup04-12301943. Wrong behaviour, progression blocker.
- observed: Allthemodium, Vibranium and Unobtainium ores remained after 600 ticks each with tiered picks. Stone broke in 5 ticks. See mods-src/allthemodium/NOTES.md card 04 and ~/horizon/work/atm-startup04/ore.sh.
- data: the original labels ores player mineable only. Assembly copies hardness -1.0 from final/blocks.json. Measure original player timing and drops before changing the rule.
- Fix: allthemodium 50ded12. The ores stay unbreakable for machines; players dig them at the speed measured in Java (speed/500 a tick with the right tool, speed/3000 with a wrong one, no drop). Played on 4d72ee1 in a copy of the card 04 Sky profile: five ores, tool levels, Silk Touch, Fortune, Haste, a Create drill, save and reopen.
- Watch: once, the first ore dug after reopening a world broke without a drop or tool wear. Four repeats dropped normally. Cause unknown.

### BUG-0022: Pipez: after Submit in the filter editor the inventory can be drawn in the wrong rows
- Mod: `pipez` 87b30b97 (0c780be) on 4d72ee1. Seen in pipez-08, 09 and 10.
- Only the picture is wrong: `/data get` shows every item unmoved, and opening any menu again clears it. Cause unknown.
- Proof: `mods-src/pipez/evidence/pipez-10/README.md`, `extract-after-submit.png`. Next: compare the slot count of the menu that is replaced in place with the new one (BUG-0007 is similar).

### BUG-0023 (tool fixed): `scripts/add_entity_rows.py` could switch a mod off on the PC
- It put `mod entity_rows;` between `#[cfg(test)]` and `mod tests;`, so the module was missing in a normal build and the launcher left `happyhallows` out. Now it goes before the attribute lines. No other package had the fault (all 239 checked).

### BUG-0017 (resolved for FindMe) FindMe is omitted when the Sky launcher builds
- Follow-up on 4d72ee1. The successful build in ~/horizon/work/sky-controls/batch5-build.log compiled FindMe and Utilitarian. The deployment package retained uses.json and omitted dev dependencies. Pending and the installed test copy match byte for byte. Package check and fits passed.
- 2026-12-28. Source pin fe2aeab, Sky runtime 4d72ee1, throwaway instance sky-controls-port. Native build exits successfully after checking zero remaining mods.
- The first package lacked uses.json. The second reported a local Config literal as an SDK incompatibility. Renaming the local type fixed the SDK check. The third build still omitted FindMe after native.pins.
- Future review only. Cosmetic Armor needed a deployment copy cleaned with scripts/server/clean-cargo.py to remove dev dependencies. This has not been tested on FindMe.
- Three attempts reached. See mods-src/findme/NOTES.md and ~/horizon/work/sky-controls/findme-third-native.log. The package is out of pending. No in-game proof.


### BUG-0009: Five registry natives answer other mods' commands
- Found: 2026-12-20 (audit `mods-src/_relink2/AUDIT.md`); confirmed in game 2026-12-23 by agent Opus 5.6 on home server (atm10-native)
- Component: upstream ports naturesaura, justdirethings, pocketstorage, toolbelt, universalgrid (dimstorage already patched, D-015)
- Horizon build: nightly-2026-12-13-7ec3f5b
- Severity: wrong behaviour
- Steps: atm10-native, `/productivebees bees` -> `usage: /naturesaura aura|spot|altar|altar-build|drain ...`
- Cause: `run_mod_command` does not check the command's root before replying and cancelling.
- Status: fixed 2026-12-23 with local patches (D-017).

### BUG-0008: A mod's blockless menu is not reachable in the call that opens it, nor from a payload handler
- Found: 2026-12-19 by agent Opus 5.5 on home server (port-test), our port rechiseled
- Component: horizon (game)
- Horizon build: nightly-2026-12-13-7ec3f5b
- Severity: wrong behaviour (worked around)
- Steps: in `ItemPart::use_item`, `player.open_mod_menu(..)` returns `Ok(Some(window))`; right after it,
  `host.menu(uuid, window)` and `player.container_menu(host)` both return `None`. From an `IPayloadHandler`
  (`context.server_host()`), `host.menu(uuid, window)` also returns `None` while the menu is open. In the next
  `server_tick`, `host.menu(uuid, window)` finds it.
- Workaround: defer menu work to `server_tick` (rechiseled: pending restore + queued screen actions).
- Status: open (not reported upstream).

### BUG-0007: An empty mod container opens over 0 slots after a reload (hotbar shown twice)
- Found: 2026-12-19 by agent Opus 5.5 on home server (port-test)
- Component: horizon (game) + our ports mcwfurnitures, handcrafted, cookingforblockheads
- Horizon build: nightly-2026-12-13-7ec3f5b
- Severity: wrong behaviour
- Steps: place a Handcrafted cupboard, open it (fine), quit and reload, open it again while empty: the player
  inventory rows are shifted (hotbar drawn in the top inventory row and again at the bottom).
- Cause: the engine writes the padded item list back only when `block_entity_tick` answers `Changed`; an empty
  container saves no `Items`, so after each load its list is empty again. Our ports marked "sized" in saved NBT,
  so they never re-sized after a load.
- Fix (ours): `ports/_shared/sizing.rs`: the marker holds the game time of the load it was written in, reset in
  `server_about_to_start`. Applied to mcwfurnitures, handcrafted, cookingforblockheads; played after reload: rows correct.
- Status: worked around in our ports (engine behaviour not reported upstream).

### BUG-0006: `Host::recipes_of_type` returns an empty list if any one recipe cannot be converted
- Found: 2026-12-19 by agent Flash (cookingforblockheads fix task), confirmed in game by agent Opus 5.5
- Component: horizon (game) mod API
- Horizon build: nightly-2026-12-13-7ec3f5b
- Severity: wrong behaviour
- Steps: on port-test (~45 mods), `recipes_of_type("minecraft:crafting")` comes back empty, silently; the Cooking
  for Blockheads table listed no recipes, not even bread.
- Cause: the host glue converts the whole table with `try_into_api().unwrap_or_default()`; one unrepresentable
  result stack (unknown item key, count 0, refused component) empties the whole list. Upstream HEAD now skips the
  bad recipe ("recipes_of_type: skipping unrepresentable recipe"), so fixed after our pin.
- Workaround: cookingforblockheads ships a table of the vanilla food recipes and merges the game's tables when
  they convert. Other ports that read recipe tables (JEI, Polymorph, Crafting Tweaks...) may see empty lists too.
- Status: fixed upstream after 7ec3f5b; re-check when moving the pin.

### BUG-0005: Single player: player-scoped mod attachments are lost when you quit and reload (FTB Essentials homes vanish)
- Found: 2026-12-19 by agent Opus 5.5 (lead) on home server; root cause by a agent Flash agent (waystones round 4)
- Component: Horizon engine (single-player owner save path) + our ports that keep per-player state in attachments
- Horizon build: nightly-2026-12-13-7ec3f5b
- Severity: major (homes, waystone activations, /back history forgotten after every restart)
- Steps: port-test, `/sethome hometest` -> "Home set!"; `horizon-ctl quit`; start the same world; `/home hometest` -> "Home not found!".
- Cause: the owner's player file is saved from `player_state.attachments`, which is the empty outer map between guest turns (`lan/mod.rs::save_guest` -> `playerdata::save_owner_live`, `turns.rs`, `attachment_slot`). World data files (`world_data_files().write`) are written at once and survive.
- Fix (ours): mirror per-player state to a world data file (`horizon-mod-data/<mod>/players.dat`) and heal the attachment from it. Waystones played (activations survive). FTB Essentials played 2026-12-19: home set, quit, restart -> `/listhomes` shows it, cooldown kept. Polymorph, TrashSlot, Nether Portal Fix built with the same fix (not replayed). Installed. Upstream report: ask the human first.
- Status: worked around

### BUG-0003: ATM10 Community: wasm JEI (jei_horizon 0.4.9) is stopped by the game at load (worked around)
- Found: 2026-12-18 by agent Opus 5.5 on home server
- Component: upstream port jei_horizon (wasm) + Horizon's wasm time budget
- Horizon build: nightly-2026-12-13-7ec3f5b
- Severity: major (no JEI in the pack)
- Steps: atm10-community with jei_horizon on, start a world. Log: `wasm mod libjei_horizon.so stopped its group: Hook, depth 1, active epoch budget 100: epoch deadline: the call ran past its budget of 100 ticks (about 100 ms)`.
- Cause: every wasm hook call has a fixed 100 ms budget (`horizon-mod-wasm/src/runtime.rs`; registration gets 30 s). Indexing ~10k items in one hook call is too slow; the mod is then stopped for the session.
- Fix: native JEI (jei_hzn) relinked to 7ec3f5b, installed, works (2026-12-18). jei_horizon turned off. Lesson for our own wasm mods: never do whole-registry/whole-book work in one hook call (DESIGN.md of ftbquests).
- Status: open


### BUG-0002: ATM10 Community: many items have no hover text and missing textures in the creative menu
- Found: 2026-12-18 by human (play-test), logged by agent Opus 5.5
- Component: upstream ports (many; not yet split per mod)
- Horizon build: nightly-2026-12-13-7ec3f5b, native build native-7ec3f5b-e1678ae7eee4
- Severity: cosmetic
- Steps to reproduce: 1. Play ATM10 Community. 2. Open the creative inventory, browse mod tabs, hover items.
- Expected: textures and item names/descriptions like the Java mods (vanilla: every item has a name tooltip).
- Actual: some items show the missing texture; hovering shows no description.
- Cause (2026-12-18, `tracker/ASSET-AUDIT.md`, `scripts/audit_assets.py`): 177 of 5,399 items: 137 in 11 mods use the old 1.21.1 `models/item` layout with no 26.3 `items/<id>.json` (mekanism 100); 10 have no model; 23 broken model/texture refs; 21 missing en_us names. Almost all fixable locally.
- Fix: resource pack `packs/atm10-community-fixes.zip` (made by `scripts/make_fix_pack.py`; no mod file edited), installed and on in atm10-community on the PC and home server. Audit with the pack (`audit_assets.py --pack`): 197 -> 11. played:7ec3f5b 2026-12-18 home server (agent): mekanism circuit/energy cube/cable, refinedstorage 4k disk/16k part, chemical crystallizer, purifier, brown wall mushroom, keypad door all draw real textures and names.
- Left: 5 regions_unexplored textures and 6 chipped pumpkin/lantern models missing even in the ATM10 jars.
- Status: mostly fixed (11 items left)

### BUG-0001: ATM10 Community: ~40 vanilla tags fail to load (logs, axes, pickaxes, shovels, mineable/axe, blocks_motion...)
- Found: 2026-12-18 by agent Opus 5.5 (reading the play-test log)
- Component: horizon (game) tag loading, or upstream ports' packaging (unknown yet)
- Horizon build: nightly-2026-12-13-7ec3f5b, native build native-7ec3f5b-e1678ae7eee4
- Severity: wrong behaviour (vanilla gameplay: axes/pickaxes/shovels likely lose their mining speed bonus, tool
  enchanting tags, leaf decay near logs, suffocation/motion-blocking tags)
- Steps to reproduce: 1. Start a world in ATM10 Community. 2. Read `%APPDATA%\horizon\instances\atm10-community\logs\latest.log`.
- Expected (vanilla:): vanilla tags load; a mod's extra entries never break them.
- Actual (exact lines, 200 such errors, 38 distinct tags):
  `[Server data preload/ERROR]: Couldn't load tag minecraft:logs as it is missing following references: #minecraft:logs_that_burn, #regions_unexplored:brimwood_logs, #regions_unexplored:cobalt_logs, ...`
  `Couldn't load tag minecraft:logs_that_burn as it is missing following references: #deeperdarker:echo_logs, #regions_unexplored:branches, ...`
  `Couldn't load tag minecraft:pickaxes as it is missing following references: #c:tools/paxel`
  `Couldn't load tag minecraft:signs as it is missing following references: #farmersdelight:canvas_signs`
  `Couldn't load tag minecraft:mineable/axe as it is missing following references: ... #bibliocraft:bookcases, ... #deeperdarker:echo_logs ...`
- Facts so far: the referenced tags **do exist** in the installed packages
  (`regions_unexplored.hmod: data/regions_unexplored/tags/block/bamboo_logs.json`, `deeperdarker.hmod: data/deeperdarker/tags/block/echo_logs.json`,
  `mekanismtools.hmod: data/c/tags/item/tools/paxel.json`, `farmersdelight.hmod: data/farmersdelight/tags/item/canvas_signs.json`,
  `bibliocraft.hmod: data/bibliocraft/tags/block/bookcases.json`). The error comes from
  `REFS/horizon/crates/horizon-world/src/tag_layers/resolve.rs` (~line 75): a `#child` counts as missing when it's **not
  in the tag index at all** or failed to build. The child tags log no failure of their own, so they are probably
  not indexed: these mods' own-namespace tags may not be loaded by the server's tag layer (packaging or loader).
  Mods' `data/minecraft/tags/...` additions *are* seen. Note: entries are `required` (no `"required": false`), so one
  missing child drops the whole vanilla tag and everything that includes it (docs/08 content table).
- Next steps: (1) reproduce with ONE mod (e.g. regions_unexplored alone in Port Test) to see if it's per-mod or a
  Horizon loader bug; (2) compare native vs content mods; (3) search horizon issues for the error text.
  Workaround if per-mod: turn that mod off, or locally patch its `data/minecraft/tags` entries to `"required": false`.
- **Update 2026-12-18 (agent, home server headless):** reproduced with `regions_unexplored` ALONE (46 tag errors). It is
  **known upstream: horizon-rust/horizon#24797** ("Synced item tags read only data/minecraft, so a vanilla tag that
  references a mod's own tag fails to load"), new in nightly 7ec3f5b, **closed 2026-12-15** (fixed after our build).
  The errors come from the *synced* tag copy (`SyncData::synced_tag_entries`, what LAN guests/clients get), not the
  server's own tags. Measured: oak log with bare hand **61 ticks**, with iron axe **10 ticks** (vanilla-normal), so
  server-side mining tags work. Remaining effect: LAN guests / client-side tag uses may miss these tags.
- Severity (revised): cosmetic/log noise for single-player; possible client-side gaps.
- Status: known upstream, fixed after 7ec3f5b. Action: when a newer nightly is out and our ports are moved to it,
  re-check the log; then move this to Fixed.


## Fixed

### BUG-0024 Sky combined test pack lost 100 block drops
- Found 2026-12-30 on 4d72ee1. Our pack scripts. Wrong behaviour.
- Place geore:budding_silver and run /loot spawn 3012 131 3000 mine 3012 130 3000 minecraft:diamond_pickaxe at its position.
- Expected one block from Sky georedrop.js. Actual “Block Budding Silver GeOre has no loot table”.
- Fixed the stale item check in 258e923. Convert the generated overlay before applying it again. Validate block data before sync writes anything.
- Played on Windows. All 100 missing tables now drop the right item and count. See mods-src/skypack/PORT.md B1 and ~/horizon/work/sky-combined/drops.out.

### BUG-0021 Sky spawn template skips 96 Chipped blocks
- Fixed on 4d72ee1 with Chipped 2a8bfa9. All 7769 blocks placed. Ordinary rendered launch loaded 24583 layers at 64 px in 13 arrays with zero overflow warnings. All eight restored variants visible in ~/horizon/shots/chipped-c2-normal-row.png. Automated --control still needs F3+T.
- 2026-12-29. On 4d72ee1 the automated --control launch loaded 16384 layers at 128 px before GPU selection. F3+T then loaded 24583 at 64 px and all six checkerboards cleared with the same package. See ~/horizon/work/chipped-c2/controlled2-after-reload.log and ~/horizon/shots/chipped-c2-{before,after}-wide.png. Ordinary launch still needs verification.
- 2026-12-29. Chipped 2a8bfa9 on 4d72ee1 placed 7769 of 7769 and survived reload. Six variants still show missing textures. The log reports 16384 layers before GPU selection. Test resource loading after adapter initialization.
- 2026-12-29, full Sky profile on 4d72ee1, seed 424242. Expected 7769 blocks from spawn.snbt. Observed 7673 placed, 96 unknown, 0 failed. Eight missing Chipped IDs are listed in Skyblock Builder NOTES.md. Check atlas capacity and assets before restoring them.

### BUG-0020 Full Ex Deorum crucible shows false cobblestone loss
- Fixed by 750cf75 on 4d72ee1. Client and server both held four after clicks five and six, save and reload. Tested and staged a47e8103.
- 2026-12-29, 4d72ee1, bc32282b. Survival, porcelain crucible above torch. Use eight cobblestones and click six times. Four fit.
- Expected from original 3.12: four remain. Server and save have four. Client shows two even after opening inventory, waiting 20 ticks and saving. World reload restores four on screen.
- Evidence in ~/horizon/work/sky-agent-exdeorum/exdeorum-02-verify/inventory-after-wait20.json. Investigate client prediction.


### BUG-0019 Sky loads the base ATM10 quest book
- Fixed by 8c0e1ff. Disposable Sky sync used 76003c64. The book loaded with 3910 quests on both launches, starter rewards paid once. Verify the separate generator override before live rollout.
- 2026-12-29. Native 76003c64 passed the gates and reload test. Staged under pending/sky only. Keep open until sky_sync.py preserves the Sky book during pack assembly.
- 2026-12-29. Disposable full profile loaded the separate Sky build c85207e7 twice. Starter quests and repeat-claim protection worked. Keep open for release checks and integration.
- 2026-12-29, FTB Quests, 4d72ee1, wrong behaviour. In a fresh world in a disposable full Sky profile, run /ftbquests status and pick up an oak log.
- Expected from Sky chapter_1_starting_out.snbt: Starting Out on Overworld entry, then Punching Trees on pickup.
- Observed: 3/4249 then 4/4249 base quests. Sky IDs 7ADFD864139BF2F2, 145917B219D0D28D and 62C9E87ECD00CA84 were unknown. See ~/horizon/work/sky-quest-start/game-proof.log.
- The correct config is present. src/lib.rs loads the compiled book instead. Build a separate Sky package and recheck in a fresh world.


### BUG-0018 Skyblock Builder preset fails with unknown biome source
- Fixed in 092a1c9. Full disposable Sky profile on 4d72ee1 opened seed 424242 and reloaded without placing the island twice. Rebuild the native version after replacing the package. Staged c41ceac3. Missing decorations tracked separately as BUG-0021.
- 2026-12-29. Isolated 4d72ee1 seed 424242 opened with surface only. Spawn and reload passed, 23 biomes in 5249 chunks. 133 unknown blocks skipped. Keep open until full-profile verification of 092a1c9.
- 2026-12-29. On 4d72ee1 the test and Sky instances have identical Skyblock Builder packages. The no-stage generator looks up a biome source, but land is a biome mapper. Testing surface alone to use the staged generator with the same preset. Full pack unverified.
- 2026-12-28. Engine 4d72ee1, installed Skyblock Builder 0.1.0 and Sky GUIs 0.1.0 in sky-gui-test. IslandGui created from the sky-world.py preset stopped at unknown biome source skyblockbuilder:land before joining.
- GuiTest with ordinary terrain correctly rejected team creation. GuiVoid with an empty flat plains overworld and the Skyblock marker allowed team creation. This isolates GUI tests. The original preset remains unverified in the full pack.


### BUG-0014: A Refined Storage machine beside an RFTools Endergenic Generator crashes the world
- Found: 2026-12-23 by big-base.py. Component: horizon 7ec3f5b. `panicked: not implemented: LevelHost::state_property` (refinedstorage `block_signal`, asked by rftoolspower's `best_neighbor_signal`).
- Fix: upstream #24882 (2026-12-16), in our new pin fe2aeab.

### BUG-0010: Every launch recompiles most wasm mods (minutes of loading)
- Found: 2026-12-23 by agent Opus 5.6 on home server. Component: horizon (game) + the size of our pack.
- Cause: `horizon-mod-wasm/src/module_cache.rs` trims compiled wasm to 1 GiB at startup; each module is ~34 MB, so ~31 fit and the pack had 86.
- Fix: our 80 ports are built native (`scripts/server/to_native.py`, `build-native-pack.sh`). Only 5 community wasm mods stay on.

### BUG-0011: Every launch rebuilds the 1.7 GB unpacked mod content (~20 s, plus caches behind it)
- Found: 2026-12-23. Component: our port productivebees (horizon behaviour).
- Cause: if any mod registers a load condition, `mod_content/load_conditions.rs` puts the clock in the content stamp, so it is never reused. productivebees registered `bee_exists`, which no data file used any more.
- Fix: hook removed. **Do not register load conditions in our ports**; resolve them when the data is built.

### BUG-0012: Ars Nouveau stops when the player leaves the world
- Found: 2026-12-23 in the 2026-12-20 logs. Component: our port ars_nouveau.
- Cause: `player_leaving` held PLAYER_MANA through an `if let` body that calls `save_mirror`, which locks it again. Wasm: the mod stops. Native: the game would freeze.
- Fix: value taken out before the body. played: native, quit in 0.5 s, mana and glyphs kept after restart. `scripts/audit_locks.py` finds this pattern.

### BUG-0013: Iron Spikes (and Living Things air supply, Utilitarian ground damage) only work beside another mod
- Found: 2026-12-23. Component: our ports mob_grinding_utils, livingthings, utilitarian.
- Cause: they hook `entity_tick_pre` without `entity_tick_listened`.
- Fix: opt-in added to all three. played: spikes kill a cow. The other two are built, not played alone.

### BUG-0004 (not a bug): A huge orange quad is drawn on the HUD while Health Boost is active and Colorful Hearts is installed
- Found: 2026-12-19 by agent Opus 5.5 on home server (port-test)
- Component: Horizon (suspected: dynamic textures on the GUI atlas page vs mob-effect icon drawing) + colorfulhearts
- Horizon build: nightly-2026-12-13-7ec3f5b
- Severity: cosmetic, but very visible
- Steps: port-test with colorfulhearts on, survival, `/effect give @s minecraft:health_boost 60 1`, wait 10 s. A big flat
  orange quad (4 shades of #F87D23, ~90 GUI px) appears (right edge in one run, bottom-left in another).
- Not seen: same world without colorfulhearts (vanilla rows, no quad); colorfulhearts with max health 24 and no effect.
- Colorful Hearts' own draws are all 9x9 (agent verified + guard tests). Suspect the Health Boost effect icon is drawn
  with a wrong size/UV once a mod has created dynamic textures. Evidence: `~/hzn/colorfulhearts/reference/`
  (`giant-quad-health-boost.png`, `vanilla-health-boost.png`, `lead-play-2026-12-19.png`).
- 2026-12-19 later: NOT reproduced with ftbquests pictures loaded + Speed + Health Boost and no colorfulhearts (atm10-community). So it needs colorfulhearts + the Health Boost effect. Root-cause agent running.
- Status: open. Colorful Hearts kept OUT of atm10-community until fixed.
- Resolved 2026-12-19: it is the vanilla Health Boost effect swirl particle (`particle/effect_4.png` x effect colour #F87D23: the 4 measured colours match exactly), spawned inside the player box near the eye, so it can cover ~90 GUI px. Not caused by any mod. Colorful Hearts installed.


_(none yet)_

### BUG-0015 (open, small): Lootr's nine advancements never unlock
2026-12-24, pin fe2aeab. The advancement parser refuses trigger types it does not know and a mod cannot declare one, so `fix_advancements.py` turns them into `minecraft:impossible`. Loot itself works. Idea: grant them directly from the port's `opened()`.

### BUG-0016 (open, game bug): rare "Connection Lost: payload horizon:head_rotation_sync refused: NotNegotiated" when a world opens
2026-12-24, pin fe2aeab, seen once in ~25 starts (new world NORMAL1). The client reads the server's first head rotation message before its own payload epoch is set (`raw_payloads/incoming.rs` `classify`) and ends the session. Opening the world again works. `horizon_client_lib::raw_payloads` cannot be patched by a mixin (not in functions.json). Count further cases in `run-records/*/stderr.log` / `latest.log` before spending more on it.
