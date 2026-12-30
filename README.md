# ATM10: To the Sky in Rust

Rebuilding the mods of **All the Mods 10: To the Sky** (a Minecraft 1.21.1 NeoForge pack) for
**[Horizon](https://github.com/horizon-rust/horizon)**, Minecraft: Java Edition rewritten in Rust.
The goal: the whole pack, playable from the first sieve to the ATM Star, as an **exact 1:1 copy: same function, same appearance**.

**Every mod counts, not a selection:** the pack has **337 files**, and **247 of them are mods a player can notice**. All 247 must become 1:1 copies. Code exists for 243, 4 are not started, **none is finished yet**. Full list: [tracker/MODS.md](tracker/MODS.md).

**This repository** holds the guides, rules, tools, progress and issues. The mod code is in a separate private
repository for invited helpers. **No original mod files are here.**

## Where it stands (2026-12-30)

- The Sky profile builds and opens a world (latest combined test build: 2026-12-30).
- All **32 ATM Star steps that only code makes** have each been tried in the running game
  ([list](tracker/star-steps.md)). Nobody has played from an empty island to the star in one go yet.
- Many mods still lack features. A port with passing tests is **not** finished: only what was tried in the game counts.

## Helping out

1. Read [CONTRIBUTING.md](CONTRIBUTING.md). Agents follow [AGENTS.md](AGENTS.md), step by step.
2. Take an open [issue](../../issues): comment that you have it, so nobody does it twice.
3. Work by pull request.

## Mod versions

Ports are matched to exact versions. [mods.lock.json](mods.lock.json) lists every file of the pack with version and
checksum. Download the files yourself from Modrinth or CurseForge; a different version can have other recipes,
numbers and pictures.

| | |
|---|---|
| Rules for 1:1 work, and every mistake already made | [agents/briefs/full/ONE-TO-ONE.md](agents/briefs/full/ONE-TO-ONE.md) |
| Every mod, its state and issue | [tracker/MODS.md](tracker/MODS.md) |
| Official docs of each mod | [tracker/REFERENCES.md](tracker/REFERENCES.md) |
| Building a new mod | [agents/briefs/full/NEW-SKY-MOD.md](agents/briefs/full/NEW-SKY-MOD.md) |
| Decisions | [tracker/DECISIONS.md](tracker/DECISIONS.md) |
| Numbers measured in the original | [tracker/java](tracker/java) |

Some older documents still describe the first goal (standard ATM10) and paths of the first test machine.

Not affiliated with Horizon, Mojang, Microsoft, the All the Mods team or any mod author.
