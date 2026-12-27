# 03: Porting workflow (the procedure)

This is Horizon's official porting skill (`REFS/horizon/.claude/skills/port-mod-to-horizon/SKILL.md`), adapted to
this project's trackers and multi-model setup. **If you are a strong model, also read the skill itself and its
`references/*.md`.** Where this page and the skill disagree on Horizon facts, the skill (and then the SDK) wins.

```
 0 Pick      choose the mod from the ROADMAP / tracker                         (lead or human)
 1 Intake    existing port? licence? size? → scope                             (lead)        GATE: human OK if real choice
 2 Behaviour PORT.md: every behaviour with evidence                            (lead + Qwen/DeepSeek for lookups)
 3 Map       every row gets a Horizon home found in the pinned SDK              (lead)        GATE: no unnamed homes
 4 Cards     split rows into task cards in TASKS.md                             (lead)
 5 Build     one card at a time: rule → test → hook → row updated               (DeepSeek / Codex)
 6 Verify    tests, clippy, check, check_port.py, independent review, play      (reviewer ≠ builder)
 7 Deliver   README differences, NOTICE, ported_from, tracker + journal          (lead)
```

Never pass a failing gate. Keep the checklist at the top of `<port_dir>/PORT.md` current.

---

## 0. Pick

- Open `tracker/ROADMAP.md` for the current wave, and `tracker/atm10-tracker.csv` for the row.
- Only pick rows with `our_status` = `todo`. Skip `use-existing` (someone already ported it, listed in
  `tracker/EXISTING-PORTS.md`), `not-needed`, and `claimed`/`in-progress` by someone else. Extending a
  `use-existing` port is a lead decision, recorded in the row's notes.
- Set `our_status = claimed`, `assigned_to = <you>`. Create the mod project (step 2 below makes it with `cargo horizon-mod new`), copy `ports/_template/*` into it, and add a row to `ports/INDEX.md`.

## 1. Intake (can end the job)

Answer these **in order**, write answers at the top of `PORT.md`:

1. **Already ported?** Look at `registry_ids` in the tracker. If set, open `REFS/horizon-mods/mods/<id>.toml`:
   read its summary, "Not yet ported" list, latest version/date, `source` repo and licence.
   - Active port (updated in the last ~30 days) → **our scope = install it, or clone its source and extend it locally** (new slices, fixes, tests; D-009).
     Read its source repo before anything else. See docs/09.
   - Abandoned (no update > 60 days, no response) or unusable → may start our own; record why in
     `tracker/DECISIONS.md`.
   - Also check whether Horizon itself already has the feature (e.g. performance, recipe viewer, minimap).
2. **Licence verdict.** Use `license_verdict` in the tracker as a *first guess* only; confirm with the mod's page and
   jar metadata (`python REFS/horizon/.claude/skills/port-mod-to-horizon/scripts/inventory.py <mod.jar>`, which reads
   metadata only, never code). Verdicts: `publishable`, `publishable-same-licence`, `private-only`, `permission-needed`.
   Assets often have a different licence than code. See docs/06.
3. **Size.** Classify: content only / a few rules / machines and menus / deep (dimensions, entities, renderers,
   many mixins). For deep: propose a **first version that is useful alone** (e.g. "the 4 basic machines + cables"),
   not the whole mod.

**Gate:** write verdict + proposed scope in `PORT.md`. Ask the human only if there's a real choice (licence
ambiguity, existing port, very large scope).

## 2. Behaviour

1. Create the mod project (outside OneDrive, see docs/02):
   `cargo horizon-mod new $HOME/hzn/<mod_id> --template wasm` (or `native` if the scope clearly needs the native
   route; omit `--template` for a data-only port). Put the path in `PORT.md` and the tracker's `port_dir`.
2. Fill the **Behaviour table** in `PORT.md`. **One row = one thing a player could notice and a test could check.**
   Write trigger, condition, effect and numbers:
   - weak: "campfires heal players"
   - good: "every 40 ticks, a player within 8 blocks of a lit campfire gets Regeneration I for 5 s"
3. Evidence for every row, strongest first:

| Tag | Means | Row can be `done`? |
|---|---|---|
| `observed:` | Seen/measured in the Java game, say how | yes |
| `data:` | From a data/asset/lang/config file in the jar; name the file | yes |
| `docs:` | Mod page, wiki, changelog; link it | yes |
| `author:` | Author/issue reply; link it | yes |
| `vanilla:` | Plain Minecraft behaviour the mod relies on | yes |
| `assumed:` | Nobody checked; write value chosen and why | **no**, at most `adapted` |

   Effect known but numbers unknown → **two rows** (effect `docs:`, numbers `assumed:`).
