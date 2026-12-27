#!/usr/bin/env python3
"""Clone or refresh the read-only reference repositories every agent uses.

Usage:
    python scripts/update_refs.py            # clone missing repos, refresh existing ones
    python scripts/update_refs.py --list     # print what would be fetched
    python scripts/update_refs.py --refs D:/somewhere/horizon-refs

Where the refs live (first match wins):
    1. --refs <dir>
    2. environment variable HORIZON_REFS
    3. %USERPROFILE%/horizon-refs   (outside OneDrive on purpose: the clones are ~700 MB)

The refs are READ-ONLY mirrors. This script resets them hard to the remote; never edit files inside them.
It writes <refs>/REFS-VERSIONS.md listing the commit each repo is at, so docs can cite exact revisions.
"""
from __future__ import annotations

import argparse
import datetime as dt
import os
import pathlib
import subprocess
import sys

# (folder name, GitHub repo, extra clone args, why it matters)
REPOS = [
    ("horizon", "horizon-rust/horizon", ["--filter=blob:limit=1m"],
     "The game + mod API + modding book (docs/modding/src) + porting skill (.claude/skills/port-mod-to-horizon) "
     "+ modpack design (docs/modpacks.md) + ATM10 inventory (docs/modpacks/atm10-mods.csv)."),
    ("horizon-mods", "horizon-rust/horizon-mods", ["--filter=blob:limit=2m"],
     "The official registry: mods/<id>.toml for every published mod and port. Check here before porting anything."),
    ("horizon-mod-template", "horizon-rust/horizon-mod-template", [],
     "Official starter template (Veinminer). Copy its layout."),
    ("horizon-mixins", "horizon-rust/horizon-mixins", [],
     "The native-route mixin tool. Only needed when a port must patch game code."),
    ("example-wayfarer-stones", "horizon-rust/wayfarer-stones", [],
     "Official example mod: blocks + teleport logic."),
    ("example-big-nukes", "horizon-rust/big-nukes", [],
     "Official example mod: entities, multiblock, explosions."),
    ("example-horizon-atlas", "horizon-rust/horizon-atlas", [],
     "Official example mod: client UI (minimap, world map)."),
]


def refs_dir(cli: str | None) -> pathlib.Path:
    if cli:
        return pathlib.Path(cli).expanduser().resolve()
    env = os.environ.get("HORIZON_REFS")
    if env:
        return pathlib.Path(env).expanduser().resolve()
    return (pathlib.Path.home() / "horizon-refs").resolve()


def git(*args: str, cwd: pathlib.Path | None = None) -> str:
    out = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)
    if out.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed:\n{out.stderr.strip()}")
    return out.stdout.strip()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--refs", help="directory to hold the reference clones")
    ap.add_argument("--list", action="store_true", help="only print the plan")
    args = ap.parse_args()

    root = refs_dir(args.refs)
    print(f"refs directory: {root}")
    if args.list:
        for name, repo, _extra, why in REPOS:
            print(f"  {name:28} https://github.com/{repo}\n      {why}")
        return 0

    root.mkdir(parents=True, exist_ok=True)
    rows = []
    failures = 0
    for name, repo, extra, why in REPOS:
        dest = root / name
        url = f"https://github.com/{repo}"
        try:
            if (dest / ".git").exists():
                print(f"[refresh] {name}")
                git("fetch", "--depth", "1", "origin", cwd=dest)
                git("reset", "--hard", "FETCH_HEAD", cwd=dest)
            else:
                print(f"[clone]   {name}  ({url})")
                git("clone", "--depth", "1", *extra, url, str(dest))
            sha = git("rev-parse", "HEAD", cwd=dest)
            date = git("log", "-1", "--format=%cs", cwd=dest)
            rows.append((name, repo, sha, date, why))
        except RuntimeError as exc:
            failures += 1
            print(f"[error]   {name}: {exc}", file=sys.stderr)

    stamp = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    lines = [f"# Reference repo versions\n", f"Refreshed {stamp} by scripts/update_refs.py. Do not edit these clones.\n",
             "| Folder | Repo | Commit | Commit date | Why |", "|---|---|---|---|---|"]
    for name, repo, sha, date, why in rows:
        lines.append(f"| `{name}` | [{repo}](https://github.com/{repo}) | `{sha[:12]}` | {date} | {why} |")
    (root / "REFS-VERSIONS.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\nwrote {root / 'REFS-VERSIONS.md'}")
    print("next: python scripts/refresh_tracker.py   (updates tracker/atm10-tracker.csv from the registry)")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
