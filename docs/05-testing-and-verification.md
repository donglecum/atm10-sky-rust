# 05: Testing and verification

Source: Horizon's `references/verify.md` (porting skill) and book `concepts/testing.md`. Read those for depth.

## Three levels of proof

| Proof | Is | Shows | Doesn't show |
|---|---|---|---|
| `rule:test_name` | A plain-Rust unit test of `rules.rs` | The rule gives the expected answer | That the game ever calls it |
| `host:test_name` | A test that fires the hook on `mod_api::testing::FakeHost` | The hook reads/writes what it should | That the real game behaves like the fake |
| `played:<build> <what was seen>` | Someone (human or `horizon-ctl`) tried it in game | It works for a player on that build | Cases nobody tried |

**Status rules:** only `rule:` → `coded`. `host:` or `played:` → can be `done`. Data files (a recipe, a model) are
`coded` until seen in game. Horizon's first skill-made port passed every rule test while the mod did nothing in
game. That's why `played:` matters.

## Writing tests that mean something

- Expected values come **from the row's evidence**, never from running your code and copying its output.
- Test edges: just inside/outside a range, zero, max, invalid config, full inventory, empty input.
- Name the test in the PORT.md row; `check_port.py` looks for it in the source.
- Break the rule once and watch the test fail, so you know it can.

## FakeHost (hook-level tests)

`Cargo.toml`:

```toml
[dependencies]
horizon-mod-api = { path = ".horizon/sdk/api/crates/horizon-mod-api" }

[dev-dependencies]
horizon-mod-api = { path = ".horizon/sdk/api/crates/horizon-mod-api", features = ["testing"] }
```

Only in `[dev-dependencies]`. Features in `[dependencies]` are refused by native builds (`E_NATIVE_FEATURES`).
`FakeHost` fakes: `registries`, `players`, `level` (blocks, block entities with item slots/tanks/energy,
entities), `commands`, `messages`, `journal` (transactions), plus `sounds` and `game_events`. It does **not** model
everything (e.g. mob effects). Unsupported methods **panic with their name**. Rows needing those stay `coded` and
go on the play list. Full example: book `concepts/testing.md`.

## The command ladder (every card ends with this)

```sh
cargo test
cargo clippy --all-targets -- -D warnings
cargo horizon-mod build              # --wasm for wasm mods
cargo horizon-mod check --uses
cargo horizon-mod check target/horizon-mod/<id>.hmod
python REFS/horizon/.claude/skills/port-mod-to-horizon/scripts/check_port.py .
```

Paste the **tail of each command's output** (pass/fail lines) into the card's result section. Never write "tests
pass" without the output.

## Playing it (human)

Give the human exact steps. Use a **throwaway world and instance**, never their real saves.

1. Put `<id>.hmod` into the instance's `horizon-mods/` folder; add `mod.<id>:true` to `horizon-mods.txt`.
   (Native mod: `horizon-launcher native-build <folder> --instance "<test instance>" --trust-native-code` after
   the human agrees.)
2. Always try: the main feature; the feature turned off/config changed; **save, quit, reload**; death and dimension
   change if state hangs on the player; a second player or dedicated server if the mod touches the server.
3. Record `played:<build> <what was seen>` in the row.

## Playing it without a window (`horizon-ctl`, agents)

Needs the human's OK and a matching installed build. Summary of Horizon's procedure:

1. Copy the installed version folder matching the pin to a scratch place; prepare resources there with
   `horizon-prepare --prepare --complete` from the human's own game files (`--help` for paths).
2. Isolate everything: scratch dirs in `HORIZON_HOME`, `HORIZON_LAUNCHER_HOME`, `XDG_DATA_HOME`,
   `XDG_CONFIG_HOME`, plus `HORIZON_NO_AUDIO=1` and `--game-dir`. **Never touch real worlds.**
3. `.hmod` in `<game-dir>/horizon-mods/`, `mod.<id>:true` in `<game-dir>/horizon-mods.txt`.
4. `horizon-ctl --socket <path> launch --game <client> --offscreen --creative --world T --test-terrain --wait --resources <prepared> --game-dir <dir>`
   (`--headless` is lighter but skips client-only `[[jar]]` files).
5. Build a bare arena with commands; act with `key`, `mouse`, `click-at`; read with `state` and `entities`.
   `NoAI` targets with known health turn damage into numbers.
6. Compare with the row's numbers (count ticks between two `state` calls), save/quit/reopen, look at a screenshot,
   read the log for warnings about your files.

Alternative: the launcher's MCP server (`horizon-launcher mcp`, docs/02 step 5).

## Review passes (a different agent than the builder)

Give the reviewer **only** `PORT.md` and the code, not the builder's reasoning. Four separate passes:

1. **Fidelity:** for each `done`/`coded` row, does the code do exactly this, and does its proof show *this* or
   something easier? Backwards: what does the code do that no row mentions?
2. **Safety:** undocumented file/network/process access; `unsafe`; panics reachable from player input, config or
   data; unbounded loops/allocations; trusting the client on the server; cheat-like features on by default.
3. **Cost:** what runs every tick/frame; how it scales with players, entities, loaded chunks.
4. **Upkeep:** native-route use and its reason; unnamed magic numbers; duplicated logic; leftovers.

Findings go in the port's `NOTES.md` with file:line. Bugs found → `tracker/BUGS.md`. Things left for later → the
Debt table in `PORT.md`, with what goes wrong if nobody returns. Use [agents/review-checklist.md](../agents/review-checklist.md).

## Data-tier harness (oracle vs port)

For carried content, Horizon compares facts exported from the Java mod running headless on NeoForge 21.1.259
against what Horizon loads: blocks, properties, sounds, shapes, drops, placement, tags, recipes, items. Dev-only,
needs a Horizon checkout and the jars:

```sh
python3 tools/neoforge_oracle.py export --jars <mods> --deps <libs> --out <work>/oracle/facts.json
cargo run -p horizon-port-pack-cli -- carry <work> --resources <prepared 26.3 resources>
python3 tools/mod_port_harness.py --work <work>
```

Result per mod: `<work>/mods/<id>/harness/result.json`. See docs/07.

## Compatibility with other builds

`cargo horizon-mod fits --build <build>` checks declarations only. After moving a pin: rerun tests, replay the
main feature, add a row to PORT.md's Compatibility table. List only builds you actually checked.
