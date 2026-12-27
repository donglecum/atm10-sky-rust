# Task: independent review of our WITS port (task card wits-03)

WITS ("What Is This Structure?") is our first finished port: a WebAssembly Horizon mod in `C:\dev\hzn\wits` adding `/wits` (lists structures at the player's position) and `/witsop <dimension> <location>` (operators). It was written by another model; you are the independent reviewer. You review, you do not rewrite.

Read also: `PROJECT/docs/05-testing-and-verification.md` (the four review passes), `PROJECT/agents/review-checklist.md`, `PROJECT/docs/03-porting-workflow.md`. Then read every file in `C:\dev\hzn\wits` (except `target/` and `.horizon/`): `horizon-mod.toml`, `src/lib.rs`, `src/rules.rs`, `PORT.md`, `TASKS.md`, `NOTES.md`.

Do:
1. Run, inside `C:\dev\hzn\wits`, and keep the output tails: `cargo test`, `cargo clippy --all-targets -- -D warnings`, `cargo horizon-mod build --wasm`, `cargo horizon-mod check --uses`, `cargo horizon-mod check target/horizon-mod/wits.hmod`, `python %USERPROFILE%/horizon-refs/horizon/.claude/skills/port-mod-to-horizon/scripts/check_port.py .`
2. Do the four review passes from docs/05. In particular: does every PORT.md row's Evidence actually support its Behaviour? Is every API used real at the pin (verify with `cargo horizon-mod hooks ... --all` / `.horizon/sdk/`)? Any way a bad argument, unloaded chunk or odd input could panic or misbehave? Any wasted work on a hot path? Are `assumed:` rows honestly marked?
3. Write your findings to `C:\dev\hzn\wits\REVIEW.md`: a table `ID | Severity (bug / risk / nit) | File:line | Finding | Suggested fix`, then a verdict line: `approve`, `approve with nits`, or `changes needed`.
4. Do not edit the code or PORT.md yourself. You may add tests only if a finding needs proof; if you do, say so and keep them passing.
