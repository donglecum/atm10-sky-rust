# Task: verified Horizon API map for the FTB Quests server + client wiring (research, no mod code)

The FTB Quests port (`C:\dev\hzn\ftbquests`, read its `DESIGN.md` sections "Server" and "Client") needs exact Horizon mod_api calls. Find them and PROVE each one compiles. Output: `C:\dev\hzn\ftbquests\API-MAP.md`.

Work in your own copy so you don't disturb other agents:
```
git clone C:/dev/hzn/ftbquests C:/dev/hzn/_work/ftbquests-apimap && cp -r C:/dev/hzn/ftbquests/.horizon C:/dev/hzn/_work/ftbquests-apimap/
```
Sources (read-only): the SDK in `.horizon/sdk/api/crates/horizon-mod-vocab/src/` (`host/*.rs`, `hooks/`, `client/`, `payload*`), `cargo horizon-mod hooks <words>` (add `--all` for types/methods), the modding book `%USERPROFILE%\horizon-refs\horizon\docs\modding\src\` (especially how-to/client/screens.md, hud-drawing.md, networking.md, input.md, concepts/attachments.md, how-to/mod-settings.md, how-to/entities.md, how-to/items.md, how-to/wasm-mods.md), and example mods `%USERPROFILE%\horizon-refs\horizon\docs\modding\examples\` and `%USERPROFILE%\horizon-refs\example-*`.

For EACH need below give: the hook or method (full path/signature), side (server/client), load-phase/access limits, whether it works in a **wasm** mod, a 3-10 line usage snippet, and the doc/SDK file it came from. Then put ALL snippets into one throwaway `src/apimap_probe.rs` in your copy (wired from lib.rs with real hook impls), and make `cargo horizon-mod build --wasm` and `cargo horizon-mod check --uses` pass. Report the exact outputs. If a need has no API, write "NONE" and the closest alternative.

Needs:
S1 read a mod resource file at server start (`ResourcesHost::resource`, PackType::ServerData, id `ftbquests:quest_book/manifest.txt`); which hook/phase allows it (server started? data reload?). Same on the client with PackType::ClientResources, and when.
S2 per-team/per-world saved data (attachments on the level or the server/world; bytes blob), load at start, save on change.
S3 a server tick hook per online player; list online players; a player's UUID, name, dimension, block position, xp points/levels.
S4 read a player's whole inventory (item id, count, component ids) and remove N items matching a predicate; give an item stack (with components from SNBT? or just id+count) or drop it if full; add xp points/levels.
S5 item tags: is item X in tag T.
S6 biome at a position (id + tags); structures at a position (`structures_at`, see C:\dev\hzn\wits\src\lib.rs); dimension id.
S7 hooks: mob killed by a player (entity type id), advancement completed (id) and advancement progress check (does the player have advancement X now?).
S8 run a command as the server with a player as target (`@p`), silently.
S9 random numbers on the server.
S10 register commands `/ftbquests ...` with op level and arguments (see wits).
S11 custom payloads both ways: register ids, send server->one player, client->server, the receive hooks, size limit, and how to encode bytes.
S12 game time (ticks) for timestamps.
C1 open a mod's own screen from a key press (which key hook; can a mod register a named keybinding shown in Controls? if not, raw key) and from a payload/command; close it.
C2 draw on the mod screen: fill rects, lines (quad), text with colour/shadow, styled Text (bold/italic), item icons by id (ItemKey from a string id; a missing item id -> what happens?), item stacks with components, sprites/textures by id (can it draw `atm:textures/questpics/x.png` from the mod's own assets? any size limits/atlas rules? see dynamic-textures.md), clipping, translation/scale (zoom!), tooltips, text width.
C3 mouse: click, release, drag, scroll wheel on a mod screen; keyboard on a mod screen (Escape to close, typing in a search field).
C4 add a button to the vanilla inventory screen (top-left) that opens our screen.
C5 right-click with a custom item (`ftbquests:book`) on the client or server -> open the screen; how a wasm mod registers a simple item with a model/texture/name (content files under data/ and assets/).
C6 toast notifications (quest completed) and chat messages to the player.
C7 the client's language code (for lang choice), GUI scale / screen size.
C8 play a UI sound.

Rules: read-only except your copy; don't edit `C:\dev\hzn\ftbquests` itself except to write API-MAP.md there at the end (copy it from your clone). No SSH, no launcher instances, no publishing, no secrets. Never guess a name: everything in API-MAP.md must be found in the SDK/docs and compile in the probe. Same error 3x: stop and report.

Final reply (max 40 lines): which needs are covered/NONE, the probe build/check output tails, the path of API-MAP.md, surprises (limits, wasm-only restrictions).
