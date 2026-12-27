# Star steps that only code makes (scripts/star_chain.py, 2026-12-26)

Each one must be tried in the game, in survival. `-` not tried, `ok <build>` right in the game, `bad: ...`

| makes | needed for | how | tried |
|---|---|---|---|
| extendedcrafting:singularity{"extendedcrafting:singularity_id": "extendedcrafting:iron"} | allthetweaks:atm_star | extendedcrafting compressor: 10,000 pieces and the ultimate catalyst | ok star29 (25,000 iron, 2.5M FE through the machine) |
| extendedcrafting:ultimate_singularity | allthetweaks:atm_star | ultimate table (or its recipe in code): all singularities | ok star33 (19 singularities, by hand on the table) |
| extendedcrafting:singularity{"extendedcrafting:singularity_id": "extendedcrafting:gold"} | allthetweaks:atm_star | extendedcrafting compressor: 10,000 pieces and the ultimate catalyst | same machine as iron, not tried by itself |
| extendedcrafting:singularity{"extendedcrafting:singularity_id": "extendedcrafting:lapis_lazuli"} | allthetweaks:atm_star | extendedcrafting compressor: 10,000 pieces and the ultimate catalyst | same machine as iron, not tried by itself |
| extendedcrafting:singularity{"extendedcrafting:singularity_id": "extendedcrafting:glowstone"} | allthetweaks:atm_star | extendedcrafting compressor: 10,000 pieces and the ultimate catalyst | same machine as iron, not tried by itself |
| extendedcrafting:singularity{"extendedcrafting:singularity_id": "extendedcrafting:emerald"} | allthetweaks:atm_star | extendedcrafting compressor: 10,000 pieces and the ultimate catalyst | same machine as iron, not tried by itself |
| extendedcrafting:singularity{"extendedcrafting:singularity_id": "extendedcrafting:diamond"} | allthetweaks:atm_star | extendedcrafting compressor: 10,000 pieces and the ultimate catalyst | same machine as iron, not tried by itself |
| extendedcrafting:singularity{"extendedcrafting:singularity_id": "extendedcrafting:copper"} | allthetweaks:atm_star | extendedcrafting compressor: 10,000 pieces and the ultimate catalyst | same machine as iron, not tried by itself |
| extendedcrafting:singularity{"extendedcrafting:singularity_id": "extendedcrafting:redstone"} | allthetweaks:atm_star | extendedcrafting compressor: 10,000 pieces and the ultimate catalyst | same machine as iron, not tried by itself |
| draconicevolution:reactor_core | allthetweaks:philosophers_fuel | draconic fusion crafting | ok star30 (fusion-test) |
| hostilenetworks:prediction{"hostilenetworks:data_model": "hostilenetworks:wither"} | allthetweaks:withers_compass | hostile networks simulation chamber with a wither model | ok star31 (1,700 FE/t, one matrix each) |
| ae2wtlib:wireless_universal_terminal | allthetweaks:nexium_emitter | ae2wtlib: terminals together in the crafting grid | ok star31 (star-bits.py terminal) |
| mysticalagradditions:dragon_scale | allthetweaks:dragon_soul | mysticalagradditions: ender dragon drop / essence | ok star34 (End opens in SKY2: dragon drops 8 mysticalagradditions scales, 1 dragon_heart, 67 draconium_dust, 1 FA scale) |
| draconicevolution:chaotic_core | allthetweaks:dragon_soul | draconic fusion crafting | ok star30 (fusion-test) |
| powah:battery_nitro{"powah:energy_stored": 2000000000} | allthetweaks:improbable_probability_device | powah: charge a nitro battery to 2 GFE | ok star31 (battery-test.py: charged in energy cells, then crafted) |
| justdirethings:time_fluid_bucket | justdirethings:paradoxmachine | justdirethings: time crystals on fluid | ok star31 (time crystal dropped into polymorphic fluid) |
| ae2:matter_ball | ae2:singularity | ae2 condenser | ok star30 (320 cobblestone) |
| ars_nouveau:wilden_tribute | ars_nouveau:summon_focus | ars nouveau: wilden chimera drops it | ok star33 |
| draconicevolution:awakened_core | draconicevolution:chaotic_energy_core | draconic fusion crafting | ok star30 (fusion-test) |
| rftoolsutility:syringe{"rftoolsutility:syringe_data": {"level": 10, "mob": "minecraft:ghast"}} | rftoolsutility:flight_module | rftoolsutility: hit a ghast with the syringe 10 times | ok star31 (10 hits on a cow; ghast the same code) |
| justdirethings:raw_coal_t4_ore | justdirethings:coal_t4 | justdirethings: goo spreads on coal blocks | ok star32 (goo tier 4: 480 ticks, all sides at once, as the original) |
| minecraft:villager | minecraft:witch | (a villager) | ok SKY3 (cleric in witch water -> witch) |
| enderio:enderman_head | enderio:ender_resonator | enderio: enderman drop | ok star34 (loot fabricator row 4: 1 enderman prediction -> 1 enderio:enderman_head) |
| justdirethings:time_crystal_cluster | justdirethings:time_crystal | justdirethings: budding time block grows | ok SKY3 (two advanced swappers bound with the wrench, overworld <-> nether, 300 FE a swap; growth ok star32) |
| create:incomplete_precision_mechanism | create:precision_mechanism | create sequenced assembly | ok star33 (star-bits.py precision: 15 steps on a depot) |
| occultism:dictionary_of_spirits | occultism:book_of_binding_bound_djinni | occultism: book + datura seeds (taboo_book in spirit fire) | ok star34 (crafted from datura_seeds + book; spirit_fire makes taboo_book) |
| mekanism:polonium | mekanism:pellet_polonium | mekanism: solar neutron activator / SPS chain | ok star34 (605 nuclear_waste -> 121 polonium, 5:1 Sky recipe) |
| draconicevolution:awakened_draconium_dust | draconicevolution:awakened_draconium_ingot | fusion / charged draconium block by the dragon | ok star34 (4 draconium_block + 6 draconium_core + 1 dragon_heart + 50M FE -> 4 awakened_draconium_block) |
| mysticalagriculture:unobtainium_crop | mysticalagriculture:unobtainium_essence | mysticalagriculture: seeds from the infusion altar | ok SKY3 (altar -> seeds -> planted -> ripe -> 1 essence + seeds; star-bits.py altar) |
| productivebees:diamond | productivebees:netherite | bees: conversion and breeding | ok (centrifuge star34, hive opens SKY3) |
| productivebees:supremium | productivebees:configurable_honeycomb{"productivebees:bee_type | bees: conversion and breeding | ok SKY3 (altar: bee egg -> supremium bee egg; hive opens) |
| powah:player_aerial_pearl | powah:player_transmitter_starter | powah: aerial pearl on a player/endermen | ok star32 |
