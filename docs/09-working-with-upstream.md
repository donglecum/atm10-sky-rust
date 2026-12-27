# 09: Working with upstream (existing ports, API gaps, the registry)

**This project is private (D-008).** We use other people's ports and Horizon's docs, but we don't publish, open
PRs, file issues or message anyone unless the human explicitly asks. The "Filing API gaps" and "Publishing" sections
below are kept for that day only. Until then, gaps just go in `tracker/API-GAPS.md`.

## The community is ahead of us. Use it

About 158 ATM10 mods already have registry entries, most updated within days. Typical state: **slices** (e.g.
Mekanism 0.2.61 = 4 machines + a configurator; AE2 preview = ME drive/terminal/inscriber/meteorites). Many authors
work with AI agents and publish detailed changelogs and "Not yet ported" lists.

### Before porting a mod that has an entry

1. Read `REFS/horizon-mods/mods/<id>.toml`: `summary`, `description` ("Not yet ported" list), `[[versions]]` dates
   and changelogs, `license`, `source`, `owners`.
2. Clone its `source` repo into `C:\dev\upstream\<id>` (read-only for study). Read its README, its `PORT.md` if any,
   tests, and how it maps NeoForge ideas to hooks. **This is the fastest way to learn the API.** Copying from a Rust
   port is fine **within its licence** (keep notices; LGPL/GPL code stays under that licence).
3. Decide (write in `PORT.md` + `tracker/DECISIONS.md` if non-obvious):
   - **Extend locally**: clone it, pick a "Not yet ported" item, port it as a slice in our local copy. Best default. (No PR: D-008.)
   - **Use as dependency**: if we only need its API (e.g. `create_reborn` for Create add-ons), declare it in
     `[dependencies]`.
   - **Own port**: only if abandoned (>60 days no update, no reply), licence-incompatible with our plans, or
     architecturally unusable. Say why.
4. Check that its pin is close to ours. Older pins use retired formats (`native/` folders, `[[inject]]`, API 0.1).

### Patterns we see in good registry ports (copy these habits)

- A pure-Rust runtime/rules module with many unit tests; hooks thin.
- "Red first" tests: show the test failing before the fix.
- Byte-identical double package builds as a reproducibility check.
- Honest "Not yet ported" / "Differences" lists in the description.
- Licence measured from the jar **and** the source tag, with the evidence recorded.
- Generated or stand-in art when the original art's licence doesn't allow redistribution.

## Filing API gaps (hook requests)

When a row is `blocked` because Horizon lacks something:

1. Add it to `tracker/API-GAPS.md` (one entry per missing capability, list every port/row it blocks).
2. Search open issues at <https://github.com/horizon-rust/horizon/issues> (`gh issue list -R horizon-rust/horizon --search "mod API <words>"`).
   If one exists, link it in API-GAPS and stop.
3. Otherwise draft (in API-GAPS) an issue titled **`mod API: <what is missing>`** containing: the call/hook needed,
   what the mod does with it (player-visible), the **NeoForge or Fabric counterpart**, and which ATM10 mods need it.
   Upstream guide for adding a hook: `REFS/horizon/docs/mod-api/adding-a-hook.md`.
4. The human posts it. Record the issue URL in API-GAPS.

Good gap reports help every later port. Gaps affecting many ATM10 mods (Curios, GeckoLib, guide books, entity types)
are high-value.

## Publishing to the registry (only with human approval)

Prerequisites: licence allows it (docs/06), `check_port.py . --release` passes, source in a **public repo**,
`ported_from` + `NOTICE` + licence text present.

1. Human attaches `<id>.hmod` to a GitHub release of the port's repo.
2. PR to <https://github.com/horizon-rust/horizon-mods> adding `mods/<id>.toml` with a `[[versions]]` record:
   `version`, `file`, `sha256` (`sha256sum <file>`), linking the release asset URL in the PR description. Follow the
   registry's **current** README (`REFS/horizon-mods/README.md`) and `AGENTS.md` there.
3. Before submitting, check with the reviewed engine revision:
   `cargo install --locked --git https://github.com/horizon-rust/horizon --rev "$(cat REFS/horizon-mods/.github/horizon-rev)" cargo-horizon-mod`
   then `cargo horizon-mod check target/horizon-mod/<id>.hmod`.
4. Page needs: description 50–10,000 chars, 1–3 categories, ≤10 lowercase tags, square PNG icon 64–1024 px ≤256 KiB.
5. Say an AI agent helped, the way the repo's `AGENTS.md` asks.
6. Native mods get a security review by registry reviewers. Every version of every mod is reviewed.

## Etiquette

- Don't open a duplicate port of an active one without talking to its author (via the human).
- Credit everyone. Never imply original authors endorse a port.
- Horizon's Discord (discord.gg/playhorizon) is where porters coordinate. The human can ask there; agents can't.
