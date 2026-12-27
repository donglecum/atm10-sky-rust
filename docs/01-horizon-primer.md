# 01: Horizon primer (read on your first session)

Everything here was checked against Horizon's repo at nightly `7ec3f5b` (2026-12-13). Horizon changes daily:
when this page and the pinned SDK disagree, **the SDK wins**. Then fix this page.

## What Horizon is

- An independent **Rust rewrite of Minecraft: Java Edition 26.3** (client + server), LGPL-3.0-or-later.
  Repo: <https://github.com/horizon-rust/horizon>. Site: <https://playhorizon.dev>. Discord: discord.gg/playhorizon.
- It ships **no Minecraft files**. `horizon-prepare` builds its resources from the player's own installed 26.3.
- Plays vanilla worlds and servers. Vanilla behaviour is checked by hundreds of "differential harnesses".
- **No Java at all.** Fabric/NeoForge/Forge jars do not run. A separate, optional "Java bridge" is mentioned
  upstream as a future player-enabled download; **we do not rely on it**. Our ports are native Rust.
- The launcher (current: 0.2.110) installs nightly builds into `$HOME/.local/share/horizon-launcher/versions/nightly-<date>-<sha>/`
  (contains `horizon-client.exe`, `horizon-server.exe`, `horizon-ctl.exe`, `horizon-prepare.exe`).

## A mod = one `.hmod` file

A `.hmod` is a zip: `horizon-mod.toml` (manifest), `assets/`, `data/`, and for a code mod, Rust source or `mod.wasm`.

| Kind | Holds | Runs how | Use for |
|---|---|---|---|
| **Content mod** | `assets/` + `data/` only, no `Cargo.toml` | Read at startup | Blocks/items from vanilla templates, recipes, loot, tags, models, worldgen |
| **WebAssembly mod** | Rust built to `mod.wasm` | In the game's sandbox (time/memory limits, granted capabilities only) | **Default for code ports.** Portable, no compiler on player machine |
| **Native mod** | Rust source crate | Launcher compiles it on the player's machine against the exact pinned game build. Full speed, full trust | Things wasm can't do (native route, clipboard, game internals) |

Native and wasm use the **same API** (`horizon-mod-api`, imported as `mod_api`), so the same source usually builds both.

## Content mods: blocks from templates

A content-mod block names a vanilla **template** block (`"template": "minecraft:iron_block"`) and overrides numbers
(hardness, sounds, light, map colour, shapes, default state). File: `data/<id>/horizon/block/<name>.json`.
Items likewise (`data/<id>/horizon/item/<name>.json`, `"template": "minecraft:diamond"`). Everything else uses the
normal **26.3** data-pack/resource-pack formats under the mod's namespace. Most decoration blocks (doors, fences, full
cubes, ores) are vanilla classes with other numbers, so templates cover them with **no code**.

Limits to know: a block whose behaviour has no vanilla equivalent needs code; mod-specific sound events and some
custom shapes were gaps at time of writing; a mod may not ship `data/minecraft/...` (data-pack-only jars become
data packs instead).

## Code mods: hooks, hosts, Parts

```rust
use mod_api::{self, Hooks};

#[derive(Default)]
struct Mod;

#[mod_api::horizon_mod]          // exactly one, at the crate root; generates the hooks() factory
impl Hooks for Mod {
    // implement only the hook methods you need, e.g.
    // fn player_logged_in(&self, host: &mut dyn ServerHost, event: &mut PlayerLoggedInEvent<'_>) { ... }
}
```

- **Hooks** = global moments (a player logs in, server tick, block broken). **Hook names follow NeoForge 26.3
  event names in snake_case without `on_`**, which helps us a lot when porting NeoForge mods. Events are `&mut`;
  writable fields are what you may change; cancellable hooks have a way to cancel.
- **Hosts:** server hooks get `&mut dyn ServerHost`, client hooks `ClientHost`, both-sided hooks a `HostSide`.
  Calling a server-only method on the client doesn't compile. Handles (player, entity, level) come from the event;
  reads take a host, writes take a server host.
- **Parts** = per-type behaviour (`BlockPart`, `BlockEntityPart`, `ItemPart`, `MenuPart`, `FluidPart`,
  `EntityPart`), attached in `Hooks::register` with `#[mod_api::horizon_part]`. Use a Part instead of a global hook
  whenever the behaviour belongs to one block/item/entity type. The game only calls it for that type.
