#!/usr/bin/env python3
"""addon-check.py <mod folder> [cargo arguments, default: test --lib --quiet]

Compiles and tests a mod that needs other mods of the pack (`[dependencies]` in horizon-mod.toml). `horizon-mod build` alone
cannot: the launcher links the parents only in the whole pack ("cannot find module or crate `mekanism`").
Here the mod (as it is on disk) and its parents (their last commit, so a helper's half edit does not matter) are laid out in
~/horizon/work/addon/<mod>/ with one shared SDK, and cargo runs there. Set LIVE=1 to use the parents as they are on disk."""
import os, pathlib, re, shutil, subprocess, sys, tomllib
P = pathlib.Path(__file__).resolve().parents[2]; SRC = P / "mods-src"
mod = pathlib.Path(sys.argv[1]).resolve(); cargo = sys.argv[2:] or ["test", "--lib", "--quiet"]
def toml(f): return tomllib.loads(f.read_text())
folders = {}
for f in [*SRC.glob("*/horizon-mod.toml"), *SRC.glob("_upstream/*/horizon-mod.toml")]:
    try: folders.setdefault(toml(f)["id"], f.parent)
    except (tomllib.TOMLDecodeError, KeyError): pass
me = toml(mod / "horizon-mod.toml")["id"]; folders[me] = mod
root = pathlib.Path.home() / "horizon/work/addon" / me; tree = root / "mods-src/_upstream"
shutil.rmtree(root / "mods-src", ignore_errors=True); tree.mkdir(parents=True)
for link in ("tracker", "scripts"):
    if not (root / link).is_symlink(): (root / link).symlink_to(P / link)
sdk = next((m / ".horizon/sdk" for m in [mod, *folders.values()] if (m / ".horizon/sdk/api/crates/horizon-mod-api/Cargo.toml").exists()), None) or sys.exit("no SDK: run a horizon-mod command in the folder first")
own = root / "sdk"  # inside the tree, so that it travels to a remote builder too
subprocess.run(["rsync", "-a", "--delete", f"{sdk}/", f"{own}/"], check=True); sdk = own
done = {}
def place(i):
    if i in done: return done[i]
    src = folders.get(i) or sys.exit(f"{me} needs {i}, and no folder in mods-src has that id")
    to = done[i] = tree / i; to.mkdir()
    if i == me or os.environ.get("LIVE") == "1":
        shutil.copytree(src, to, dirs_exist_ok=True, ignore=shutil.ignore_patterns("target", ".git", ".horizon"))
    else:
        a = subprocess.Popen(["git", "-C", str(src), "archive", "HEAD"], stdout=subprocess.PIPE); subprocess.run(["tar", "-x", "-C", str(to)], stdin=a.stdout, check=True)
    c = to / "Cargo.toml"; text = c.read_text(); meta = toml(to / "horizon-mod.toml"); have = tomllib.loads(text).get("dependencies", {})
    text = re.sub(r'path = "[^"]*\.horizon/sdk', f'path = "{sdk}', text)
    optional = []
    for d in meta.get("dependencies", {}):
        parent = place(d); name = tomllib.loads((parent / "Cargo.toml").read_text())["package"]["name"]
        if d in have: text = re.sub(rf'(?m)^({re.escape(d)}\s*=.*path = )"[^"]*"', rf'\1"{parent}"', text)
        else: text += f'\n[dependencies.{d}]\npackage = "{name}"\npath = "{parent}"\n'
        if d not in have and isinstance(meta["dependencies"][d], dict) and meta["dependencies"][d].get("optional"): text += "optional = true\n"; optional.append(d)
    if i == me and "[workspace]" not in text: text += "\n[workspace]\n"
    if optional: text += f"\n[features]\ndefault = {optional!r}\n"  # the launcher turns these on for installed mods
    c.write_text(text); return to
place(me)
env = dict(os.environ, CARGO_TARGET_DIR=str(root / "target"), PATH=str(pathlib.Path.home() / ".cargo/bin") + ":" + os.environ["PATH"]); env.setdefault("CARGO_BUILD_JOBS", "2")
print("with", ", ".join(d for d in done if d != me) or "no parents", flush=True)
rc = pathlib.Path.home() / "horizon/bin/rcargo"  # compiles on a remote builder when configured, else here
sys.exit(subprocess.run([str(rc) if rc.exists() else "cargo", *cargo], cwd=done[me], env=env).returncode)
