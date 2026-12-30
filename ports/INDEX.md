# Ports index

Each port is **its own project folder** (`<port_dir>`), made by `cargo horizon-mod new` and holding the Rust code,
`horizon-mod.toml`, and our per-mod files copied from [`_template/`](_template/): `PORT.md`, `TASKS.md`, `NOTES.md`,
`NOTICE`. `PORT.md` must sit beside `horizon-mod.toml` because Horizon's `check_port.py` reads it there.

Default location (D-003, proposed): `$HOME/hzn/<mod_id>/` (outside OneDrive). If the human decides otherwise,
`PROJECT\ports\<mod_id>\` also works; then add `target/` and `.horizon/` exclusions to OneDrive.

## Starting a port

```powershell
cargo horizon-mod new $HOME/hzn/<mod_id> --template wasm     # or native / no template for data-only
Copy-Item "<PROJECT>\ports\_template\*" $HOME/hzn/<mod_id>/
cd $HOME/hzn/<mod_id> ; git init
```

Then add a row below, set the tracker row's `port_dir` + `our_status`, and fill `PORT.md` (docs/03 step 1–2).

## Extending someone else's port (locally)

Clone their `source` repo (from `REFS/horizon-mods/mods/<id>.toml`) to `$HOME/hzn/<id>` and add our files only if
they don't have equivalents: if they have their own `PORT.md`, **use theirs**. Respect their licence (keep their
notices). Nothing goes back to them: our copy stays local (D-008, D-009).

## Ports

| mod_id | port_dir | Kind | Ours or upstream (repo) | Pin | our_status | Lead |
|---|---|---|---|---|---|---|
| wits | `$HOME/hzn/wits` | wasm | ours | 7ec3f5b | done (played 2026-12-18; review approve-with-nits) | claude |
| ftbquests | `$HOME/hzntbquests` | wasm | ours (multi-agent; DESIGN.md, briefs/) | 7ec3f5b | in progress | claude + deepseek |
| ftbessentials | `$HOME/hzntbessentials` | wasm | ours | 7ec3f5b | coded, partly played | deepseek |
| heyberryshutup | `$HOME/hzn/heyberryshutup` | wasm | ours | 7ec3f5b | coded | deepseek |
| fuelgoeshere | `$HOME/hznuelgoeshere` | wasm | ours | 7ec3f5b | blocked (G-005) | deepseek |
| bibliowoods | `$HOME/hzn/bibliowoods` | native | ours | fe2aeab | in progress (built; play-test pending) | lead / delegated |
| bibliobiomes | `$HOME/hzn/bibliobiomes` | native | ours | fe2aeab | in progress (built; play-test pending) | lead / delegated |
| journeymap | `$HOME/hzn/journeymap` | native | ours | fe2aeab | in progress (built; play-test pending) | lead / delegated |
| fancymenu | `$HOME/hzn/fancymenu` | native | ours | fe2aeab | in progress (built; play-test pending) | lead / delegated |
| drippyloadingscreen | `$HOME/hzn/drippyloadingscreen` | native | ours | fe2aeab | in progress (built; play-test pending) | lead / delegated |
| ad_astra_giselle_addon | `$HOME/hzn/ad_astra_giselle_addon` | native | ours | fe2aeab | in progress (built; play-test pending) | lead / delegated |
| sophisticatedstorageinmotion | `$HOME/hzn/sophisticatedstorageinmotion` | native | ours | fe2aeab | in progress (built; play-test pending) | lead / delegated |
| mahoutsukai | `$HOME/hzn/mahoutsukai` | native | ours | fe2aeab | in progress (built; play-test pending) | lead / delegated |
| jei_mekanism_multiblocks | `$HOME/hzn/jei_mekanism_multiblocks` | native | ours | fe2aeab | in progress (built; play-test pending) | lead / delegated |
| jeistuff | `$HOME/hzn/jeistuff` | native | ours | fe2aeab | in progress (built; play-test pending) | lead / delegated |
| ftbjeiextras | `$HOME/hzn/ftbjeiextras` | native | ours | fe2aeab | in progress (built; play-test pending) | lead / delegated |
| ae2jeiintegration | `$HOME/hzn/ae2jeiintegration` | native | ours | fe2aeab | in progress (built; play-test pending) | lead / delegated |
| atmcompat | `$HOME/hzn/atmcompat` | native | ours | fe2aeab | in progress (built; play-test pending) | lead / delegated |
| reliquified_artifacts | `$HOME/hzn/reliquified_artifacts` | native | ours | fe2aeab | in progress (built; play-test pending) | lead / delegated |
| aether | `$HOME/hzn/aether` | native | ours | fe2aeab | in progress (built; startup/play-test pending) | lead / delegated |
| irons_spellbooks | `$HOME/hzn/irons_spellbooks` | native | ours | fe2aeab | in progress (built; startup/play-test pending) | lead / delegated |
| sophisticatedstoragecreateintegration | `$HOME/hzn/sophisticatedstoragecreateintegration` | native | ours | fe2aeab | blocked (missing parent API; stub checked) | lead / delegated |
| sophisticatedbackpackscreateintegration | `$HOME/hzn/sophisticatedbackpackscreateintegration` | native | ours | fe2aeab | blocked (missing parent API; stub checked) | lead / delegated |
| ftbxmodcompat | `$HOME/hzn/ftbxmodcompat` | native | ours | fe2aeab | blocked (missing parent API; stub checked) | lead / delegated |
| towntalk | `$HOME/hzn/towntalk` | native | ours | fe2aeab | blocked (missing parent API; stub checked) | lead / delegated |
| stylecolonies | `$HOME/hzn/stylecolonies` | native | ours | fe2aeab | blocked (missing parent API; stub checked) | lead / delegated |
| findme | `$HOME/hzn/findme` | native | ours | fe2aeab | Sky, played chest search, keypad pulls and horizontal range on 4d72ee1 | Sonnet 5.6 medium |
| cosmeticarmorreworked | `$HOME/hzn/cosmeticarmorreworked` | native | ours | fe2aeab | Sky, 8 tests, helmet survived reload, other slots open | Sonnet 5.6 medium |
| sophisticateditemactions | `$HOME/hzn/sophisticateditemactions` | native | ours | fe2aeab | Sky, 8 tests, chest transfers and highlight played, integrations open | Sonnet 5.6 medium |
| skyguis | `$HOME/hzn/skyguis` | native | ours | fe2aeab | Sky, 18 tests, created team in GuiVoid, full preset failed (BUG-0018) | Sonnet 5.6 medium |
| zume | `$HOME/hzn/zume` | native | ours | fe2aeab | Sky, 15 tests, first and third person played, Java comparison open | Sonnet 5.6 medium |
| retrofactorymanager | `$HOME/hzn/retrofactorymanager` | native | ours | fe2aeab | Sky, 176 tests, played Disk and manager editor, moved 16 diamonds | Sonnet 5.6 medium |
| happyhallows | `$HOME/hzn/happyhallows` | native | ours | fe2aeab | Sky, played on 4d72ee1 after startup data fixes | Sonnet 5.6 medium |
| cb_multipart | `$HOME/hzn/cb_multipart` | native | ours | fe2aeab | Sky, played saw crafting, placement and breaking | Sonnet 5.6 medium |
| jadeaddons | `$HOME/hzn/jadeaddons` | native | ours | fe2aeab | Sky, played Machine Infuser tooltip on 4d72ee1 | Sonnet 5.6 medium |
