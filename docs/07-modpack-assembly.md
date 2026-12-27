# 07: Modpack assembly (carry-over, `horizon-port-pack`, `.hpack`)

Authority: `REFS/horizon/docs/modpacks.md` ("Modpacks: porting any pack to Horizon"). Its stated goal is ATM10.
This page tells us how to use that machinery. When numbers here and there differ, theirs are newer.

## The pipeline in one picture

```
 ATM10 (CurseForge zip / instance)
   │ import       → pack.json (MC version, loader, files, hashes, overrides)
   ▼
 inventory        → class (content/library/integration/client-ui/other/performance/server-only)
   │                tier  (data/logic/machines/deep/client/none), licence, deps, layer
   ▼
 dependency order (libraries first)
   ├─ carry-over (mechanical, no agent): assets/ + data/ upgraded 1.21.1 → 26.3, blocks from templates → <mod>.hmod
   ├─ code port (one agent per mod, tiers logic+): a Rust mod                                 → <mod>.hmod
   ├─ harness per mod: Java oracle (NeoForge 21.1.259) vs Horizon
   ▼
 coverage report: ported · partial · not yet · not needed
```

## Running it the easy way (launcher)

```powershell
$L = "$env:LOCALAPPDATA\Programs\Horizon Launcher\horizon-launcher.exe"
& $L modpack import "C:\path\to\All the Mods 10-<ver>.zip"     # CurseForge zip, .mrpack or an instance folder
& $L modpack list                                              # imported packs + coverage
& $L modpack port <pack-folder-name> --from "<folder with your own ATM10 jars>"   # carries what this computer can
& $L modpack play <pack-folder-name>                           # plays it as its own profile
```

