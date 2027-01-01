# Looks, menus and pipes: exactly as in the Java pack (2026-12-24, comes before every other gap)

The player opened our pack and said: "mekanism blocks dont look right, and alot of the menus in machines werent displayed right ... some objects look wrong compared to how they look in atm10 ... theres many pipe mods that work certain ways, and alot of machines have menus for import/export etc. **its VITAL that we are 1:1 copying mods exactly how they work from the java version.**"

The cause is measured: most of our mods draw home-made menus and simplified block models, and never ship the original's own pictures. **Home-made is wrong, however nice.** Same window size, same slot places, same buttons at the same place with the same picture, same tooltip words (the jar's en_us.json has them), same tabs, same side-configuration window.

## What you have to work from (all allowed: no code is read)
1. `tracker/looks/<namespace>.md`: per block and picture what differs from the original's files. `python3 -I scripts/looks.py <namespace>` counts again after you pack.
2. `tracker/java/<namespace>.json`: **measured in the running original**, per block: menu id, place of every slot (`slots` = [x, y] of the machine's own slots in GUI pixels, `player_slots` = first, last, count), energy buffer and what it takes per side, fluid tank sizes per side, item slots per side, all in a freshly placed block. Our numbers and slot places must be the same.
3. `tracker/java/shots/<namespace>/<block>.menu.png` and `<block>.world.png`: pictures of the original's menu and block (GUI scale 2: two picture pixels are one GUI pixel; the window is centred). Look at them with your image reader, compare with what your code draws. Items and menus the list does not have: ask in your reply, the lead makes the picture.
4. The jar in `~/.local/share/horizon/instances/reference-instance/mods/`: `assets/*/textures/gui/**` (the menu art itself), `models/**`, `blockstates/**`, `lang/en_us.json`, guide books, `config/`.

## State 2026-12-24, 22:15
- `tracker/java/<mod>.json` now holds, for nearly every machine mod, the **measured slot places** (`menu`, `slots`, `player_slots`): put yours exactly there, add a test that compares, no more guessing from pictures. The pictures (`shots/`) of the first run were shifted by a block and were thrown away; correct ones appear during the night.
- Helpers wrote "impossible: no block-entity renderer hook". **Wrong:** the block entity part's `block_entity_submit` (and `add_section_geometry` for things that stand still, built once with the chunk) draws anything: lids, contents, items, moving parts. See mods-src/_upstream/mekanism or bigreactors.
- A menu that shows flat rectangles: its pictures are missing from `assets/minecraft/atlases/gui.json` (`minecraft:single` or a directory source).
- `block_render_visibility` that hides a block hides its block entity's drawing too.
- An animated block picture costs one texture layer per frame: use the original's picture once with a tint instead of recoloured copies (`python3 -I scripts/layers.py`).
- New blocks without behaviour ("shells") do not count as done: list them as missing.

## Menus
- Ship the original's GUI pictures under their original names and draw them (`own_background: true`, `own_labels: true`, then `screen_draw` with the picture, `screen_click`, `screen_tooltip`, `screen_exclusion_areas` for tabs outside the window). GUI pictures are not block textures and do not count for the block texture limit.
- Slots exactly at the measured places. Progress arrows, energy bars, tanks, gauges, burn flames: the original's picture, filling in the original's direction.
- **Every button, tab and window works**, with its tooltip: side configuration (items, fluids, gases, energy, heat per face with the original's colours and modes, auto-eject, strict input), redstone control, security, upgrades, filters (ghost items, tags, mods, amounts, white/blacklist), priority, channel/colour, round robin, distribution mode, extract/insert/both, speed. State is kept when the world is saved and shown to every player who has the menu open.
- A machine whose original opens no menu must open none; one that opens a menu in the original must open it on the same click with the same item in hand.

## Blocks and items
- Use the original's model files as they are. The game reads vanilla models, `neoforge:composite`, `neoforge:obj` (with .mtl), `render_type`, emissivity and `neoforge_data` itself: do not replace them with cubes. Blockstates keep the original's property names and values, so its blockstate file works unchanged: facing, active/lit, connections.
- What the original draws in code (not in the model): tank contents, belts, items on a pedestal, moving parts, cable contents, energy cube core, side ports: draw it with the block entity renderer, and compare with the picture.
- Multi-block shapes (a machine of 2 or 3 blocks) take the same room as in the original.
- Item icon = the original's item model, including `display` transforms.
- Lit front and working animation while running, off when idle.

## Pipes, cables, ducts, tubes
Per pipe mod, work through: which blocks connect by themselves; how a connection is made and changed (wrench, sneak-click, empty hand, connector or upgrade item); modes per side (push/pull/both/none, insert/extract); the menu per connection; filters, priority, redstone, distribution (nearest, round robin, random), speed and stack size per tier or upgrade from ATM10's config; what it does when the target is full; chunk borders and saving. Test each against the machines of at least three other mods (vanilla chest, Mekanism machine with side configuration, a drawer/barrel mod). A pipe that carries nothing, or ignores the machine's side configuration, counts as missing.

## Proof
In `FULL.md` a table per menu: `menu | size | slots | buttons and tabs | tooltips | state`, and per block with a special look `block | model | drawn parts | state`. "Same" only when you compared the numbers with `tracker/java` and the picture with the original's.
