# 02: Environment setup (Windows 11, this machine)

State checked 2026-12-17. Re-check with the commands in **Verify** before trusting it.

## What's already installed

| Tool | State on this machine | Notes |
|---|---|---|
| Rust | `cargo 1.100.0`, host **`x86_64-pc-windows-msvc`** | See **The MSVC vs GNU problem** below |
| Python | 3.11.9 | Runs our scripts and Horizon's `inventory.py` / `check_port.py` |
| Java | OpenJDK 25 | Only needed for observing Java mods / the oracle (dev only) |
| git + gh | installed, gh logged in | |
| Horizon launcher | 0.2.110 at `%LOCALAPPDATA%\Programs\Horizon Launcher\horizon-launcher.exe` | Has a full CLI (`--help`) |
| Horizon builds | `%APPDATA%\horizon-launcher\versions\nightly-2026-12-13-7ec3f5b\` (and an older 11-08) | Contains `horizon-client.exe`, `horizon-server.exe`, `horizon-ctl.exe`, `horizon-prepare.exe` |
| Prior modpack import | `%APPDATA%\horizon\ports\better-mc-fabric-bmc2\` | A test run of the launcher's Import modpack (Better MC, Fabric 1.20.1) |
| `cargo-horizon-mod` | **not installed yet** | Step 2 |
| wasm target | **not installed yet** | Step 1 |

## ⚠ The project folder is inside OneDrive

`PROJECT` is under `OneDrive\Desktop`. Rust `target/` folders are gigabytes of small files that OneDrive will try
to sync, and the path contains spaces. Native build tools prefer simple paths. **Recommended:** keep docs here,
but create mod source projects in a short path **outside OneDrive**, e.g. `C:\dev\hzn\<mod_id>\`, and record that
path in the port's `PORT.md` (`port_dir` column in the tracker). See `tracker/DECISIONS.md` D-003.

## Step 1: Rust targets

```powershell
rustup target add wasm32-unknown-unknown            # needed by `cargo horizon-mod check` and wasm builds
```

### The MSVC vs GNU problem (native builds on Windows)

Horizon's SDK releases ship Windows **native** slices only for `x86_64-pc-windows-gnu`
(`api-x86_64-pc-windows-gnu.tar.xz`, `engine-...-gnu`, `runtime-...-gnu`). This machine's Rust is **msvc**. So:

- `cargo horizon-mod build` / `run` of a **native** mod with the msvc toolchain → `missing SDK assets`.
- **WebAssembly mods are unaffected.** That's one more reason wasm is our default.
- To build/run native mods locally, install the GNU toolchain the tool asks for, e.g.
  `rustup toolchain install <VERSION>-x86_64-pc-windows-gnu` (use the exact version `cargo horizon-mod` reports),
  and run cargo with `+<that toolchain>`, **or**
- let the **launcher** build it: `horizon-launcher native-build <mod folder> --instance "<name>" --trust-native-code`.
  The launcher uses its own pinned portable GNU toolchain (`horizon-launcher rust status` / `rust install`), not the
  system Rust. `--trust-native-code` needs the human's OK (AGENTS.md rule 6).

## Step 2: Install `cargo-horizon-mod`

Install it from the **same commit as the SDK you pin** (the current Nightly at time of writing is shown; check
`gh release list -R horizon-rust/horizon` for the newest `sdk-<commit>`):

```powershell
cargo install --locked --git https://github.com/horizon-rust/horizon --rev 7ec3f5b46c2cd06bff377e8080bffef3e7edff19 cargo-horizon-mod
```

Without `--rev` you get `main`, which can be ahead of any SDK. The registry's reviewed revision is in
`REFS/horizon-mods/.github/horizon-rev`. Use it when preparing a registry submission.

## Step 3: Reference clones

```powershell
python scripts/update_refs.py          # → %USERPROFILE%\horizon-refs  (≈700 MB, shallow clones)
python scripts/refresh_tracker.py      # rebuild tracker/atm10-tracker.csv + STATUS.md from the fresh registry
```

Re-run both weekly (Horizon and the registry change daily).

## Step 4: Game resources (needs your Minecraft)

Horizon builds resources from your own Minecraft 26.3 install: start vanilla 26.3 once in the official launcher,
then let the Horizon launcher prepare (it does this on first play), or
`horizon-launcher prepare`. For headless testing, `horizon-prepare.exe --prepare --complete` from the nightly
folder (see `--help` for paths). `cargo horizon-mod run -- --resources <dir with horizon-resources.json>`
needs that prepared folder.

## Step 5: Agent control (optional, powerful)

- `horizon-ctl.exe` (in the nightly folder) starts and drives the game from a terminal: launch offscreen/headless,
  send keys/mouse, read `state` and `entities`, take screenshots. Used for `played:` proof without a human.
  See docs/05.
- `horizon-launcher mcp` serves MCP for AI agents; `horizon-launcher agent-config --client claude-code` (or
  `codex`) prints the config to add it. Refused while "No AI" is on (`horizon-launcher no-ai`).

## Step 6: First smoke test (Phase 0 exit)

```powershell
mkdir C:\dev\hzn ; cd C:\dev\hzn
cargo horizon-mod new hello_port --template wasm
cd hello_port
cargo horizon-mod hooks player logged in        # proves the offline hook search works
cargo test
cargo horizon-mod build --wasm
cargo horizon-mod check target/horizon-mod/hello_port.hmod
```

Then copy the `.hmod` into an instance's `horizon-mods/` folder, add `mod.hello_port:true` to `horizon-mods.txt`,
start a throwaway world, and see it work. Record the result in `tracker/JOURNAL.md`.

**Done 2026-12-17:** `C:\dev\hzn\hello_port` built (first wasm build ≈4 min; later builds are fast). The standard
test instance is **Port Test** (`horizon-launcher instance create "Port Test"`), game folder
`%APPDATA%\horizon\instances\port-test\`. Agents install test mods there (`horizon-mods\<id>.hmod` + a
`mod.<id>:true` line in `horizon-mods.txt`), **never** in the main `Horizon` instance with the human's real worlds.

## Verify (run any time)

```powershell
cargo --version ; rustc -vV | findstr host ; rustup target list --installed
cargo horizon-mod --help
& "$env:LOCALAPPDATA\Programs\Horizon Launcher\horizon-launcher.exe" versions
& "$env:LOCALAPPDATA\Programs\Horizon Launcher\horizon-launcher.exe" rust status
gh release list -R horizon-rust/horizon --limit 5
```

## Setup checklist (copy into JOURNAL when done)

```
- [ ] wasm32-unknown-unknown target installed
- [ ] cargo-horizon-mod installed at the pinned rev
- [ ] REFS cloned (scripts/update_refs.py) and tracker refreshed
- [ ] Minecraft 26.3 owned, started once; Horizon resources prepared
- [ ] Decision made: mod source location (D-003) and native toolchain (GNU rustup vs launcher-only)
- [ ] Smoke-test wasm mod built, checked, loaded in a throwaway world
- [ ] (optional) horizon-ctl headless launch works; launcher MCP configured for agents
```
