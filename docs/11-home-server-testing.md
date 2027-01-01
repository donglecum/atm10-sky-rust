# 11: Testing in an isolated Horizon server instance

Use an isolated instance for `played:` checks. The server decides gameplay; the client displays it. Check commands,
chat, block and item behaviour, mining, logs, and screenshots for textures, models, menus, and tooltips. Ask a person
only for judgement calls such as whether an effect feels right.

## Protect test sessions

Game launch arguments can contain login tokens. Find processes by executable name only; do not print full command
lines, environments, or session files. Keep credentials out of logs, screenshots, and tool output. Use a separate
instance for each test and keep every test world away from the normal play profile.

Use `game-slot` for concurrent jobs. It limits the number of active games and gives each driver its own process list,
control socket, log, and display. Run only the test jobs that fit the available memory.

## Connect to the server

Set `HORIZON_SERVER` to the SSH destination for your own test server. Keep the value in your shell environment, not
in this repository. `scripts/server/remote.sh <script-file>` runs a script on that server. Use `fetch.sh` to copy a
screenshot back to a scratch folder. Do not commit screenshots; attach only a screenshot needed to explain a bug.

The Horizon data folder is under `~/.local/share/horizon/instances/<id>/`. Keep test files inside the designated
Horizon folders and do not inspect unrelated server files.

## Install a port for a test

For a locally built port, copy its `.hmod` to the isolated instance's `horizon-mods/` folder and add
`mod.<id>:true` to that instance's `horizon-mods.txt`. Check the file hash on both sides. For a registry port, install
it through the Horizon launcher and build native code only when the test setup has been approved.

To test whether one mod causes a bug, create a temporary instance with only that mod and its required dependencies.
Read `logs/latest.log` after the test and record the smallest steps that reproduce the result.

## Record proof

Use a short, reproducible record:

`played:<pin> <date> isolated server: <command or action> -> <result>`

Avoid player names, server addresses, save names, and coordinates. Include the error text when a test fails.

## Known limits

- With `HZ_HEADLESS=1`, screenshots and pixel clicks are unavailable.
- Without `--offscreen` and a display, the game may fail with a missing display error (see docs/08).
- A screenshot uses GUI pixels after the interface scale is applied.
- Native builds on Linux need the audio and device development packages listed by Horizon.
- Start a new test world before testing; do not reuse a personal world.
