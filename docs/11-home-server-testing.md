# 11: Testing in the game yourself, on the home server (no human needed)

Since 2026-12-18 agents can play-test ports **without the human** (D-012). Horizon's agent control drives a real game:
run commands, read chat, move, mine, open inventories, read the player's state. The game runs **headless** (no window,
no screen) on the home server.

Use this for every `played:` proof you can get: commands, chat text, block/item behaviour, mining times, log errors,
**and how things look** (screenshots: textures, models, GUIs, tooltips). Ask the human only for judgement calls
("does it feel right", "does this match the Java mod you remember").

## Keep test sessions separate (4d72ee1, 2026-12-30)

Game launch arguments can contain credentials. Use `pgrep -x horizon-client` or
`ps -eo pid,ppid,comm` for process discovery. Never print full command lines, environments
or session files. Check ownership inside the driver and print only the match result, PID,
instance and world. Keep login details out of logs, screenshots and tool output.

**Since 2026-12-30 22:40 use game slots, not the old lock.** Run the whole driver with
`~/horizon/bin/game-slot bash your-driver.sh` (`--big` for Java games and full packs, one of those at a time). It waits for one of
4 slots and enough free memory. Inside, the driver has its own process list, control socket, `play.log` and display (`:$HZ_DISPLAY`), so several
games run at once, and `pgrep`/`pkill` reach only its own game. When the driver ends, everything it started is gone.
`hz-start` refuses to run outside a slot. Slot history: `~/horizon/work/slots/history.log`.
Proof: `tag-test` and `sky-ranks-test` played beside a Java game on 2026-12-30.
Inside the driver, still check the exact ready line for your instance and world, and abort when it is missing: on this build hz-start can
return success even after printing NOT READY. Never quit an unidentified session.

## Second test place: the Windows PC (allowed by the human, 2026-12-30)

In-game tests may run on the human's Windows PC at the same time as one on the server. It has its own lock:
run the whole driver under `flock -x -o "$HOME/horizon/work/pc-game.lock" bash your-driver.sh`. Never hold both locks.

- Use a separate instance (`sky-combined-test` or your own `<mod>-test`). Never build, start or change the instance
  `atm10` or its worlds: that is the human's own game. After `instance create`, run `instance select atm10`.
- Before starting, check that no `horizon-client` or `java` game is running there. If one is, the human may be playing:
  stop and report. Check `pc-hz input-log` for input by a person before you click anything in a running game.
- `INST=<instance> pc-start-in <world>` starts the game and opens the world as saved. `pc-hz <command>` controls it.
  `pc <script.ps1>` runs a script. Quit with `pc-hz quit` when done and check the process is gone.
- Test programs run faster on the PC itself (Python 3.11 is installed) than one `pc-hz` call per click.

## The machine

| What | Value |
|---|---|
| Host | `testserver`, `USER@SERVER_IP`, Ubuntu 26.04, 12 cores, 30 GB RAM, GTX 1080 Ti |
| Launcher | `$HOME/horizon/launcher/horizon-launcher` (0.2.110), signed in as the human's account |
| Game version | `nightly-2026-12-13-7ec3f5b`, prepared (`install-new-versions` is **off**: update on purpose only) |
| Instances | `port-test` (our own ports, like `C:\...\port-test` on the PC), `tag-test` (one-mod experiments), `atm10-community` (same 152 community ports as the PC, 98 natives built as `native-7ec3f5b-4d7baa11d7a8`; off: appleskin_hzn, occultism, lootr) |
| Instance folders | `$HOME/.local/share/horizon/instances/<id>/` (`horizon-mods/`, `horizon-mods.txt`, `logs/latest.log`) |
| Helpers | `$HOME/horizon/bin/hz-start`, `hz`, `hz-shot`, `hz-stop` (copies: `scripts/server/server-helpers.txt`) |
| Rendering | GPU (NVIDIA, Vulkan) into a virtual screen `Xvfb :77`, 1280x720; `hz-start` starts it, `hz-stop` stops it |

**Rules (D-012):** the game runs as `USER`, who controls Docker and every service. So: only install native mods from
Horizon's registry or our own ports; never unreviewed GitHub natives; never read, print or copy any other file on the
server (no `.env`, no Docker configs, no `accounts.json`). Touch only `~/horizon/` and
`~/.local/share/horizon*/`. One game at a time.

## Running commands on the server from Windows

Git Bash's `ssh` can't use the human's 1Password SSH key; Windows' own `ssh.exe` can. Write the remote commands to a
script file and run it with our helper:

```bash
S=<your scratch folder>
cat > $S/job.sh <<'EOF'
~/horizon/bin/hz-start port-test MyWorld
~/horizon/bin/hz command "/wits"
~/horizon/bin/hz-stop
EOF
"PROJECT/scripts/server/remote.sh" $S/job.sh
```

The first SSH call of a session may pop up a 1Password approval on the human's PC. If it fails with
`Permission denied (publickey)`, 1Password is locked: ask the human to unlock it.

## The helpers

| Command | Does |
|---|---|
| `hz-start <instance> <world> [game args]` | Starts the game with agent control through the launcher, rendered on the GPU into the virtual screen, makes/opens a **creative** world, waits until the player has spawned. Prints `ready: ... (--offscreen)` or the log tail. `HZ_HEADLESS=1 hz-start ...` = no rendering (faster; no screenshots) |
| `hz-shot <name>` | Screenshot of the next frame to `~/horizon/shots/<name>.png`; prints the path |
| `hz <horizon-ctl command> [args]` | One command to the running game; prints JSON. `hz help` lists all |
| `hz-stop` | Saves, quits, stops the launcher process and the virtual screen |