- **Capabilities** = NeoForge capabilities (items, fluids, energy) on blocks/entities/items, with **transactions**.
  e.g. `r.block_entity_capability(&ITEMS, &kind, provider)`; this corresponds to `RegisterCapabilitiesEvent`.
- **Attachments** = NeoForge data attachments: mod data on players, entities, block entities, chunks, levels
  (`AttachmentType<T>`). Use instead of static mutable state.
- **Listener order:** `#[listener(priority = <i32>, receive_cancelled)]` on a hook method. Mods run by descending
  priority, then dependency order.
- Data/assets are read through a **reload hook**, once per reload, never on the tick.

## The native route (last resort)

`[[native.mixin]]`, `[[native.loop]]`, `[[native.bridge]]`, `[[native.module]]` in `horizon-mod.toml` let a
**native** mod patch the game's own functions (like Java Mixins). Costs: tied to one exact Horizon commit, every
update may break it, can't be wasm, full trust. Use only when a must-have behaviour has no hook. Then also file a
hook request (`tracker/API-GAPS.md`). `[[inject]]` was removed; `[[native.state]]` is refused (use an attachment).

## The manifest (`horizon-mod.toml`), essentials

```toml
id = "mymod"            # [a-z0-9_] only. The ONLY source of the mod id (Cargo's name doesn't count)
name = "My Mod"
version = "0.1.0"       # the ONLY source of the version
description = "..."
authors = ["..."]
api = "0.2"
side = "both"           # "server" | "client" | "both"
capabilities = ["registries"]   # needed to add blocks/items/effects/entity types
# ported_from = { id = "...", version = "...", license = "...", url = "..." }   # required for ports
# [dependencies] / [incompatible] / [discouraged] / load_before / namespaces = [...]
# [[jar]]  (use the player's own original jar as a passive asset source, see docs/06)

[native]                # OR [wasm]. Never both
game = "26.3"
horizon = "<40-hex Horizon commit>"   # the pin
mixins  = "<40-hex horizon-mixins commit>"
```

Unknown fields are **refused**. No `native/` folder, no `horizon-native.json` (old formats; ignore old mods using them).
Full reference: `REFS/horizon/docs/modding/src/reference/manifest.md`.

## Project layout of a code mod

```text
mymod/
├── horizon-mod.toml
├── Cargo.toml          # depends on horizon-mod-api at .horizon/sdk/api/crates/horizon-mod-api, never the game
├── src/lib.rs          # the one #[mod_api::horizon_mod] impl Hooks
├── src/rules.rs        # (our convention) pure game rules, no mod_api types, unit-tested
├── assets/  data/
└── .horizon/sdk/       # pinned SDK, fetched by the tool. Never commit, never pack
```

Don't add `rust-toolchain.toml` or a crates.io copy of the API. The SDK controls both.

## Pins, SDKs and updates

- Every code mod pins **one exact Horizon commit**. Native: `[native] horizon = ...`. Wasm:
  `[package.metadata.horizon] sdk = "<commit>"` in `Cargo.toml`.
- SDKs are GitHub releases tagged `sdk-<commit>` (e.g. `sdk-7ec3f5b46c2cd06bff377e8080bffef3e7edff19`).
- `cargo horizon-mod update` moves the pin and lists what broke. Do it **in its own commit/task**.
- `cargo horizon-mod fits --build <build>` checks whether an API-only mod still fits another build (declarations only).

## Multiplayer

Server and clients must run the same content mods (a client with different blocks/items/entity types is refused).
Mod state ids are appended after vanilla's, so vanilla worlds and saves aren't disturbed.

## Where the truth lives

| Question | Look in |
|---|---|
| Does hook X exist / what's it called? | `cargo horizon-mod hooks <words>` in your mod folder; `.horizon/sdk/` |
| How do I do Y? | `REFS/horizon/docs/modding/src/` (book; `SUMMARY.md` is the table of contents, `llms.txt` an agent index) |
| NeoForge thing → Horizon? | Our [04 cheat sheet](04-java-to-horizon-cheatsheet.md); book `reference/fml-loader-apis.md`; `horizon-port-pack events` |
| How did someone port Z? | `REFS/horizon-mods/mods/<id>.toml` → `source` repo |
| Rules for agents upstream | `REFS/horizon/docs/mod-api/agent-rules.md` |
