# Review checklist

Use for every card in `review` and every port before delivery. Input: `PORT.md` + code only. Write findings as
`file:line: problem → suggested fix` in `<port_dir>/NOTES.md` under `## Review <card id> (<model>, <date>)`.

## Pass 1: Fidelity
- [ ] For each row the card touched: the code does exactly what the row says (trigger, condition, effect, numbers).
- [ ] Each proof proves *that row*, not something easier (e.g. a test that only checks the rule while the row claims `done`).
- [ ] Test expected values trace to evidence, not to the code's own output.
- [ ] Edge cases tested (range boundaries, zero, max, invalid config, full inventory).
- [ ] Backwards: anything the code does that no row mentions? (Undocumented behaviour = a missing row or a bug.)
- [ ] `assumed:` rows aren't marked `done`; differences are listed for the README.

## Pass 2: Safety
- [ ] No file/network/process access the README doesn't mention.
- [ ] No `unsafe` without a written reason.
- [ ] No panic/`unwrap` reachable from player input, config, packets or saved data. Bounded and fallen back with a log.
- [ ] No unbounded loops or allocations driven by input.
- [ ] Server never trusts the client for gameplay decisions.
- [ ] Cheat-like features (input changes, multiplayer advantage) off by default with a warning.
- [ ] No original Java code quoted or paraphrased (clean room, D-001).

## Pass 3: Cost
- [ ] What runs every tick/frame? Cheapest check first; no allocation when idle.
- [ ] Phase-checked hooks (`server_tick` fires twice per tick; `client_click_input` twice).
- [ ] Per-block behaviour uses a Part, not a global tick scanning the world.
- [ ] Scaling with players/entities/chunks is acceptable; no per-player cube scans every tick.
- [ ] Data/assets read in reload hooks, not on tick.

## Pass 4: Upkeep
- [ ] Native route used? Reason written in PORT.md + API-GAPS entry linked in a code comment.
- [ ] Magic numbers named (const with the evidence in a comment).
- [ ] Rules in `rules.rs` free of game types; hooks thin.
- [ ] No duplicated logic, dead code, debug leftovers, TODOs without a Debt-table entry.
- [ ] No `rust-toolchain.toml`, no crates.io copy of the API, no features in `[dependencies]`.
- [ ] Manifest: id/version only in `horizon-mod.toml`; `ported_from` present; no unknown fields.

## Verdict
- `done`: no findings, or only nits recorded.
- back to `in-progress`: list must-fix findings.
- `needs-lead`: design-level problem (wrong home, wrong scope, native route questionable).
