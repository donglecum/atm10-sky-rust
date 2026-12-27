# Task: open a storage mod for add-ons (foundation work)

Read `agents/briefs/common.md` and the "What is different" part of `agents/briefs/new-port-native.md` first (pin fe2aeab, native, speed, no panics, lock rules). This file wins.

Your mod is a community port we extend locally for private use (D-009). Your folder is `$HOME/hzn/_upstream/<ID>` (own git repository, original committed). Its licence stays; record our changes in `HZPORT.md`. Version gets `+hzport1`.

Goal: other native mods can depend on this crate and take part in its networks, without copying its code. Our add-ons are waiting: see the rows of `tracker/atm10-tracker.csv`.

1. Make it build as a native mod at the pin, with everything that works today still working (saves too: same ids, same saved data).
2. Design a small, documented Rust API in `src/api.rs` (plus `API.md` with a complete tiny example mod that compiles; keep the example in `examples-addon/`). An add-on must be able to: register its own block (or part) as a network device with energy use and connection rules; read and change the network's items and fluids with proper simulate/commit; add its own storage (disks/cells, storage blocks) with its own capacity, codec and priority; add its own resource kind (a Mekanism chemical, FE, source, mana) that existing storage and terminals can at least hold and show; offer crafting patterns and act as a crafting device; hook its own upgrades/cards and terminals. Check the real call shapes against how another native mod links to a library mod (`[dependencies]` in horizon-mod.toml and Cargo.toml; installed examples that depend on `mekanism` or `create_reborn`/`create_rs`).
3. Fill the holes in the core that add-ons need (listed in the message that sent you).
4. Performance: a big network must be cheap. Cache the network graph and rebuild it only when a member changes; index stored items by key; no full scan per tick per device; idle devices sleep. Add a rule-level benchmark or test with 10,000 stored item kinds and 500 devices, and state the cost per tick before and after.

Tests: existing tests keep passing; new tests for the API. Commit in steps. Final reply as in common.md, plus: the API in 30 lines, what add-ons can now do, what is still missing, and the in-game checks for the lead.
