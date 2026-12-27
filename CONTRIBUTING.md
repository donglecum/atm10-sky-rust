# Working on this together

**The one rule above all: every port is an exact 1:1 copy, in function and in appearance.** Not similar, not simplified, not improved.

The full step-by-step instructions, for agents and people, are in **[AGENTS.md](AGENTS.md)**. In short:

1. Claim an issue with a comment. One helper per mod at a time.
2. Work on your own branch of the private code repository; rebuild the original files from your own download with `tools/originals.py`.
3. Compare with the running original. Official wikis and in-game guides are listed in [tracker/REFERENCES.md](tracker/REFERENCES.md); videos help for looks and animations, but mind the version.
4. Open a pull request that says what was seen in the game, what was only tested in code, and what is missing. Someone else reviews it.
5. Never commit original files, the original mods' code or anything private.

## Text to give to an agent

Copy this, fill in the mod, and paste it into a new session:

> You are helping to port Minecraft mods 1:1 to Rust. Read `AGENTS.md` in https://github.com/donglecum/atm10-sky-rust completely and follow it exactly. Your mod: **<MOD>**. The result must be the same as the original in function **and** appearance: nothing simplified, nothing invented, nothing left out. Never read the original mod's code and never commit its files. Claim the issue, work in small steps on your own branch, save and check with `tools/originals.py`, and open a pull request. Tell me plainly what you saw working in the game, what is only tested in code, and what is still missing. Ask me before you start a game, sign in anywhere or accept a licence.