Useful `hz` commands (full list: `hz help`, or `REFS/horizon/docs/horizon-ctl-commands.md`):

| Command | Returns |
|---|---|
| `hz command "/wits"` | `{"chat":[...lines the command printed...]}`: the main way to test commands |
| `hz state` | Player position, health, gamemode, held item, what the crosshair is on |
| `hz break X Y Z` | Mines a block; `ticks` = how long it took, `drops` |
| `hz inventory`, `hz select <item>` | Inventory; choose a hotbar item |
| `hz block X Y Z`, `hz find-block <id>` | Block state at a spot; nearest block of a kind |
| `hz messages`, `hz events` | Recent chat; what happened (items gained, damage, screens) |
| `hz logs` | End of the game log |
| `hz key e tap` | Press a key (`e` inventory, `esc`, `f3`, `t` chat...). Keys need `tap`, `down` or `up` |
| `hz screen` | Which screen is open (`playing`, `creative`, a container) and its buttons/slots |
| `hz look-at X Y Z`, `hz goto X Y Z` | Aim the camera / walk, to frame a screenshot |

The world is creative and you're the operator. `/gamemode survival` works. `/op` and `/deop` don't exist in
single-player, so operator-only behaviour needs a two-player test (not set up yet).

## Looking at screenshots

```bash
S=<your scratch folder>
echo '~/horizon/bin/hz-shot village' > $S/j.sh && "PROJECT/scripts/server/remote.sh" $S/j.sh
"PROJECT/scripts/server/fetch.sh" $HOME/horizon/shots/village.png $S/village.png
```

Then open the PNG with your image-reading tool (Claude: `Read` the file). A model without image input: hand the
file to the human or to a model that can see. Frame the shot first: `hz tp`, `hz look-at`, `hz key e tap` for the
inventory. Chat lines fade after ~10 s, so screenshot right after the command. To show the human, give them the
local PNG path. Screenshots stay out of git (`.gitignore`); keep only ones a bug report needs, in the port's folder.

## Installing a mod to test

- **Our port:** build on the PC, then copy the `.hmod` into `.../instances/port-test/horizon-mods/` and add
  `mod.<id>:true` to `horizon-mods.txt`. Small files can be copied inside the job script with base64 (see
  JOURNAL 2026-12-18); check the SHA-256 on both sides.
- **A registry port:** `~/horizon/launcher/horizon-launcher mods install --source horizon --instance <id> <registry id>`.
  Natives then need `horizon-launcher native-build --instance <id>` (registry natives only, D-012).
- **One-mod experiments** (is a bug caused by mod X alone?): use `tag-test` or create another instance
  (`horizon-launcher instance create "Name"`), install only that mod, `hz-start`, read `logs/latest.log`.

## Writing the proof

`played:<pin> <date> testserver headless (agent): <what you ran> → <what came back>`, e.g.
`played:7ec3f5b 2026-12-18 testserver headless (agent): /witsop minecraft:overworld 272 70 944 → Structure(s) at BlockPos{x=272, y=70, z=944}: - minecraft:village_plains`.

## The Java ATM10 reference (to compare looks)

The real ATM10 8.7 (Java Edition, NeoForge 21.1.268, 537 mods) is the launcher instance `atm10-java` on testserver
(made from `$HOME/hzn/_atm10java/` on the PC, D-013). It renders with software OpenGL into its own virtual screen
`:78` (1600x900): slow (start ~2 min, new world ~4 min), fine for GUIs. It uses ~10 GB RAM: stop it before testing
Horizon. Helpers in `~/horizon/bin`:

| Command | Does |
|---|---|
| `jv-start` | Starts it (log `~/horizon/jv-play.log`, game log `.../instances/atm10-java/logs/latest.log`) |
| `jv-shot <name>` | Screenshot of `:78` to `~/horizon/shots/<name>.png` |
| `jv-x <xdotool args>` | Input: `jv-x key F11` (fullscreen), `jv-x mousemove 685 376 click 1`, `jv-x key t; jv-x type "/ftbquests open_book"; jv-x key Return` |
| `jv-stop` | Stops it and the virtual screen |

No horizon-ctl here: drive it with clicks and keys and look after every step. A world `New World` (survival,
commands on) exists. Reference screenshots of FTB Quests: `$HOME/hzntbquests
eference\`.

## Known limits

- Only with `HZ_HEADLESS=1`: no picture, so `screenshot` and clicking by pixel don't work.
- Without `--offscreen` + a `DISPLAY` the game crashes: `neither WAYLAND_DISPLAY nor WAYLAND_SOCKET nor DISPLAY is set` (docs/08).
- One virtual screen (`:77`) = one game at a time.
- `hz click-at X Y` takes **GUI pixels** (window pixels / GUI scale; at 1280x720 the GUI scale is 3, so GUI size ~426x240). `hz screen` lists buttons in GUI pixels. Works on mod screens (FTB Quests, 2026-12-18). Keys use Minecraft names for anything unusual: `hz key key.keyboard.grave.accent tap`.
- Native builds on Linux need `build-essential pkg-config libasound2-dev libudev-dev` (installed on testserver).
- `horizon-ctl launch` on its own is refused (`isn't registered in .../run-leases`); always start through the
  launcher, as `hz-start` does.
- First start of a new world takes ~30-60 s; `hz-start` waits up to 5 minutes.
