# Task: make Create (Rust) build and run on the Dec 23 Horizon (pin fe2aeab), as a local patched copy

Create is the biggest missing foundation of our private ATM10 pack. The registry port `create_rs` 0.1.7 (MIT code) was made for Horizon `11cd4438` (2026-12-06). The launcher leaves it out with "doesn't list the game code it touches". We need it on **`fe2aeab55844548807f4d4569ef6d4eae54906b1`**, the version we are moving the whole pack to. (This task's pin overrides the one in common.md.)

- Your folder: `$HOME/hzn/_upstream/create_rs` (own git repository; the untouched original is committed). Work only there.
- Tool for this pin: `$HOME/horizon/tools/fe2aeab/bin/cargo-horizon-mod horizon-mod <command>`; compiler: `. ~/.cargo/env`.
- Horizon sources: `$HOME/horizon/src-fe2aeab` (this pin, read-only) and history in `$REFS/horizon` (`git diff 11cd4438f7 fe2aeab558 -- crates/horizon-mod-vocab ...` shows what changed).
- It has a `[[native.mixin]]` (`local_player_solid`), which `cargo horizon-mod build` refuses. Build those with the launcher: pack the folder as `create_rs.hmod` (zip, `horizon-mod.toml` first, without target/.horizon/.git), copy it to `$HOME/.local/share/horizon/instances/create-test/horizon-native-mods/`, put `mod.create_rs:true` in that instance's `horizon-mods.txt`, then `$HOME/horizon/launcher/horizon-launcher native-build --instance create-test --trust-native-code`. **This is your only exception to "do not touch the launcher": the instance `create-test`, nothing else.** See `$HOME/horizon/src-fe2aeab/launcher/src/native_mods/fit.rs` for what the package must declare (`uses.json` / `[[internals]]`, `cargo horizon-mod internals sync`) to be accepted instead of left out.
- `[[jar]]`: downloading Create 6.0.10's own jar by its declared hash through the launcher is allowed (D-013). Never open its class files.

Rules: smallest change that keeps behaviour identical; no feature removal to make it compile; every change explained by a compile error or a changed hook. Bump the version to `0.1.7+hzport1`. Commit in steps. Write `RELINK.md` (errors, changes, anything risky). Take a lock scan with `python3 "$REPO/scripts/audit_locks.py"` only as advice.

Done when: `native-build --instance create-test` ends with "Your mods are built" and create_rs is not left out. Do NOT start the game: the lead plays it. Other builds run on this machine: at most 4 build jobs.
