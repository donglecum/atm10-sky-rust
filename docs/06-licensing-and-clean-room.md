# 06: Licensing and clean-room rules

Not legal advice. The registry's [MOD-POLICY](https://github.com/horizon-rust/horizon-mods/blob/main/MOD-POLICY.md)
(`REFS/horizon-mods/MOD-POLICY.md`) decides what can be published. Read it before any submission.

## Rule 1: clean room (always)

**No agent or person on this project reads, decompiles, searches, quotes or paraphrases a Java mod's code**, whatever
its licence. Allowed sources:

- the mod's public page, wiki, docs, changelog, issue tracker answers;
- its **data and asset files**: JSON (recipes, loot, tags, blockstates, models, worldgen), lang files, textures,
  sounds, structure NBT, generated config files with their comments;
- jar **metadata** (`neoforge.mods.toml`: id, version, licence, dependencies), read with the skill's `inventory.py`,
  which never reads code;
- observed behaviour in the Java game;
- other people's **Horizon Rust ports** (code under their licence).

Why: it's Horizon's own pipeline policy, it keeps ports independent works, and the registry's rule for
All-Rights-Reserved mods allows a **rewrite that copies nothing** without permission. Reading the original's code
would destroy that option. (Decision D-001; only the human can change it.)

## Rule 2: private vs published

| | Private (our machine only) | Published (registry, GitHub release, shared with others) |
|---|---|---|
| Who may use it | Just us, on jars we downloaded | Everyone |
| Licence needs | Horizon's pipeline itself works this way: local ports of the user's own jars stay local. Still warned for no-derivatives / non-commercial licences | Must allow derivatives, or written permission from authors |
| Assets (textures, sounds, models) | May use our own jar as a passive source (`[[jar]]`) | Only if their licence allows, or regenerate / leave out |

We can work toward a **private** ATM10-Horizon pack containing mods we may never publish. The tracker's
`license_verdict` column says which.

## Verdict table

| Original says | Verdict | Port licence |
|---|---|---|
| MIT, BSD, Apache-2.0, CC0, ISC, Zlib, similar | `publishable` (keep notices) | Usually same, any compatible |
| LGPL, GPL, MPL, AGPL | `publishable-same-licence` (publish source) | Normally the same licence |
| CC-BY-NC, -ND, "no derivatives", "non-commercial" | `do-not-publish`; warn even for private use | n/a |
| All Rights Reserved, custom, none found | `permission-needed`: ask the author in writing, **or** an independent rewrite that copies nothing (no code, textures, models, sounds, icons, lang text, data), stated in the PR | Ours |
| Unknown (CurseForge-only, metadata missing) | `check-jar`: read `license` from the jar's `neoforge.mods.toml` | |

The tracker's `license_verdict` is **automatic and rough** (from Modrinth/inventory metadata). Before publishing,
confirm from the jar **and** the source repo at the matching tag; record what you checked in `PORT.md`. (Example from
the registry: Deeper and Darker was labelled AGPL on Modrinth but the jar and tag said GPL-3.0.)

**Check assets separately.** Open code with reserved art is common (AE2: code LGPL, art CC-BY-NC-SA). Options: ship
without the art, generate our own art, or for private use point a `[[jar]]` table at the player's own jar
(`cargo horizon-mod use-jar`): a Modrinth jar needs only its SHA-512; the launcher fetches it. Servers can't read
a `[[jar]]`'s `assets/`, so gameplay data there only works where a client runs.

**Never include Minecraft's own files or tables of game data copied from any version** (recipes tables, biome
parameter tables). Read them at runtime from the player's files.

## Credits (every port, private or not)

- `ported_from = { id = "...", version = "...", license = "...", url = "..." }` at top level of `horizon-mod.toml`.
- The original's licence text, unchanged, inside the package.
- `NOTICE` from `ports/_template/NOTICE`: original name, authors, link, version, what was taken (even "ideas only"),
  and "Written without reading or decompiling the original's code."
- Never imply the original authors made or support the port. Bug reports go to us.

## Contacting authors

Human only (AGENTS.md rule 6). Draft the message in `<port_dir>/NOTES.md`; the human sends it. Record any grant
(link or screenshot location) in `PORT.md` and `tracker/DECISIONS.md`.

## Cheats and multiplayer advantage

Anything that changes input or gives a multiplayer advantage is **off by default** with a warning (registry policy,
"Cheats" section).
