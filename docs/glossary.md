# Glossary

| Term | Meaning |
|---|---|
| **ATM10** | All the Mods 10: ~495-mod NeoForge pack for Minecraft 1.21.1. Our source pack |
| **Horizon** | Minecraft: Java Edition 26.3 rewritten in Rust. Our target |
| **26.3** | The Minecraft version Horizon implements (Mojang's year-based numbering). ATM10 is 1.21.1, several versions older |
| **`.hmod`** | A Horizon mod package (zip): `horizon-mod.toml` + `assets/` + `data/` + Rust source or `mod.wasm` |
| **`.hpack`** | A Horizon modpack: `horizon-modpack.toml` listing registry mods by id/version/sha256 + small `overrides/` |
| **Content mod** | `.hmod` with only data/assets; blocks/items from vanilla templates; no code |
| **Native mod** | Rust compiled by the launcher on the player's machine against the exact pinned build. Full trust |
| **Wasm mod** | Same Rust built to `mod.wasm`, run sandboxed. Our default |
| **`mod_api` / `horizon-mod-api`** | The crate mods are written against |
| **Hook** | A method of `mod_api::Hooks` the game calls at a moment (NeoForge event names in snake_case) |
| **Host** | The mod's handle on the game: `ServerHost`, `ClientHost`, `HostSide` |
| **Part** | Per-type behaviour (`BlockPart`, `ItemPart`, `BlockEntityPart`, `EntityPart`, `MenuPart`, `FluidPart`) |
| **Capability** | Item/fluid/energy access on blocks/entities/items, like NeoForge capabilities, with transactions |
| **Attachment** | Mod data stored on a player/entity/block entity/chunk/level (`AttachmentType<T>`) |
| **Native route** | `[[native.mixin]]` etc.: patching game code. Tied to one exact build. Last resort |
| **Pin** | The exact Horizon commit a mod builds against (`[native] horizon` or `[package.metadata.horizon] sdk`) |
| **SDK** | The pinned API + compiled slices, release `sdk-<commit>`, fetched into `.horizon/sdk/` |
| **Template** | A vanilla block/item whose behaviour a content-mod block/item copies, with overridden numbers |
| **Carry / carry-over** | Mechanically moving a jar's `assets/` + `data/` to 26.3 format (`horizon-port-pack carry`) |
| **Tier** | How much API a port needs: `data` < `logic` < `machines` < `deep`; plus `client`, `none` |
| **Class** | What a mod is: content, library, integration, client-ui, other, performance, server-only |
| **Oracle** | The Java mod running headless on NeoForge, exporting facts to compare with the port (dev only) |
| **Harness** | Automated comparison between oracle facts and Horizon's loaded port |
| **Slice** | One small, useful, tested part of a port (1–4 behaviour rows). Ports grow slice by slice |
| **Behaviour row** | One line of `PORT.md`: a player-noticeable, testable behaviour with its evidence, home, proof, status |
| **Evidence tags** | `observed:` `data:` `docs:` `author:` `vanilla:` `assumed:` |
| **Row status** | `todo` `coded` `done` `adapted` `blocked` `dropped` |
| **Proof** | `rule:test` (unit), `host:test` (FakeHost), `played:<build> what was seen` |
| **Registry** | horizon-rust/horizon-mods: reviewed catalogue of published mods |
| **Clean room** | Writing a port without ever reading the original's code |
| **Task card** | A self-contained unit of work for one agent session (`<port_dir>/TASKS.md`) |
| **REFS** | `~/horizon-refs`: our read-only reference clones |
| **horizon-ctl** | CLI that launches and drives the game for automated play tests |
| **FakeHost** | Test double host in `mod_api::testing` for hook-level tests |
