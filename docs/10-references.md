# 10: References

`REFS` = `$REFS` (made by `scripts/update_refs.py`; exact commits in `REFS/REFS-VERSIONS.md`).
Prefer the local copy (fast, offline, pinned); use URLs for things not cloned.

## Official Horizon

| What | Local | URL |
|---|---|---|
| Game repo | `REFS/horizon` | https://github.com/horizon-rust/horizon |
| Website, install, docs | | https://playhorizon.dev · https://playhorizon.dev/docs/ |
| Mod catalogue (web) | | https://playhorizon.dev/mods |
| Discord | | https://discord.gg/playhorizon |
| Releases (launcher, nightlies, `sdk-<commit>`) | | https://github.com/horizon-rust/horizon/releases |
| Registry | `REFS/horizon-mods` | https://github.com/horizon-rust/horizon-mods |
| Mod template (Veinminer) | `REFS/horizon-mod-template` | https://github.com/horizon-rust/horizon-mod-template |
| horizon-mixins (native route tool) | `REFS/horizon-mixins` | https://github.com/horizon-rust/horizon-mixins |
| Example mods | `REFS/example-*` | wayfarer-stones, big-nukes, horizon-atlas (all under horizon-rust) |
| Sample machine mod | | https://github.com/arismoko/horizon-machine-sample |

## The files that matter most inside `REFS/horizon`

| Path | What |
|---|---|
| `.claude/skills/port-mod-to-horizon/SKILL.md` | **Official porting skill.** Our workflow is based on it |
| `.claude/skills/port-mod-to-horizon/references/{behaviour,mapping,libraries,verify,licences-and-publishing}.md` | Its detailed guides |
| `.claude/skills/port-mod-to-horizon/scripts/inventory.py` | Reads a jar's metadata + file census (never code) |
| `.claude/skills/port-mod-to-horizon/scripts/check_port.py` | Checks a port's `PORT.md` against its tests; `--release` for publishing |
| `.claude/skills/port-mod-to-horizon/assets/{PORT.md,NOTICE}` | Templates (ours in `ports/_template/` are extended copies) |
| `docs/modpacks.md` | **Porting packs; ATM10 measured.** Pipeline, oracle, harness, coverage, licences |
| `docs/modpacks/atm10-mods.csv` | ATM10 inventory (source of our tracker) |
| `docs/modding/src/SUMMARY.md` | Table of contents of the modding book |
| `docs/modding/src/llms.txt` | Agent index of the book |
| `docs/modding/src/start/` | First content / native / wasm mod, writing hooks |
| `docs/modding/src/concepts/` | Hooks & host, load phases, Parts, capabilities, attachments, transactions, registry keys, native route, testing |
| `docs/modding/src/how-to/` | Task pages: items, world, entities, client, settings, publishing, native-mods/* |
| `docs/modding/src/reference/manifest.md` | Every `horizon-mod.toml` field |
| `docs/modding/src/reference/fml-loader-apis.md` | FML APIs → Horizon routes |
| `docs/modding/src/reference/registry-index.md` | Registry index + `.hpack` format |
| `docs/modding/examples/` | Compilable example hooks (greeter, multiblocks, worldgen, widget screen...) |
| `docs/mod-api/agent-rules.md` | Upstream's short rules for agents |
| `docs/mod-api/adding-a-hook.md` | How hooks get added (for API gap requests) |
| `docs/native-mods.md`, `docs/mods.md` | Native mod overview; Java-bridge note |
| `docs/datapack-upgrade.md` | Upgrading data packs to 26.3 |
| `crates/horizon-mod-api/` | The API source (your pinned copy is `.horizon/sdk/` in a mod project) |
| `crates/horizon-port-pack*/` | Pack import/carry tool |
| `crates/cargo-horizon-mod/` | The `cargo horizon-mod` tool |
| `tools/neoforge_oracle.py`, `tools/mod_port_harness.py` | Java oracle + data-tier harness (dev only) |
| `AGENTS.md`, `CONTRIBUTING.md` | Rules for contributing to Horizon itself |

## Registry

| Path | What |
|---|---|
| `REFS/horizon-mods/mods/<id>.toml` | One project: kind, summary, description, licence, source repo, versions + changelogs |
| `REFS/horizon-mods/MOD-POLICY.md` | What can be published (ports, licences, cheats, takedowns) |
| `REFS/horizon-mods/README.md`, `REVIEWING.md`, `AGENTS.md` | How to submit; what reviewers block on |
| `REFS/horizon-mods/.github/horizon-rev` | The engine revision the registry checks against |

## ATM10

| What | URL |
|---|---|
| CurseForge page | https://www.curseforge.com/minecraft/modpacks/all-the-mods-10 |
| Pack repo (configs, KubeJS, `config/crash_assistant/modlist.json`) | https://github.com/AllTheMods/ATM-10 |
| Loader | NeoForge 21.1.x (Minecraft 1.21.1); Horizon's oracle uses 21.1.259 |

## Third-party / community (unofficial; check before trusting)

| What | URL | Note |
|---|---|---|
| Sunrise (a Horizon-derived platform) | https://playsunrise.net | Some mods target both; `pluto_lib` in the registry bridges APIs |
| arismoko/horizon-rust-mods | https://github.com/arismoko/horizon-rust-mods | Now a Sunrise fork; older Horizon formats |
| ferrite-horizon, horizon-mod-api (Qwerner88880) | (repos gone as of 2026-12-17) | Ignore; use the official API |
| Unofficial download sites (horizonmc.info, 9minecraft) | | **Not official.** Download Horizon only from playhorizon.dev or GitHub releases |

## Tools on this machine

| Tool | Path |
|---|---|
| Launcher CLI | `%LOCALAPPDATA%\Programs\Horizon Launcher\horizon-launcher.exe` (`--help`) |
| Installed builds | `$HOME/.local/share/horizon-launcher/versions/nightly-*/` (`horizon-ctl.exe`, `horizon-prepare.exe`, `horizon-client.exe`, `horizon-server.exe`) |
| Game folder | `$HOME/.local/share/horizon/` (`ports\` = modpack work dirs) |
