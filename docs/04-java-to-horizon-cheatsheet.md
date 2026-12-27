# 04: NeoForge → Horizon cheat sheet

**The right column is what to *search for*, not a promise the name exists in your pinned build.** Always confirm
with `cargo horizon-mod hooks <words>` (`--all` for types/methods) and read the definition in `.horizon/sdk/`.
Names shown in `code` were seen in Horizon's docs at nightly `7ec3f5b` (2026-12-13).

Golden rule: **port behaviours, not classes.** Much of a Java mod is loader plumbing with no counterpart.

## Concepts

| In the NeoForge mod | Horizon home | Where to read |
|---|---|---|
| `@SubscribeEvent` listener on a NeoForge event | A `Hooks` method: the NeoForge event name in snake_case, no `on_` (e.g. `PlayerLoggedInEvent` → `player_logged_in`) | book `start/writing-hooks.md`, `concepts/hooks-and-the-host.md` |
| Event priority / `receiveCanceled` | `#[listener(priority = N, receive_cancelled)]` on the hook method | `start/writing-hooks.md` |
| `event.setCanceled(true)` | Cancel via the event's field / return value (per hook, read its doc) | `concepts/hooks-and-the-host.md` |
| `Level.isClientSide()` branches | Separate server and client hooks; `ServerHost` vs `ClientHost`; `HostSide` for both-sided hooks | `concepts/hooks-and-the-host.md` |
| Subclass of `Block` with overridden methods | Block declared in data (template) or by registration + a **`BlockPart`** for its behaviour | `concepts/parts.md`, `concepts/parts/block-parts.md` |
| Subclass of `Item` | Item declared in data + an **`ItemPart`** | `concepts/parts/item-and-tag-parts.md`, `how-to/items.md` |
| `BlockEntity` (+ ticker) | Block entity type + **`BlockEntityPart`** (also needs a `BlockPart`) | `concepts/parts/block-entity-types.md` |
| `Entity` / `Mob` subclass, AI goals | Entity type + **`EntityPart`** (native registration via `Registrar::entity_part`), mob goals | `concepts/parts/entity-parts-and-mob-goals.md`, `how-to/entities.md` |
| `AbstractContainerMenu` + `Screen` | `MenuPart` + client screen; menu slot rules; machine menu data | `concepts/capabilities/menu-slots.md`, `how-to/client/screens.md`, `how-to/world/machine-menu-data.md` |
| Capabilities: `IItemHandler`, `IFluidHandler`, `IEnergyStorage` (FE) | Capabilities with transactions: `ITEMS`, fluids, energy; `r.block_entity_capability(&ITEMS, &kind, provider)`, `level.capability(host, &ITEMS, pos, side)`; `ITEM_ENERGY` for items | `concepts/capabilities.md` + subpages `block-energy.md`, `block-fluids.md`, `own-capability.md` |
| `RegisterCapabilitiesEvent` | Capability registration in `Hooks::register` | `concepts/capabilities.md` |
| Data attachments / NBT on entity, chunk, level, block entity | `AttachmentType<T>` (with codec for saving) | `concepts/attachments.md` |
| `DataComponent`s on item stacks | Item data components | `concepts/capabilities/item-places-and-components.md`, `how-to/items/item-stack-values.md` |
| `static` mutable state | An attachment, or interior mutability in the mod value (one value serves both sides) | `concepts/attachments.md` |
| `DeferredRegister` for blocks/items/effects/entity types | Data declarations (`data/<id>/horizon/block|item/...`) or `Registrar` keys in `register`; manifest `capabilities = ["registries"]` | `concepts/registration-and-diagnostics.md`, `concepts/registry-keys.md`, `how-to/content-mods.md` |
| Custom `RecipeType` / `RecipeSerializer` | Recipe kinds / rules; simple processing recipes can be carried as `data/<id>/horizon/machine/<type>.json` | `crafting-recipe-kinds.md`, `how-to/items/recipe-rules.md`, docs/modpacks.md §4 |
| `ModConfigSpec` + config files | `Hooks::register_configs` + `config_loading` / `config_reloading` (TOML by convention); or `Registrar::register_setting` for Options > Mods | `how-to/mod-settings.md` |
| `ModList`, `FMLPaths.GAMEDIR`, `ModConfig.getFullPath` | `RegistrationContext::mods()` → `LoadedMods`; `Host::instance_dir()` (native only); `Host::config_files()` | `reference/fml-loader-apis.md` |
| Custom network payloads (`CustomPacketPayload`) | Typed payloads: `#[derive(PayloadCodec)]`, registered in `register`. First check whether the host already syncs it | `how-to/client/networking.md` |
| Commands (`RegisterCommandsEvent`, Brigadier) | Server commands | `how-to/entities/server-commands.md` |
| Reload listeners (`AddReloadListenerEvent`) | A reload hook; read data **once per reload, never per tick** | `concepts/load-phases.md` |
| Scheduled/delayed tasks | Delayed tasks | `how-to/world/delayed-tasks.md` |
| Worldgen (features, structures, biomes) | 26.3 worldgen JSON in the mod's namespace; feature/structure types; biome regions | `how-to/world/feature-types.md`, `structure-types.md`, `biomes.md`, `how-to/content-mods/biome-regions.md` |
| Dimensions | Dimension shape / runtime levels | `how-to/world/dimension-shape.md`, `runtime-levels.md` |
| Multiblocks | Multiblocks how-to | `how-to/multiblocks.md` |
| Entity renderers, block-entity renderers, models | Client rendering: entity renderers, model drawing, render pipelines, special item renderers | `how-to/client/*.md` |
| Animated entity models | Entity keyframe animations (content) | `how-to/content-mods/entity-keyframe-animations.md` |
| Key mappings | Client input | `how-to/client/input.md` |
| HUD overlays | HUD drawing | `how-to/client/hud-drawing.md` |
| Mixin that cancels/changes vanilla behaviour | First: a cancellable/replacement hook, or a Part on the **vanilla** block/item. Last resort: `[[native.mixin]]` | `concepts/native-route.md` |
| Mixin accessor / access transformer | A method on the handle (player, level, entity); else `[[native.bridge]]` (native only) | `concepts/native-route/4-bridges.md` |
| `level.random` | The level's own randomness (results follow the world seed) | search `hooks random --all` |

