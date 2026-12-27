## Project context (read this first)
You are working on a private project that ports Java Minecraft mods (from the All the Mods 10 pack) to **Horizon**, a Rust rewrite of Minecraft 26.3. Mods for Horizon are `.hmod` files built with the `cargo horizon-mod` tool and the `mod_api` crate.

Project folder (docs + trackers): `$REPO` (= PROJECT).
Reference clones of Horizon (read-only, never edit): `$REFS` (= REFS).
Horizon pin (build) for all work: `fe2aeab55844548807f4d4569ef6d4eae54906b1` (Dec 23, Minecraft 26.4.1). Older docs name pin `7ec3f5b`: use the new one. Changes between them: `$REFS/horizon/docs/modding/src/how-to/native-mods/16-migrating-to-26.4.1.md`.
Mod tool for this pin: wherever a doc says `cargo horizon-mod X`, run `$HOME/horizon/tools/fe2aeab/bin/cargo-horizon-mod horizon-mod X`.

**Before doing anything, read in PROJECT:** `START_HERE.md`, `AGENTS.md` (hard rules — follow them exactly), then the docs your task names. Shell: bash on Linux (testserver). First run `. ~/.cargo/env`. `$HOME/hzn` is a link to `PROJECT/mods-src`.

## Hard limits for this task (in addition to AGENTS.md)
- Never read, decompile, search or quote original Java mod source code or `.class` files (clean room, D-001). Public mod pages, wikis, changelogs, and data/asset files (JSON, lang, textures) are fine.
- Never guess a Horizon API name: look it up with `cargo horizon-mod hooks <words>` (add `--all` for types/methods) inside a mod project, or in that project's `.horizon/sdk/`. If it doesn't exist, it doesn't exist: mark it blocked.
- Do NOT edit these shared files (the lead merges your results): `tracker/*.csv`, `tracker/JOURNAL.md`, `tracker/DECISIONS.md`, `tracker/BUGS.md`, `ports/INDEX.md`, `AGENTS.md`, `START_HERE.md`, anything under `docs/`, anything under REFS.
- You are ON the home server. Work only inside the mod folder(s) your task names. Do NOT start the game, run `native-build`, use SSH, or touch `~/.local/share/horizon*`; the lead installs and play-tests.
- Never use `pkill`, `sudo`, Docker, or read any other project or `.env` on this machine.
- At most 3 build jobs: `export CARGO_BUILD_JOBS=3`. Other helpers are building too.
- Never publish, push, open PRs/issues, or post anywhere. No git commits in PROJECT itself; commit your own mod folder (it is its own repository) when the build is green.
- Never open `$HOME/.local/share/horizon-launcher/accounts.json` or any secrets.
- Save often: commit in your mod folder after every green step (at least every 20 minutes), so nothing is lost if you are stopped.
- Same error 3 times → stop, write what you tried, and hand back. Don't loop.

## Your final reply (the lead reads only this)
Plain text, max ~40 lines: (1) what you did, (2) files created/changed (absolute paths), (3) exact results: test/check command tails, (4) open questions / anything blocked, with the exact error text, (5) a 3–6 line journal entry the lead can paste into tracker/JOURNAL.md, (6) any new error→fix pairs for docs/08-troubleshooting.md.

**Disk:** `/tmp` is a small memory disk shared by everyone. Never put a cargo target, a copied SDK or an unpacked jar there; use a folder under `~/horizon/work/<mod>` and delete it when you finish. (2026-12-23: it filled up and stopped two builds.)
