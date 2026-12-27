# Task: asset audit of the ATM10 Community instance (find the visual bugs)

The human played the instance and reported: many items show the **missing texture** in the creative inventory, and **hovering items shows no description/name**. Find out exactly which mods and items are affected and why, so they can be fixed. This is a read-only investigation plus one script.

Read also: `PROJECT/docs/08-troubleshooting.md`, `PROJECT/tracker/BUGS.md` (entry BUG-0002 is this bug), and how a Horizon content mod lays out its assets: `REFS/horizon/docs/modding/src/how-to/content-mods.md` and the pages it links (models, item model definitions, lang). Minecraft 26.3 item rendering uses item model definitions under `assets/<ns>/items/<id>.json` that point to models under `assets/<ns>/models/`, which point to textures under `assets/<ns>/textures/`; names come from `assets/<ns>/lang/en_us.json` (`item.<ns>.<id>` / `block.<ns>.<id>`). Verify these paths against Horizon's docs and say if Horizon differs.

Input (read-only; copy nothing elsewhere except your report):
- `%APPDATA%\horizon\instances\atm10-community\horizon-mods\*.hmod` (25 content/wasm mods) and `...\horizon-native-mods\*.hmod` (127 native mods). `.hmod` files are zip archives. The enabled list is `...\atm10-community\horizon-mods.txt`.
- Content mods declare blocks/items as JSON under `data/<ns>/horizon/block/` and `data/<ns>/horizon/item/` (check a few, e.g. regions_unexplored.hmod, to confirm the format and what a block's item looks like). Native mods register in Rust source (`src/*.rs` inside the hmod): for them, find registered ids best-effort (e.g. from their `data/<ns>/horizon/...` files if present, lang keys, loot tables, or obvious id string literals) and say how reliable that is.

Do:
1. Write `PROJECT/scripts/audit_assets.py` (Python 3, standard library only; takes the instance folder as an argument, default the path above; run with `python -I`). For every enabled mod and every registered item/block id it can find, check: item model definition present? model present? every texture the model references present (in this mod, or vanilla `minecraft:` which counts as present)? en_us name present? Output a Markdown report.
2. Run it and write the report to `PROJECT/tracker/ASSET-AUDIT.md`: a summary table per mod (ids found, missing item-def / model / texture / name counts, how ids were found), then per-mod lists of missing ids (cap 30 per mod, with a count of the rest). Mods with zero problems: one line listing them.
3. At the top of the report, explain in plain English the 2–4 most common **causes** you found (e.g. "mod X ships models in the old 1.21.1 `models/item` layout with no `items/` definitions", "lang file missing", "textures referenced under another namespace"), and which are fixable locally by adding/converting asset files versus need the original mod's jar assets.

Do not modify any .hmod. Do not touch the instance folders.
