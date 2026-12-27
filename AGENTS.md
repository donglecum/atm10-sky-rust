# AGENTS.md: rules for every AI agent

Read [START_HERE.md](START_HERE.md) first if you haven't this session. These rules are short on purpose. Follow
them exactly. If a rule blocks you, stop and write why in the port's `NOTES.md` and `tracker/JOURNAL.md`.
Don't work around it.

## Hard rules (never break)

1. **No original Java code.** Never decompile, open, read, search, quote or paraphrase a Java/Kotlin mod's source
   or class files, even if it's open source and even if a web page shows it. Use: the mod's public page, wiki,
   changelog, its **data/asset files** (JSON, lang, textures, structure NBT, generated configs), and observed
   in-game behaviour. Reading other **Horizon Rust ports** is fine (respect their licence).
2. **Never guess an API name.** Before using any hook, type, method or manifest field, find it in the pinned SDK:
   `cargo horizon-mod hooks <words>` (add `--all` for types/methods), or search `.horizon/sdk/`. If the doc and the
   SDK disagree, **the SDK wins**. If you can't find it, it doesn't exist. Mark the row `blocked` and add it to
   `tracker/API-GAPS.md`.
3. **Never invent behaviour.** Every behaviour row needs evidence (`observed:`, `data:`, `docs:`, `author:`,
   `vanilla:`). A number nobody checked is `assumed:` and is reported as such, never as "faithful".
4. **One slice at a time.** A slice = one behaviour row (or a few that only make sense together), from rule to
   passing test to updated row. Don't start the next slice with a failing build.
5. **Don't touch `REFS`.** The reference clones are read-only mirrors. Never edit, commit or build inside them.
6. **Ask the human before:** accepting the Minecraft EULA, downloading mod jars (except ATM10's own jars for private
   porting: allowed by D-013), building with
   `--trust-native-code`, contacting a mod author, opening a PR/issue upstream, publishing anything.
7. **No secrets** in any file here (tokens, passwords, account files). Never open `$HOME/.local/share/horizon-launcher/accounts.json`.
8. **Don't claim done without proof.** `done` needs a `host:` test or a `played:` record. A rule test alone = `coded`.

## Who you're working for (read this)

- **The human is not a programmer** (D-010). You write, build, test and debug everything. Don't ask them to read
  code, pick a library, or choose between technical options. Decide, and record non-obvious decisions in
  `tracker/DECISIONS.md`.
- When you need them, ask **plain-language yes/no questions** with your recommendation, or give **exact copy-paste
  commands** (PowerShell, with the `cd` into the right folder first) and say what they should see.
- **Test in the game yourself first** on the home server (docs/11): commands, chat, mining, logs, and screenshots
  for textures/GUIs. Only ask the human for judgement calls (feel, "is this like the Java mod"). On the server touch only `~/horizon/` and `~/.local/share/horizon*/` (D-012).
- For play-testing, give numbered steps a non-gamer-programmer can follow: what to click, what to type in chat, what
  should happen. Ask them to report what they saw, or to paste the log.
- **What is shared where** (D-022): guides, trackers and issues are public; mod code is in the private repository. Never commit
  original jars, textures, models, recipes or pack scripts, and never submit to a registry or contact authors without the owner's yes.

## How to work

- Start from a **task card** (`<port_dir>/TASKS.md`). If there's none, you're the lead: write cards first
  ([agents/task-card-template.md](agents/task-card-template.md)).
- Follow [docs/03-porting-workflow.md](docs/03-porting-workflow.md). Don't skip gates.
- Put game rules in plain Rust with no game types (`src/rules.rs`), hooks only translate. Test rules with
  `cargo test` in milliseconds.
- The server decides gameplay; the client only displays.
- Hot paths (tick, render, movement): cheapest check first, allocate nothing when there's nothing to do.
- Config, packet and save data are untrusted: clamp, fall back, log. A typo must never crash a world.
- Keep the original mod id when data files or other mods depend on it.
- Prefer, in order: **data files → hook or Part → capability/attachment → another mod's API → native route**.
  The native route (`[[native.mixin]]`) ties a mod to one exact Horizon build: last resort, explain why in PORT.md.
- **Native is the shape we ship** (D-016): write portable `mod_api` code that would also build as wasm, but build it with
  `[native]`. Never hold a lock while calling the host or your own helpers that lock: natively that freezes the game
  (run `python3 scripts/audit_locks.py <id>`). Never use `register_load_conditions` (BUG-0011). If you use
  `entity_tick_pre/post`, also implement `entity_tick_listened` (BUG-0013).

## Commands you will use (from a mod project folder)

```sh
cargo horizon-mod hooks <words>          # look up hooks by name/description/NeoForge name (offline, pinned build)
cargo horizon-mod hooks <words> --all    # also types and methods
cargo test
cargo clippy --all-targets -- -D warnings
cargo horizon-mod build                  # (--wasm for a wasm mod) -> target/horizon-mod/<id>.hmod
                                         # wasm: build FIRST; it writes the [wasm] table `check` needs
cargo horizon-mod check --uses
cargo horizon-mod check target/horizon-mod/<id>.hmod
python REFS/horizon/.claude/skills/port-mod-to-horizon/scripts/check_port.py .
```

## When stuck

1. Look in [docs/08-troubleshooting.md](docs/08-troubleshooting.md) for the error text.
2. Search `tracker/BUGS.md` and the `NOTES.md` of every port listed in `ports/INDEX.md` for it. Someone may have solved it.
3. Search how existing ports did it: `REFS/horizon-mods/mods/<id>.toml` → its `source` repo (a Rust port).
4. Search the modding book: `REFS/horizon/docs/modding/src/` (index for agents: `llms.txt`).
5. **Three failed attempts at the same error → stop.** Write what you tried in the port's `NOTES.md`, set the
   task card to `blocked`, and hand back. A smarter model or the human picks it up. Don't loop.

## Writing style for files here

- Plain English, short sentences, concrete numbers. Write so a cheaper model can follow without guessing.
- Dates as `YYYY-MM-DD`. Name the Horizon pin (commit) whenever a statement depends on the build.
- Update existing files; don't create parallel ones (no `NOTES2.md`, no `new-plan.md`).
