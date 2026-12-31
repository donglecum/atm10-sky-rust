# API gaps

Missing Horizon mod-API features that block behaviour rows. One entry per missing capability; list every port/row it
blocks. Before filing upstream, search issues: `gh issue list -R horizon-rust/horizon --search "mod API <words>"`.
Process: docs/09 "Filing API gaps". **Re-check each gap when moving to a new Horizon build.** They close often.

## Template

```markdown
### G-XXX: <what is missing, in player terms>
- Status: suspected | confirmed missing at <pin> | upstream issue <URL> | fixed in <build>
- Needed by: <mod_id> B<rows>, <mod_id> B<rows>, ... (ATM10 mods affected: N)
- NeoForge/Fabric counterpart: <class/event/API>
- What the mod does with it: <player-visible behaviour>
- Searched: `cargo horizon-mod hooks <words>` at <pin> → <result>; book pages checked: <...>
- Workaround used meanwhile: <stand-in, recorded as `adapted`> | none (rows `blocked`)
- Draft issue title: `mod API: <...>`
```

## Gaps

### G-001: Accessory / trinket equipment slots (what Curios does)
- Status: suspected. Not found in the modding book at nightly `7ec3f5b`; Horizon's modpacks.md plans "accessory
  slots" as the Curios replacement. Note the registry has an `elytraslot` mod using a "trinket cape slot". Check
  whether some slot API now exists before filing.
- Needed by: Curios users in ATM10 (6 require it, more optional): e.g. artifacts, allthearcanistgear, bhc,
  naturesaura, gliders, refinedstorage_curios_integration, reliquified_artifacts
- NeoForge counterpart: Curios API (`ICurio`, slot types via data)
- Workaround in registry ports: scan main inventory/off-hand as stand-in (artifacts, bhc), recorded as a difference

### G-002: Animated entity/block models in GeckoLib's format
- Status: suspected. No GeckoLib format in the book; content mods have entity keyframe animations
  (`how-to/content-mods/entity-keyframe-animations.md`). Check whether those cover GeckoLib's `.geo.json` + animations.
- Needed by: GeckoLib users (8 required dependents in ATM10; e.g. oritech, occultism, theurgy, clutter)
- NeoForge counterpart: GeckoLib `GeoModel`, `GeoRenderer`, animation controllers
- Workaround: ports defer models (oritech "GeckoLib deep-tier models" in not-yet list)

### G-003: In-game guide book reader (Patchouli / Modonomicon / GuideME)
- Status: suspected. Horizon's modpacks.md plans "a guide-book reader"; none found in the book.
- Needed by: bigreactors, botanypots, modularrouters, rftoolsbase, occultism (Modonomicon), AE2 (GuideME), ...
- Counterpart: Patchouli book JSON (`data/<ns>/patchouli_books/`), Modonomicon, GuideME
- Workaround: books left out, recorded as a difference. Note Patchouli itself is CC-BY-NC-SA (do-not-publish), so
  a Horizon-native reader of the same JSON is the useful thing.

### G-004: Entity type registration usable by all ports
- Status: suspected. Seen as `blocked(no-entity-type-registration)` in the deeperdarker registry entry; book says
  `EntityPart` registers via `Registrar::entity_part` on native builds. Clarify what's possible for wasm vs native
  at our pin.
- Needed by: most deep-tier mods with mobs (deeperdarker 13 entities, iceandfire, twilightforest, ...)
- Counterpart: `DeferredRegister<EntityType<?>>`, `EntityAttributeCreationEvent`, spawn placements

### G-005: GUI shader / render-pipeline override or post-process after the GUI batch
- Status: confirmed missing at `fe2aeab` (2026-12-23). `mod_post_effects` chains run after world effects and
  before the HUD; `RenderPipeline`/`pipeline_screen` only draw in a world view (`WorldDrawContext` from
  `submit_custom_geometry` / `render_level_stage`); screen/gui hooks only get a `DrawContext` that draws
  over the finished screen.
- Needed by: darkmodeeverywhere B2 (global dark GUI shader), and the same pattern in any GUI tinting/recolor mod
- NeoForge/Fabric counterpart: 1.21.1 `RegisterShadersEvent` GUI core shader replacement (`position_tex`,
  `position_tex_color`) or a mixin on GUI render types; a `RenderGuiEvent.Post` post-process over the GUI
- What the mod does with it: transforms every GUI texture (vanilla and modded) into a dark theme with the
  mod's `dark_position_tex` / `dark_position_tex_color` shaders and adjusts hard-to-read text
- Searched: `cargo horizon-mod hooks gui --all` / `render --all` / `shader --all` at `fe2aeab` → only world-view
  pipelines and the pre-HUD `mod_post_effects` chain; book `how-to/client/render-pipelines.md` and `screens.md`
  checked
- Workaround used meanwhile: `screen_render_background` dark panel overlay on container/creative screens,
  recorded as `adapted` (darkmodeeverywhere B13)
- Draft issue title: `mod API: GUI render-pipeline override or GUI post-process hook`

### G-006 Hovered items outside a normal inventory menu
- Suspected at fe2aeab, FindMe B2/B5/B6. The port uses screen_menu and hovered_slot. Creative inventory and recipe viewer entries lack a usable menu slot on this path.
- The NeoForge screen key action needs an item under the pointer. No workaround in the port.

### G-007 Container access in claimed areas
- Suspected at fe2aeab, FindMe B9. The port uses may_interact and vanilla lock checks. No claim permission check equivalent to a block interaction event has been verified.
- Do not treat ordinary spawn protection as proof of claim protection.

### G-008 Storage and recipe viewer integrations
- Suspected on fe2aeab. Sophisticated Item Actions B1 needs public backpack transfers from sophisticatedcore. A1 needs network transfers from ae2_horizon. J1 overlaps G-006 and J2 needs an extension point on recipe screens in jei_hzn. S1 also needs G-007.
- Vanilla chest tests do not prove these integrations.

### G-009 Sky team commands and data
- Installed Skyblock Builder 0.1.0 on 4d72ee1. Sky GUIs B11–B15 need template selection, member removal, typed spawn positions, dates and spawn markers. See the command list in mods-src/skyguis/PORT.md.

### G-010 Switch between text and node editors
- On fe2aeab Retro Factory Manager lacks a parent editor switch in the installed SFM Rust port. Tracked in its PORT.md.

### G-011 Routers cannot move compressed air
- Confirmed in the PneumaticCraft Rust port 0.2.14+hzport7 at fe2aeab. Horizon supports custom capabilities. PneumaticCraft exposes no public air transfer provider for routers-02.
- Keep PneumaticCraft optional. Require side and volume checks, transaction rollback and persistence through the next machine tick. Never edit private air save data from Routers. See mods-src/routers/TASKS.md.
