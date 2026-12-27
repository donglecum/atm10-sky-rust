# START HERE

**Every agent (Claude, Codex, DeepSeek, Qwen, anyone) reads this file first, every session.** Humans too.

## The project in three sentences

We are porting the mods of **All the Mods 10 (ATM10)**, a ~495-mod NeoForge 1.21.1 Java pack, to
**Horizon**, a from-scratch Rust rewrite of Minecraft: Java Edition 26.3, so that one day ATM10 runs as a
Horizon modpack with no Java at all. Java mods cannot run in Horizon, so every port is a **new Rust mod (`.hmod`)
that behaves like the original**. We go one mod (and one *slice* of a mod) at a time, test as we go, and record
everything here so cheaper models can do most of the work safely.

## Five facts you must not get wrong

1. **Horizon targets Minecraft 26.3. ATM10 is Minecraft 1.21.1.** Data files must be upgraded across that gap.
   Never copy 1.21.1 JSON blindly.
2. **Horizon changes every day.** Any API name you "remember" is probably wrong. The **pinned SDK** in a mod's
   `.horizon/sdk/` folder is the only authority. Look names up with `cargo horizon-mod hooks <words>`. Never guess.
3. **Do not read, decompile or quote the original mod's Java code.** Ports are written from behaviour, public
   docs and the mod's data/asset files. This is Horizon's own rule and the registry depends on it.
   See [docs/06-licensing-and-clean-room.md](docs/06-licensing-and-clean-room.md).
4. **About 158 ATM10 mods already have a (usually partial) community port** in the official Horizon registry.
   They're listed in [tracker/EXISTING-PORTS.md](tracker/EXISTING-PORTS.md) and marked `use-existing` in
   [tracker/atm10-tracker.csv](tracker/atm10-tracker.csv). **Don't work on those** unless the lead decides to extend
   one. Our queue is the rows marked `todo`.
5. **Horizon already designed most of this pipeline.** Its `docs/modpacks.md` is literally "porting ATM10 to
   Horizon". We build on it, not beside it.

## Paths used in every doc

| Name | Path | What |
|---|---|---|
| `PROJECT` | `$REPO` | This repo: docs, trackers, port notes |
| `REFS` | `$REFS` (or `$HORIZON_REFS`) | Read-only clones of Horizon repos. Made by `python scripts/update_refs.py` |
| `REFS/horizon` | | The game, the mod API, the modding book, the official porting skill |
| `REFS/horizon-mods` | | The official registry of published mods and ports |
| `LAUNCHER_DATA` | `$HOME/.local/share/horizon-launcher` | Installed Horizon builds (`versions\nightly-*`), instances |
| `GAME_DATA` | `$HOME/.local/share/horizon` | Game folder: saves, `ports\` (modpack import work dirs) |
| `SERVER` | `USER@SERVER_IP` (`testserver`) | Headless test games (docs/11). Launcher `$HOME/horizon/launcher/horizon-launcher` |

If `REFS` doesn't exist yet: `python scripts/update_refs.py` (≈700 MB, one time).

## Read order

Read only what your task needs, in this order:

1. **[AGENTS.md](AGENTS.md)**: the rules. Short. Mandatory.
2. **[agents/roles.md](agents/roles.md)**: which model does what, and how to pick up a task card.
3. Your task card (in `<port_dir>/TASKS.md`, or given to you), then `<port_dir>/PORT.md`. Find `<port_dir>` (the mod's own project folder) in [ports/INDEX.md](ports/INDEX.md).
4. Docs, as your task needs them:

| Doc | Read it when |
|---|---|
| [docs/00-vision-and-strategy.md](docs/00-vision-and-strategy.md) | You need the big picture or are choosing what to port next |
| [docs/01-horizon-primer.md](docs/01-horizon-primer.md) | You have never worked on Horizon (always, on your first session) |
| [docs/02-environment-setup.md](docs/02-environment-setup.md) | Setting up a machine, or a build/tool error |
| [docs/03-porting-workflow.md](docs/03-porting-workflow.md) | **Porting anything.** The step-by-step procedure with gates |
| [docs/04-java-to-horizon-cheatsheet.md](docs/04-java-to-horizon-cheatsheet.md) | Mapping a NeoForge idea to a Horizon home |
| [docs/05-testing-and-verification.md](docs/05-testing-and-verification.md) | Writing tests, playing a port, reviewing |
| [docs/06-licensing-and-clean-room.md](docs/06-licensing-and-clean-room.md) | Starting a mod (intake), or publishing |
| [docs/07-modpack-assembly.md](docs/07-modpack-assembly.md) | Carrying data-tier mods, building the `.hpack`, `horizon-port-pack` |
| [docs/08-troubleshooting.md](docs/08-troubleshooting.md) | Something broke. Check here before debugging from scratch |
| [docs/09-working-with-upstream.md](docs/09-working-with-upstream.md) | Building on someone else's port; API gaps (we don't publish or PR: D-008) |
| [docs/10-references.md](docs/10-references.md) | You need a link or a file path in Horizon's repos |
| [docs/11-home-server-testing.md](docs/11-home-server-testing.md) | **Play-testing a port yourself** on the home server: commands, logs and screenshots (no human needed) |
| [docs/glossary.md](docs/glossary.md) | A word you don't know (slice, Part, pin, carry, oracle...) |

## Where things are recorded

| File | Purpose | Who writes |
|---|---|---|
| [tracker/atm10-tracker.csv](tracker/atm10-tracker.csv) | One row per ATM10 mod: tier, licence, registry status, **our status** | Edit `our_*` columns by hand; rest regenerated |
| [tracker/STATUS.md](tracker/STATUS.md) | Generated counts | `python scripts/refresh_tracker.py` only |
| [tracker/EXISTING-PORTS.md](tracker/EXISTING-PORTS.md) | Every ATM10 mod that already has a Horizon port, what it covers | `python scripts/refresh_tracker.py` only |
| [tracker/ROADMAP.md](tracker/ROADMAP.md) | The order we attack mods in (waves) | Lead agent / human |
| [tracker/BUGS.md](tracker/BUGS.md) | Every bug found, open and fixed | Anyone who finds one |
| [tracker/API-GAPS.md](tracker/API-GAPS.md) | Missing Horizon hooks/API that block rows | Anyone who hits one |
| [tracker/DECISIONS.md](tracker/DECISIONS.md) | Decisions and why, so nobody re-argues them | Lead agent / human |
| [tracker/JOURNAL.md](tracker/JOURNAL.md) | Dated session log: what was done, what's next | **Every agent, end of every session** |
| [ports/INDEX.md](ports/INDEX.md) | Where each port lives (`<port_dir>` = the mod project folder, default `$HOME/hzn/<mod_id>`) | Lead, when creating a port |
| `<port_dir>/` | Per-mod: `PORT.md` (behaviour table, must sit beside `horizon-mod.toml` for `check_port.py`), `TASKS.md` (task cards), `NOTES.md`, the Rust code | Agents working that mod |

## End of every session (mandatory)

1. Update the port's `PORT.md` rows and `TASKS.md` card status.
2. Add any bug to `tracker/BUGS.md`, any missing API to `tracker/API-GAPS.md`.
3. Update `our_status` for the mod in `tracker/atm10-tracker.csv`.
4. Append 3–8 lines to `tracker/JOURNAL.md`: date, agent/model, mod, what changed, what's next, anything surprising.
