# Working on this together

**Claim first.** Comment on the mod's issue before starting. One person (with their agents) per mod at a time. If you stop, say so and push what you have to a branch.

**Never commit:** original jars, textures, models, sounds, recipes or other data files; the pack's KubeJS scripts or configs; decompiled code; tokens or personal paths. Take the originals from your own download of the versions in `mods.lock.json`.

**Clean room.** Nobody reads or decompiles the original Java code. Behaviour comes from data files, guides, wikis and watching the original run.

**What "done" means**
1. Tests and `cargo clippy --all-targets -- -D warnings` pass.
2. The feature was tried in the running game, and the pull request says how and what happened.
3. Numbers nobody states were measured in the original, or are marked `assumed`.

**Pull requests:** one mod per request; say what works, what is still missing, and what was only tested in code. Someone else reviews it before it goes in.

**Found a problem?** Open an issue with the mod, what the original does, what ours does, and the steps.
