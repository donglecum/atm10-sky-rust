# ae2: ids re-checked 2026-07-29 against the current build

Method: every `assets/ae2/models/item/*.json` id in the ae2 jar (378) against every `ae2:*` id
the port mentions in `src/`, `data/` and `assets/`. The old list (51 missing) was measured before
the paint balls, guide, sky stone chests, view cell and facades were built; those are no longer missing.

## Still missing, and why that is fine (internal or developer only, never obtainable in play)

ae2:cable_bus
ae2:color_applicator_colored
ae2:covered_cable_base
ae2:covered_dense_cable_base
ae2:debug_card
ae2:debug_cube_gen
ae2:debug_energy_gen
ae2:debug_eraser
ae2:debug_item_gen
ae2:debug_meteorite_placer
ae2:debug_phantom_node
ae2:debug_replicator_card
ae2;display_base
ae2:facade_base
ae2:glass_cable_base
ae2:matrix_frame
ae2:memory_card_base
ae2:me_p2p_tunnel
ae2:meteorite_compass_base
ae2:meteorite_compass_pointer
ae2:missing_content
ae2:p2p_tunnel_base
ae2:part_base
ae2:smart_cable_base
ae2:smart_dense_cable_base
ae2:wrapped_generic_stack

## Missing and player-relevant

- ae2:paint — paint blobs on block faces; not built (FULL.md "Paint blobs ... missing"). open:
- ae2:creative_storage_cell — creative only; not built. open: (creative-only, low value)
- ae2:security_station — in the jar's item models but not in FULL.md and not built. open: (check what ATM10 uses it for)

## Fixed since the old list

- ae2:not_so_mysterious_cube — now has the original's shaped recipe (data/ae2/recipe/misc/not_so_mysterious_cube.json,
  from the jar's data/ae2/recipe/shaped/not_so_mysterious_cube.json): 4x controller + smooth sky stone +
  the four processor presses, yields 4.
- ae2:facade, ae2:view_cell, ae2:guide, ae2:sky_stone_chest, ae2:smooth_sky_stone_chest, all paint balls,
  the missing terminal and bus menus: built and present (see FULL.md).
