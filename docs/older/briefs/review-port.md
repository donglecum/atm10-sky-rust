# Task: independent review of one of our ports: `<ID>` in `C:\dev\hzn\<ID>`

The port was written by another agent; you are the independent reviewer. You review, you do not rewrite.

Read: `PROJECT/docs/05-testing-and-verification.md` (the four review passes), `PROJECT/agents/review-checklist.md`, `PROJECT/docs/03-porting-workflow.md`. Then every file in `C:\dev\hzn\<ID>` except `target/` and `.horizon/`.

Known facts to check the port against (Horizon at pin 7ec3f5b):
- Wasm mods have NO file system access. Any "config file" or "data file" must go through a Horizon API that exists at the pin (`.horizon/sdk/api/crates/horizon-mod-vocab/src/`). Verify every such call exists and does what the code assumes.
- Every wasm hook call has a 100 ms time budget (registration 30 s); past it the game stops the mod for the session. Flag any loop over all players/entities/chunks/registry entries in a tick hook, or any unbounded work per call.
- Attachments need `&mut dyn ServerHost`.

Do:
1. Run inside the port folder and keep output tails: `cargo test`, `cargo clippy --all-targets -- -D warnings`, `cargo horizon-mod build --wasm` (first build may take 5-7 min), `cargo horizon-mod check --uses`, `cargo horizon-mod check target/horizon-mod/<ID>.hmod`, `python %USERPROFILE%/horizon-refs/horizon/.claude/skills/port-mod-to-horizon/scripts/check_port.py .`
2. The four review passes. In particular: does each PORT.md row's Evidence support its Behaviour; is every API real at the pin (`cargo horizon-mod hooks <words> --all`, the SDK source); can bad input, an offline player, an unloaded chunk, another dimension, a restart, or two players at once break it or lose data; is saved data versioned and read back safely; are `assumed:` rows honest; hot-path cost.
3. Write `C:\dev\hzn\<ID>\REVIEW.md`: table `ID | Severity (bug / risk / nit) | File:line | Finding | Suggested fix`, then a verdict: `approve`, `approve with nits`, or `changes needed`.
4. Don't edit code or PORT.md. You may add a test only to prove a finding (keep it passing, say so).

Final reply (max 30 lines): verdict, the bug/risk findings one line each, the check tails.
