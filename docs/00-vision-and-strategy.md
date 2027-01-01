# 00: Vision and strategy

## The goal

**Every mod in All the Mods 10 running natively in Horizon, as a Horizon modpack (`.hpack`). No Java.**

This is a multi-year campaign. It's achievable in pieces because:

- a quarter of ATM10 needs **no port** at all (libraries, performance mods, pack tooling, which Horizon replaces);
- another ~68 mods are **data tier** (decoration blocks, structures, ore sets) that come over mostly mechanically;
- Horizon's own team has the same goal and has already built tooling for it (see below);
- the community has already published partial ports of ~158 ATM10 mods.

## What exists upstream (as of 2026-12-17, Horizon nightly `7ec3f5b`)

| Thing | Where | What it means for us |
|---|---|---|
| Horizon's ATM10 porting design | `REFS/horizon/docs/modpacks.md` | The official plan: import → inventory → dependency order → carry-over → one agent per mod → Java oracle harness → coverage report. **Read it once.** |
| ATM10 inventory | `REFS/horizon/docs/modpacks/atm10-mods.csv` | 495 jars, each classified (content/library/...) and tiered (data/logic/machines/deep/client/none). Our tracker is built from it. |
| `horizon-port-pack` | `REFS/horizon/crates/horizon-port-pack*`, launcher "Import modpack" | Imports a pack, inventories it, fetches jars, **carries data/assets to 26.3 automatically**, writes a coverage report. Data-tier work is mostly this tool. |
| Official porting skill | `REFS/horizon/.agent/skills/port-mod-to-horizon/` | The per-mod workflow (intake → behaviour → map → build → verify → deliver) with `inventory.py` and `check_port.py`. Our workflow wraps it. |
| Registry | `REFS/horizon-mods/mods/*.toml`, playhorizon.dev/mods | 405 published projects, ~158 matching ATM10 mods (mostly partial slices, updated daily). |
| Java oracle + harness | `REFS/horizon/tools/neoforge_oracle.py`, `tools/mod_port_harness.py` | Runs the Java mod headless on NeoForge 21.1.259 and compares block/item/recipe/loot/tag facts with the Horizon port. Dev-only. |

ATM10, measured by Horizon (2026-10): **495 jars → 125 need no port, 68 data, 72 logic, 101 machines, 91 deep,
38 client.** Big systems (Create, AE2, Mekanism, Ars Nouveau, Twilight Forest, MineColonies, Refined Storage) are
deep tier and have the most dependents.

## Our strategy

1. **Don't duplicate.** For any ATM10 mod with a registry entry, start from that port: install it as is, or clone
   its source and extend it **locally** (more slices, bug fixes, tests) within its licence (D-009). A from-scratch
   port only when none exists or the existing one is unusable (record why in `tracker/DECISIONS.md`).
2. **Dependency order.** Libraries and the mods many others need first (see `tracker/ROADMAP.md`). AE2 has 9
   dependents in ATM10, Create 7, Ars Nouveau 6, Mekanism 5.
3. **Cheapest wins early.** Data-tier mods with no port yet go through `horizon-port-pack` first: fast progress,
   and they teach us the toolchain.
4. **Slices, not whole mods.** A "port" of Mekanism is dozens of slices over months. Each slice is useful alone
   and tested. Ship the smallest useful first version.
5. **Organised for cheap models.** The lead (strongest model) does intake, behaviour research, mapping and task
   cards. Workhorse models implement one card at a time. A separate agent reviews. See `agents/roles.md`.
6. **Private use only (D-008).** Every port is for the human's own machine; nothing is published. Horizon's own
   pipeline works the same way (local ports of the player's own jars stay local). Licences still matter for what
   we may *copy* (see docs/06), but the publishing rules don't apply unless the human someday decides to share.
7. **The human isn't a programmer (D-010).** Agents make the technical calls; the human approves, runs given
   commands, and play-tests.

## Phases

| Phase | Goal | Exit criteria |
|---|---|---|
| **0: Setup** | Toolchain works on this Windows machine; refs cloned; one template mod builds, runs and is played | `docs/02` checklist all green; JOURNAL entry |
| **1: Learn** | Port one tiny logic-tier mod end to end, by the book; carry one data-tier mod with `horizon-port-pack` | Both `played:` in a test world; lessons added to docs/08 |
| **2: Data sweep** | Every data-tier ATM10 mod carried or ported (68) | Tracker shows data tier done/partial; bugs logged |
| **3: Foundations** | The libraries/APIs the big mods need are mapped or ported; extend the existing big-mod ports locally | API-GAPS triaged; dependents unblocked |
| **4: Campaigns** | Deep-tier systems, one campaign per big mod, many slices each | Per-mod coverage in PORT.md |
| **5: The pack** | An ATM10-Horizon `.hpack` that loads, with a coverage report and known-differences list | Pack loads, world plays, coverage published |

Phases overlap. Phase 0–1 must be done before handing work to cheap models.

## What "done" means for the dream

The pack is "done" when every ATM10 mod is `done`, `not-needed`, or `partial` with its differences written down, and
a player can start a world and progress. Expect `partial` for a long time. The coverage report keeps that honest.

## Realities to keep in mind

- **Version gap:** ATM10 is 1.21.1; Horizon is 26.3. Some mods have newer 26.x NeoForge builds (AE2 has a
  26.3 alpha). When observing behaviour, prefer the newest version that matches what ATM10 players expect, and note
  which version a row describes.
- **Horizon moves daily.** Ports pin an exact build. Updating the pin is its own task (`cargo horizon-mod update`).
- **KubeJS / pack scripts aren't translated.** ATM10's recipe/tag changes come from scripts. Horizon's plan is to
  export the *final* recipe/tag/loot registries from the Java oracle. That's phase 5 work.
- **Licences:** of the ~369 ATM10 mods that need porting, roughly a third are permissive, a sixth copyleft, and a
  large share All-Rights-Reserved, custom or unknown (see `tracker/STATUS.md`). This decides what can be published,
  not what can be played privately.