Find which NeoForge events a set of jars listens to, mapped to hooks (reads jar metadata, not code):
`cargo run -p horizon-port-pack-cli -- events <dir of jars>` from a Horizon checkout (docs/modpacks.md).

## Libraries ATM10 mods depend on

| Java library | Horizon situation (2026-12) | What ports do today |
|---|---|---|
| NeoForge / Fabric API / Architectury | Registries, events, transfer, networking, config, commands, data loading are **in the mod API** | Use the API directly |
| Curios (accessory slots) | **No equivalent found** in the book. Horizon plans "accessory slots" | Stand-in: scan main inventory/off-hand; record as `adapted`. See API-GAPS G-001 |
| GeckoLib (animated models) | **No GeckoLib format yet**; content mods have entity keyframe animations | Defer the models; ship logic first. API-GAPS G-002 |
| Patchouli / Modonomicon / GuideME (guide books) | **No guide-book reader yet** | Leave the book out; record the difference. API-GAPS G-003 |
| YUNG's API, Resourceful Lib, Balm, Bookshelf, Prickle, McJtyLib, SuperMartijn's core, Kotlin for Forge | Not libraries we port wholesale | Write the small part you need inside the port; port a library only when several ports need the same thing (then as its own project, ids kept) |
| JEI / Jade / Recipe viewers | Registry has `jei_horizon`, `jade_horizon` ports | Integration plugins wait until both sides exist |
| Sodium, Lithium, FerriteCore, ModernFix, etc. | **Not needed.** Horizon's renderer/simulation replaces them | `not-needed` |
| KubeJS, Almost Unified, CraftTweaker | Not translated; Horizon plans to export the pack's *final* recipes/tags/loot from the Java oracle | Phase 5 |

## Common mistakes (from Horizon's mapping guide)

- Using an item after reading only its name. Read the whole doc comment: which entities it covers, which phase,
  how often it fires. `server_tick` fires at **start and end** of each tick; `client_click_input` fires twice.
  An unchecked phase doubles everything.
- Adding a mod id to a **vanilla tag** as a required entry: if it can't resolve, the whole vanilla tag is dropped.
  Use `{ "id": "mymod:thing", "required": false }`.
- Listening to a global tick to watch one block type when a Part is called only for that block.
- Scanning a cube of blocks around every player every tick. Space it out, or start from the block.
- Copying code from a mod with **another pin**. Look each name up again in yours.
- Adding `rust-toolchain.toml` or a crates.io copy of the API.
- Holding a lock across a host call (hooks can re-enter; client and server share a process).
- Using `println!` to debug a wasm mod. It goes nowhere. Use `host.messages().console_log(...)`.
