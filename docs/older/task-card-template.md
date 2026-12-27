# Task card template

Cards live in `<port_dir>/TASKS.md`, newest last. The lead writes them; an implementer must be able to finish one
in a single session **without making any design decision**. If you'd have to guess something to do the card, the
card is incomplete: set it to `needs-lead`.

````markdown
## CARD <mod_id>-<NN>: <short title>
- Status: todo
- Rows: B3, B4  (from PORT.md)
- Depends on: <mod_id>-<NN-1> (must be done) | none
- Suggested model: implementer | scout
- Port dir: $HOME/hzn/<mod_id>   ·   Horizon pin: <40-hex commit>

### Goal
One or two sentences a player would understand. E.g. "Right-clicking a lit campfire with a bucket of water puts it out
and gives back an empty bucket."

### Horizon items to use (looked up by lead at the pin above)
- `<hook or Part method>`: <one line on what it gives; side; phase/frequency caveats>
- `<type/method>`: ...
- Book page(s): `REFS/horizon/docs/modding/src/<path>.md`
- Similar code in another port (optional): <repo/file>

### Do
1. In `src/rules.rs`: add `fn <name>(...) -> ...` implementing <exact rule>.
2. Tests (write first, see them fail): `<test_name_1>` expects <value> (evidence: <tag + source>);
   `<test_name_2>` edge case <...>.
3. In `src/lib.rs`: wire `<hook/Part>` → call the rule → <apply result via host method>.
4. Data/assets (if any): `data/<id>/...` in 26.3 format: <what>.

### Don't
- Don't touch: <files/areas outside scope>.
- Don't use the native route. Don't add dependencies. <other card-specific limits>

### Done when (all must pass; paste output tails below)
```sh
cargo test
cargo clippy --all-targets -- -D warnings
cargo horizon-mod build --wasm        # or without --wasm for native
cargo horizon-mod check --uses
cargo horizon-mod check target/horizon-mod/<id>.hmod
python REFS/horizon/.claude/skills/port-mod-to-horizon/scripts/check_port.py .
```
- PORT.md rows B3, B4 updated: status `coded` (rule test only) or `done` (host test / played), proof filled in.

### Stop and hand back if
- An item listed above doesn't exist or has a different signature at the pin → `needs-lead`.
- The same error survives 3 attempts → `blocked`, write NOTES.md.
- The rule's expected values look wrong to you → `needs-lead` with your reasoning; don't "fix" the evidence.

### Result (filled by implementer)
- Model/agent: ...
- Commands: (paste last lines of each)
- Notes: ...
````