4. Use the per-feature checklists in `REFS/horizon/.claude/skills/port-mod-to-horizon/references/behaviour.md`
   (blocks: states, placement, waterlogging, drops, silk touch, redstone, pistons...; machines: slots, shift-click,
   hopper sides, rates, progress after reload, two players in one menu...). These are what ports usually miss.

**Gate:** every row has evidence. List the `assumed:` rows for the human. They can often check them in the Java game
in two minutes. Generate a short question list with exact steps (`/data get ...`, F3, counting 100 tries).

## 3. Map

For each row, choose the **least powerful home** that can express it:

**data files → hook or Part → capability or attachment → another mod's API → native route**

- Look each name up: `cargo horizon-mod hooks <words>` in the mod folder (searches by id, description, and
  NeoForge/Fabric/Paper names), `--all` for types/methods. Then **read the definition** in `.horizon/sdk/` (whole
  doc comment: which side, which phase, how often it fires).
- Use [04-java-to-horizon-cheatsheet.md](04-java-to-horizon-cheatsheet.md) for what to search for.
- Library dependencies: see "Libraries" in docs/04. In short: Horizon has it → a port exists in the registry (declare
  in `[dependencies]`) → write the small part yourself → port the library separately → `blocked`.
- Nothing fits → row status `blocked`, add an entry to `tracker/API-GAPS.md` with the NeoForge counterpart.
  **Don't reach for the native route to dodge a small gap.**

**Gate:** every row names an item that exists in the pinned SDK, or is `blocked` with the missing call written down.

## 4. Task cards

Split the mapped rows into cards in `<port_dir>/TASKS.md` using
[agents/task-card-template.md](../agents/task-card-template.md). Rules:

- One card ≈ one slice ≈ 1–4 rows ≈ something a workhorse model can finish in one session.
- Every card names: rows (B-ids), exact Horizon items to use (found in step 3), files to touch, test names, expected
  values **with their evidence**, the commands that must pass, and "stop and hand back if...".
- Order cards so each one leaves the build green. First card is usually "project skeleton + registration + one rule".

## 5. Build (one card at a time)

1. Write the rule in `src/rules.rs` as plain Rust, no `mod_api` types. Write its unit test first using values from
   the row's evidence (never copy output from your own code). See it fail once.
2. Wire the hook/Part in `src/lib.rs` (or a module): hooks **only translate** between game types and rules.
3. Content (blocks/items/recipes) goes in `data/` and `assets/` in **26.3 format** (see docs/07 for upgrading 1.21.1 files).
4. Run the card's commands (below). Fix until green.
5. Update the rows in `PORT.md` (status `coded` or `done`, proof column), tick the card, journal line.

Coding rules: AGENTS.md "How to work" (server decides, hot-path discipline, untrusted inputs, keep mod ids).
Don't hold a lock across a host call (client and server run on separate threads in one process, and hooks can re-enter).
Use the level's randomness, not your own RNG, so results follow the world seed.

## 6. Verify

```sh
cargo test                                  # only if the project has a Cargo.toml
cargo clippy --all-targets -- -D warnings
cargo horizon-mod build                     # add --wasm for a wasm mod
cargo horizon-mod check --uses
cargo horizon-mod check target/horizon-mod/<id>.hmod
python REFS/horizon/.claude/skills/port-mod-to-horizon/scripts/check_port.py .
```

Then the **review passes** (docs/05): fidelity, safety, cost, upkeep, done by a **different agent** than the builder,
given only `PORT.md` and the code. Then **play it** (human, or `horizon-ctl`). A row proven only by a rule test stays
`coded`.

## 7. Deliver

- Mod `README.md` with a **Differences from the original** section listing every row that isn't `done`.
- `NOTICE` (from `ports/_template/NOTICE`) + the original's licence text; `ported_from = { id, version, license, url }`
  in `horizon-mod.toml`.
- Skip `check_port.py --release` and all publishing steps: ports are private (D-008).
- Close-out note in `PORT.md`: what was seen working in game; what's `done` by test but never played; what's only
  `coded`; what differs; which Horizon build; API gaps worth reporting.
- Install it in the human's ATM10 test profile (`.hmod` into `horizon-mods/`, line in `horizon-mods.txt`) and give
  them plain play-test steps.
- Tracker: `our_status` → `partial` / `done`. Journal entry.
- Never publish or PR anything (D-008).

## Updating a port to a new Horizon build

Its own task card: `cargo horizon-mod update` (lists breakages + closest replacements) → fix → rerun all tests →
replay the main feature → add a row to the Compatibility table in `PORT.md`. Never mixed with feature work.
