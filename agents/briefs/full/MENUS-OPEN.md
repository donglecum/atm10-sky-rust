# Menus that do not open (measured in our running game, 2026-12-25 00:45)

The whole pack ran and every machine was placed and used with an empty hand; `tracker/ours/<mod>.md` says for each block what the original opens and what ours does. Mekanism (154 of 154), Refined Storage, Powah, PneumaticCraft, Just Dire Things and Iron Furnaces answer as the original. The others below do not.

**The cause in most cases: the menu type was never declared to the game.** A block container's `menu: Some("ns:name")` (and every menu opened by code) needs `data/<ns>/horizon/menu/<name>.json` with `slots` equal to the container's slot count (and `data_slots`), otherwise the click does nothing and nothing is logged. industrialforegoing, actuallyadditions and extendedae have not one menu file. One menu type has ONE slot count: machines with different counts need one menu type per count (see mods-src/_upstream/modern_industrialization `m{slots}` or mekanism's 85 files). A menu needs 1 to 256 slots.

Other causes seen: the hook that opens it answers too late (another handler took the click), the open happens only when the block was placed by hand (state saved at placement is missing after /setblock: fall back to defaults), the menu's `screen`/`menu_screen` is missing.

What to do per mod: add a test that walks every block with a menu: its menu id has a JSON file and the counts are equal; every block of `tracker/java/<mod>.json` with `menu` set has a menu here, and with `menu: null` has none **when the original really opens none** (multiblock parts before they are formed, cables, drawers). Java measured with /setblock and an empty hand: a waystone or a pipe that needs a state or a tool first shows as null there; keep ours if the original's guide says so.
