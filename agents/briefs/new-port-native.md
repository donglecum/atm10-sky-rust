# Task: port ONE ATM10 mod to Horizon as a native mod

Your mod id, name and any special notes are in the message that sent you here. `<ID>` = that id.

Read, in this order: `agents/briefs/common.md`, `agents/briefs/port-generic.md` (steps and hard-won rules), `docs/08-troubleshooting.md`, `AGENTS.md`. Where they differ, **this file wins**, then common.md.

What is different from port-generic.md:
- **Original files are already here:** `~/hzn/_jars/<ID>/` holds the ATM10 jar's data and assets (no code). Do not download jars. Behaviour comes from those files plus public mod pages, wikis and changelogs. Never read the mod's source code anywhere, also not on GitHub.
- **Your folder:** `~/hzn/<ID>` (make it with the tool: `horizon-mod new ~/hzn/<ID> --template native --horizon fe2aeab55844548807f4d4569ef6d4eae54906b1`; `git init` it if the tool did not).
- **Native build:** `horizon-mod build` (no `--wasm`). The manifest needs `[native] game = "26.4.1"`, `horizon = "<pin>"`, `mixins = "e59da9094f0c2fdda6c627fe9eff22dec6a906f0"`. No `[[native.mixin]]`, no `unsafe`, no extra crates (`mod_api::serde_json` exists).
- A native mistake freezes or crashes the whole game instead of switching the mod off: no panics (`unwrap`, `expect`, indexing, division) on anything from the world, players, packets or saved data; never hold a lock across a host call or across your own helper that locks; no unbounded loops. Finish with `python3 "~/Projects/ATM 10 Rust Port/scripts/audit_locks.py" <ID>` and read every hit.
- The packer keeps only `.rs` files under `src/`: never `include_str!`/`include_bytes!` another file there (the pack build then fails although your own build works). Run `python3 "~/Projects/ATM 10 Rust Port/scripts/embed_src_files.py" <ID>` to turn them into Rust, or keep them in `data/` or `assets/`.
- **Speed is a goal** (500+ FPS in a base with thousands of machines): idle blocks do nothing per tick; check the cheapest condition first; cache lookups; no allocation per tick or per frame when nothing changed; block entities that wait should sleep or check every N ticks (spread by position).
- The pack is almost out of block textures: reference only textures you really use, and report how many distinct block textures your mod adds.
- Another mod's port you depend on: look at its source, read-only, in `~/hzn/<other>` (ours) or by unzipping `~/.local/share/horizon/instances/atm10-next/horizon-native-mods/<other>.hmod` into your own scratch folder.

Scope: the whole mod as a player knows it, best parts first: everything registered (blocks, items, recipes, loot, tags, names, textures), then behaviour in order of how much players use it. If something needs a Horizon feature that does not exist, mark the row `blocked` with the missing call and go on. Work until every row is `coded`, `adapted` or `blocked`.

Commit in your folder after each green slice. End with the final reply format of common.md, plus: rows coded / adapted / blocked, block textures added, and the 5 most important things for the lead to test in game with exact commands.
