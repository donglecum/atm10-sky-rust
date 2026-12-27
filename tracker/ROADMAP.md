# Roadmap (waves)

Order of attack. Lead agent / human edits this; everyone else follows it. Numbers from `tracker/STATUS.md`
(2026-12-17): 494 ATM10 mods, 369 need porting, 158 have some registry entry (mostly partial).

Phases are defined in [docs/00-vision-and-strategy.md](../docs/00-vision-and-strategy.md). Waves are how we work
through them. **Finish (or consciously park) a wave before starting the next.**

## Wave 0: Setup (Phase 0) ← CURRENT

- [x] wasm32 target + `cargo-horizon-mod` (rev `7ec3f5b`) installed (2026-12-17)
- [x] `python scripts/update_refs.py` + `python scripts/refresh_tracker.py` (2026-12-17)
- [x] D-003 decided: mod source in `C:\dev\hzn\`. Native toolchain: deferred (wasm only until a port needs native; then use `horizon-launcher native-build`)
- [ ] `git init` this project (recommended so every agent's change is reviewable/revertible)
- [x] Smoke-test wasm mod `C:\dev\hzn\hello_port` built + `check` passed; installed in launcher instance **Port Test**
- [x] Smoke-test **played** by the human: greeting seen in chat in Port Test (2026-12-17)

## Wave 1: Learn the toolchain by the book (Phase 1)

Goal: one complete port per path, with every gate, so the docs get corrected by reality before cheap models use them.

| Pick | Why | Path |
|---|---|---|
| `novillagerdm` (No Villager Death Messages, MIT, server-only, logic) | Tiny, one behaviour, no registry port | Code port, wasm |
| `wits` (MIT, server-only, logic) | Small command mod, teaches server commands | Code port, wasm |
| One data-tier mod with a publishable licence and no port: `bibliowoods` / `bibliobiomes` (publishable) or `mes` (LGPL) | Teaches `horizon-port-pack` carry + harness reading | Carry |

Exit: all three `played:`; docs/08 updated with every surprise; task-card template adjusted.

## Wave 2: Data sweep (Phase 2)

All 68 data-tier mods. 27 already have registry entries (verify they load together); 41 have none. List in
`tracker/STATUS.md` "Data-tier mods with no registry entry yet". Approach: launcher `modpack port` with ATM10 jars
(`--from` an installed instance), then per-mod check + PORT.md. Watch the namespace/state-count limits.
Licence: many are `permission-needed` (Macaw's, Formations, Dungeons Arise...) → **private-only** unless permission.

## Wave 3: Small logic/client mods with publishable licences, no port (Phase 1–3)

Good cheap-model work once Wave 1 proved the cards. From the tracker (publishable, no registry entry):
logic: `apothic_spawners`, `merrymaking`, `aeinfinitybooster`*, Ars add-ons*
(`ars_additions`, `ars_controle`, `ars_elemancy`, `ars_ocultas`, `ars_polymorphia`, `not_enough_glyphs`);
client: `auroras`, `colorfulhearts`, `controlling`, `darkmodeeverywhere`, `extremesoundmuffler`, `mousetweaks`,
`polymorph`. (*need their parent mod's port first: AE2 / Ars Nouveau.)

## Wave 4: Foundations (Phase 3)

The shared pieces big mods need. Mostly waiting on **Horizon's API** (we log gaps in API-GAPS.md and use stand-ins meanwhile):

- Accessory slots (Curios: 6 required dependents, more optional): G-001
- Animated models (GeckoLib: many deep-tier mods): G-002
- Guide books (Patchouli/Modonomicon/GuideME): G-003
- Entity type registration on all builds (several ports mark entities `blocked`): G-004
- Libraries with many dependents (YUNG's API 10, GeckoLib 8, Resourceful Lib 8, SuperMartijn's core 7, Curios /
  Bookshelf / Prickle / McJtyLib 6). Decide per library: API feature, small in-port code, or a library port.

## Wave 5+: Campaigns (Phase 4)

One campaign per big system, starting from the existing registry port wherever one exists (extended locally):

| System | Registry entry (2026-12) | ATM10 dependents |
|---|---|---|
| Applied Energistics 2 | `ae2_horizon` (preview) | 9 |
| Create | `create_reborn` (kinetic core) + add-ons | 7 |
| Ars Nouveau | `ars_nouveau` (early) | 6 |
| Mekanism (+ Generators, Tools) | `mekanism` 0.2.61 (slices) | 5 |
| Refined Storage | `refinedstorage` | several |
| Twilight Forest | `twilightforest` (portal + dimension) | |
| MineColonies | `minecolonies` (early) | |
| Apotheosis (3 layers deep) | none | |
| Allthemodium / AllTheOres / AllTheCompressed (ATM's own) | none | pack identity |

## Wave Final: The pack (Phase 5)

- Pack-level data (KubeJS/Almost Unified final registries via oracle export, tracking upstream)
- Private full ATM10 profile on the human's machine (D-008)
- Coverage report + "Differences from ATM10" page