Work folders land in `$HOME/.local/share/horizon/ports/<pack>/` (`inventory.json`, `jars/`, `mods/<id>/carry/`,
`coverage.md`, `home/` = the profile's game folder). **CurseForge downloads aren't supported** (paid API key), so
use `--from` pointing at an installed ATM10 instance's `mods/` folder (CurseForge app or Prism). Downloading jars
needs the human's OK (AGENTS.md rule 6).

Horizon measured ATM10 8.3 this way (2026-10-22): 496 files, import 3.1 s, port 29.4 s, **42 mods carried
(all partial)**, 10,000 blocks, 1,273 items, 4,178 recipes; the world loaded with no crash. "Partial" because
carried mods lose their Java code (block entities, entities, mixins).

## Running it the developer way (`horizon-port-pack` CLI)

From a full Horizon checkout (not our shallow `REFS` clone, which lacks large files; clone fully into `C:\dev\horizon`
if needed):

```sh
cargo run -p horizon-port-pack-cli -- import <pack.zip> <work>
cargo run -p horizon-port-pack-cli -- inventory <work>           # --offline reuses modrinth.json
cargo run -p horizon-port-pack-cli -- fetch <work> --from <jar folder>
cargo run -p horizon-port-pack-cli -- carry <work> --resources <prepared 26.3 resources>
cargo run -p horizon-port-pack-cli -- report <work>              # coverage.json + coverage.md
cargo run -p horizon-port-pack-cli -- events <work>/jars         # NeoForge events the mods listen to → hooks
```

## What carry does (so you don't redo it by hand)

- Extracts `assets/` + `data/`, **upgrades 1.21.1 → 26.3**: item models moved to `items/` (1.21.4), recipe
  ingredient/result shapes changed (1.21.2), registries/tags renamed, block-state JSON `{"Name","Properties"}` →
  `{"id","properties"}`, pre-1.21 folder names (`recipes/` → `recipe/`, `loot_tables/` → `loot_table/`, ...).
  A file it can't upgrade is **listed, not guessed**.
- Picks a vanilla **template** per mod block (from the oracle's class chain, or from the blockstate's property set:
  `facing, half, hinge, open, powered` = a door).
- Writes drop-self loot tables for blocks whose loot was registered in Java code.
- Maps structure-library worldgen types to vanilla (`lithostitched:jigsaw` → `minecraft:jigsaw`, etc.); carries
  spawner/pillar/fluid processors; drops Java-only processors and **counts** them in `carry-report.json`.
- Simple machine processing recipes → `data/<id>/horizon/machine/<type>.json` (inputs, outputs, time, FE).
- Data-pack-only jars → `home/new-world-datapacks/<mod>/` (a content mod may not hold `data/minecraft`).
- Namespace conflicts: a namespace two mods claim goes to neither (logged).

**Known carry limits** (re-check, they shrink weekly): mod-own block shapes beyond template property sets, mod
sound events, blocks whose Java class has no vanilla equivalent, mod biomes/noise/density functions, YUNG's and
Formations' processors, NBT inside 1.20-era loot/ingredients (#10262).

## Our process for a data-tier mod

1. Is there a registry port already? (tracker `registry_ids`). If yes and active → use/extend it (docs/09).
2. Carry it (launcher `modpack port` or CLI `carry`). Read `mods/<id>/carry-report.json` and the coverage row.
3. Load it in a throwaway world: blocks place/break/drop, recipes craft, structures `/locate`.
4. Fill a short `PORT.md`: what carried, what's partial (shapes, sounds, class-specific blocks), why.
5. If the missing parts need code (a custom block class), that becomes a small **code port** using the carried
   content as its data.
6. Bugs in carry itself → `tracker/BUGS.md` with `component: horizon-port-pack` (candidates for upstream issues).

## Our process for KubeJS / pack-level data (phase 5)

> **Since 2026-12-26 (Sky):** we do run the pack's scripts ourselves. `scripts/pack/run.sh` reads all recipes of our installed packages, runs
> Sky's KubeJS files in a small stand-in (`kube.mjs`: only names like `shaped`, `remove`, `replaceInput`, no KubeJS code) and writes
> `mods-src/skypack`: recipes, recipe filters, tags, data. `overlay/` holds files that belong to other mods; `overlay.py` joins them in at every build.
> `scripts/pack/install.sh` puts the package into atm10-next. Without it six ATM Star ingredients had no recipe at all. Run it again when a mod is
> added: `REPORT.md` there lists what did not fit yet. PRIVATE: the scripts are All Rights Reserved, never publish the result.
> `scripts/star_chain.py [item]` tells whether an item can be made with our packages, and what is missing. The older text below is for ATM10.

ATM10's recipe/tag/loot tweaks come from KubeJS, Almost Unified and configs. Don't translate scripts. Horizon's plan:
the oracle exports the **final** registries of the whole pack once; a pack layer carries those. Track progress of
that upstream before doing anything ourselves.

## The `.hpack` (the end product)

A zip with `horizon-modpack.toml` + optional `overrides/`. Mods are **not inside**; the launcher downloads each from
the registry index by id + version + SHA-256:

```toml
format = 1
id = "atm10_horizon"
name = "All the Mods 10 (Horizon)"
version = "0.1.0"
description = "..."
authors = ["..."]
game = "26.3"

[[mods]]
id = "mcwtrpdoors"
version = "1.1.5"
sha256 = "<sha256 of that registry file>"
on = true
```

`overrides/` may hold only `options.txt`, `horizon-graphics.txt`, `horizon-extras.txt`, `resourcepacks/<name>.zip`,
and `horizon-mods/.horizon-mod-data/<listed mod>/...`. Anything else refuses the pack. Reference:
`REFS/horizon/docs/modding/src/reference/registry-index.md`.

**Consequence:** a published `.hpack` can only list **published registry mods**. Our private-only ports go in a local
profile instead (copy `.hmod`s into the profile's `horizon-mods/` + `horizon-mods.txt`). **We only build the private
local profile** (D-008); a `.hpack` would matter only if the human ever decides to share.

## The ATM10 Community instance (what exists today)

Since 2026-12-18 the launcher instance **ATM10 Community** (`atm10-community`, folder
`$HOME/.local/share/horizon/instancestm10-community`) holds every community port of an ATM10 mod that the launcher's
signed registry list offers. Our own ports are tested in **Port Test** first, then added here.

- Sandboxed mods: `horizon-launcher mods install --source horizon --instance atm10-community <registry id>`.
- Native mods: same command (they land in `horizon-native-mods/`), then **one** build for all of them:
  `horizon-launcher native-build --instance atm10-community` (native trust is on for this instance: D-011).
- Two ports of the same mod: keep the more complete one, `mods disable <id> --instance atm10-community` the other.
  Off today: `appleskin_hzn` (AppleSkin + is on), `occultism` (spirit-fire slice; `occultism_horizon` is on).
- Not installable on 2026-12-18: `ae2_horizon`, `jei_horizon`, `mostructures`, `create_reborn`,
  `createenchantmentindustry` (in the registry's git repo but not yet in the launcher's signed list, issued
  2026-12-14; retry later) and `twilightforest` (taken down: its owners forbid ports, tracker `skip`).
- To refresh later: re-run the install loop over the tracker's `use-existing` rows; `mods update --instance
  atm10-community` updates what is installed; rebuild natives after.

**Build result 2026-12-18** (launcher 0.2.110, game nightly-2026-12-13-7ec3f5b, build `native-7ec3f5b-e1678ae7eee4`,
401 s): **98 native mods built** + 25 sandboxed = **123 community ports running**. Left out automatically (made for
an older Horizon; they come back when their authors update, rebuild then): betterdungeons, bettermineshafts, bridgingmod, bwncr, comforts, compactmachines, crashutilities, createaddition, enderio, extradisks, fluxnetworks, framedblocks, incontrol, integratedcrafting, jei_hzn, moredragoneggs, morered, neovitae, occultism_horizon, oritech, pocketstorage, refinedstorage_quartz_arsenal, solcarrot, sophisticatedcore, theurgy, wstweaks.
Turned off by us: `lootr` (`E_NATIVE_FEATURES`: requests Cargo features; one refused mod stops the whole build, so
turn it off and rebuild). The launcher had to be updated first (docs/08, 2026-12-18).

**Home server copy (2026-12-18):** the same instance exists on testserver (`atm10-community`, docs/11), same 152 mods,
same 3 off, same 26 left out; natives built in 115 s. Keep both in step: install/disable on both, rebuild on both.
