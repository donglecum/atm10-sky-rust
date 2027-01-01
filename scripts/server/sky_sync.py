#!/usr/bin/env python3
"""sky_sync.py [slim_src] [sky_dst]: populate the dedicated `atm10-to-the-sky` Horizon instance
from the slimmed `atm10` packages, keeping ONLY mods that belong to ATM10 To the Sky
(from ~/horizon/work/sky/config/crash_assistant/modlist.json, plus renamed ports, skypack,
atmcompat, rechiseled_chipped, and atm10_turbo) and their transitive [dependencies].

The base ATM10 ftbquests and skyblockbuilder packages are never copied. Sky uses the separate verified
packages staged at ~/horizon/pending/sky/ftbquests.hmod and ~/horizon/pending/skyblockbuilder.hmod;
both are validated before the destination is changed at all. Their stale slim jar mappings are never
carried either.
"""
import glob, hashlib, io, json, os, pathlib, re, shutil, subprocess, sys, tempfile, tomllib, zipfile

H = pathlib.Path.home()
REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]

# Verified Sky-only FTB Quests native package (book hash 9a42447c0072e66f, Sky-B5 with Sky pictures 1bbb2751... SHA-256).
EXPECTED_SKY_FTBQUESTS_SHA256 = os.environ.get(
    "SKY_SYNC_FTBQUESTS_SHA256",
    "400e4863980e6d1baa255df3481837d857e67f9f05d0f9ece54a9c89c9baa7fc",
)
DEFAULT_SKY_FTBQUESTS = pathlib.Path(
    os.environ.get("SKY_SYNC_FTBQUESTS", H / "horizon/pending/sky/ftbquests.hmod")
)
# Verified Sky-only Skyblock Builder native package (measured island start 8af8098, 437b7960... SHA-256).
EXPECTED_SKY_SKYBLOCKBUILDER_SHA256 = os.environ.get(
    "SKY_SYNC_SKYBLOCKBUILDER_SHA256",
    "437b79600d363a5ba755648401f8d7df8990d7e0a1627605d80d702443560a6d",
)
DEFAULT_SKY_SKYBLOCKBUILDER = pathlib.Path(
    os.environ.get("SKY_SYNC_SKYBLOCKBUILDER", H / "horizon/pending/skyblockbuilder.hmod")
)
DEFAULT_FULL = pathlib.Path(
    os.environ.get("SKY_SYNC_FULL", H / ".local/share/horizon/instances/atm10-next")
)
DEFAULT_MODLIST = pathlib.Path(
    os.environ.get("SKY_SYNC_MODLIST", H / "horizon/work/sky/config/crash_assistant/modlist.json")
)
DEFAULT_CONFIG_SCRIPT = pathlib.Path(
    os.environ.get("SKY_SYNC_CONFIG", REPO_ROOT / "scripts/pack/config.py")
)

KEEP_ALWAYS = {"atm10_turbo", "skypack", "atmcompat", "rechiseled_chipped"}
ALIAS = {
    "ae2_horizon": "ae2",
    "create_rs": "create",
    "occultism_horizon": "occultism",
    "jei_hzn": "jei",
    "jade_horizon": "jade",
    "ench_desc": "enchdesc",
    "horizon_ultimine": "ftbultimine",
    "appleskin_plus": "appleskin",
}
SKIP = {"jei_horizon", "appleskin_hzn", "occultism"}
SKY_QUEST_STEM = "ftbquests"
SKY_QUEST_REQUIRED = (
    "assets/ftbquests/quest_book/manifest.txt",
    "assets/ftbquests/quest_book/data.snbt",
    "assets/ftbquests/quest_book/chapters/chapter_1_starting_out.snbt",
)
SKY_SKYBLOCKBUILDER_STEM = "skyblockbuilder"
SKY_SKYBLOCKBUILDER_REQUIRED = (
    "data/minecraft/tags/worldgen/world_preset/normal.json",
    "data/skyblockbuilder/worldgen/world_preset/skyblock.json",
    "data/skyblockbuilder/worldgen/noise_settings/sky_end.json",
    "data/skyblockbuilder/worldgen/density_function/end/main_island.json",
    "data/skyblockbuilder/worldgen/density_function/end/sloped_cheese_sky.json",
    "assets/skyblockbuilder/lang/en_us.json",
)


class SyncError(RuntimeError):
    """A validation/configuration error that stops the sync before overwriting anything."""


def _validate_sky_package(
    path: pathlib.Path,
    expected_sha256: str | None,
    default_sha256: str,
    label: str,
    expected_id: str,
    required_files: tuple[str, ...],
    missing_desc: str,
    extra_check=None,
) -> dict:
    """Validate a staged Sky package. Never writes anything."""
    path = pathlib.Path(path)
    expected = (expected_sha256 or default_sha256).lower()
    if not os.path.lexists(path):
        raise SyncError(f"{label} package missing: {path} (refusing to sync/overwrite)")
    if path.is_symlink() or not path.is_file():
        raise SyncError(f"{label} package is not a regular file: {path}")
    try:
        raw = path.read_bytes()
    except OSError as e:
        raise SyncError(f"cannot read {label} package {path}: {e}") from e
    if not raw:
        raise SyncError(f"{label} package is empty: {path}")
    sha = hashlib.sha256(raw).hexdigest()
    if sha != expected:
        raise SyncError(
            f"{label} package SHA-256 mismatch for {path}: got {sha}, expected {expected} "
            "(wrong package; refusing to overwrite the Sky instance)"
        )
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            names = set(z.namelist())
            if "horizon-mod.toml" not in names:
                raise SyncError(f"{label} package has no horizon-mod.toml: {path}")
            try:
                manifest = tomllib.loads(z.read("horizon-mod.toml").decode("utf-8"))
            except (UnicodeDecodeError, tomllib.TOMLDecodeError) as e:
                raise SyncError(f"{label} package has invalid horizon-mod.toml: {e}") from e
            if manifest.get("id") != expected_id:
                raise SyncError(
                    f"{label} package id is {manifest.get('id')!r}, expected '{expected_id}': {path}"
                )
            if "native" not in manifest:
                raise SyncError(f"{label} package is not a native package: {path}")
            missing = [n for n in required_files if n not in names]
            if missing:
                raise SyncError(
                    f"{label} package is missing {missing_desc} {missing}: {path} "
                    "(wrong package; refusing to overwrite the Sky instance)"
                )
            if extra_check is not None:
                extra_check(z, names, path, label)
    except zipfile.BadZipFile as e:
        raise SyncError(f"{label} package is not a valid zip archive: {path}: {e}") from e
    return {
        "path": path,
        "sha256": sha,
        "bytes": len(raw),
        "data": raw,
    }


def validate_sky_ftbquests(path: pathlib.Path, expected_sha256: str | None = None) -> dict:
    """Validate the staged Sky FTB Quests package. Never writes anything."""
    def check_book(z, names, path, label):
        book_manifest = z.read("assets/ftbquests/quest_book/manifest.txt").decode("utf-8")
        stored = {line.split("\t", 1)[0] for line in book_manifest.splitlines() if "\t" in line}
        if "chapters/chapter_1_starting_out.snbt" not in stored:
            raise SyncError(f"{label} package manifest lacks the Sky starting chapter: {path}")

    return _validate_sky_package(
        path,
        expected_sha256,
        EXPECTED_SKY_FTBQUESTS_SHA256,
        "Sky ftbquests",
        SKY_QUEST_STEM,
        SKY_QUEST_REQUIRED,
        "Sky book files",
        check_book,
    )


def validate_skyblockbuilder(path: pathlib.Path, expected_sha256: str | None = None) -> dict:
    """Validate the staged Sky Skyblock Builder package. Never writes anything."""
    def check_world(z, names, path, label):
        try:
            preset = json.loads(z.read("data/skyblockbuilder/worldgen/world_preset/skyblock.json").decode("utf-8"))
            preset_tag = json.loads(
                z.read("data/minecraft/tags/worldgen/world_preset/normal.json").decode("utf-8")
            )
        except (UnicodeDecodeError, ValueError) as e:
            raise SyncError(f"{label} package has invalid Sky worldgen JSON: {e}") from e
        dims = preset.get("dimensions") if isinstance(preset, dict) else None
        if not isinstance(dims, dict) or not {"minecraft:overworld", "minecraft:the_nether", "minecraft:the_end"} <= set(dims):
            raise SyncError(f"{label} package Sky world preset lacks the three Sky dimensions: {path}")
        if "skyblockbuilder:skyblock" not in (preset_tag.get("values") or []):
            raise SyncError(f"{label} package normal world-preset tag lacks skyblockbuilder:skyblock: {path}")

    return _validate_sky_package(
        path,
        expected_sha256,
        EXPECTED_SKY_SKYBLOCKBUILDER_SHA256,
        "Sky skyblockbuilder",
        SKY_SKYBLOCKBUILDER_STEM,
        SKY_SKYBLOCKBUILDER_REQUIRED,
        "Sky worldgen files",
        check_world,
    )


def path_aliases(a: pathlib.Path, b: pathlib.Path) -> bool:
    """True if two paths point at the same file (including symlinks and hardlinks)."""
    try:
        if os.path.samefile(a, b):
            return True
    except OSError:
        pass
    try:
        return a.resolve() == b.resolve()
    except OSError:
        return False


def atomic_write_bytes(dst: pathlib.Path, data: bytes) -> None:
    """Write via a fresh temp file and replace, never writing through a hardlink at dst."""
    dst.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=f".{dst.name}.", suffix=".tmp", dir=str(dst.parent))
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        os.replace(tmp, dst)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def main(argv: list[str] | None = None) -> None:
    argv = list(sys.argv[1:] if argv is None else argv)
    SLIM = pathlib.Path(argv[0]) if len(argv) > 0 else H / ".local/share/horizon/instances/atm10"
    SKY = pathlib.Path(argv[1]) if len(argv) > 1 else H / ".local/share/horizon/instances/atm10-to-the-sky"
    FULL = DEFAULT_FULL
    MODLIST = DEFAULT_MODLIST
    SKY_FTBQUESTS = DEFAULT_SKY_FTBQUESTS
    SKY_SKYBLOCKBUILDER = DEFAULT_SKY_SKYBLOCKBUILDER
    CONFIG_SCRIPT = DEFAULT_CONFIG_SCRIPT

    # Validate every override and alias BEFORE touching or cleaning the destination.
    override_pkgs = {
        SKY_QUEST_STEM: validate_sky_ftbquests(SKY_FTBQUESTS),
        SKY_SKYBLOCKBUILDER_STEM: validate_skyblockbuilder(SKY_SKYBLOCKBUILDER),
    }
    override_paths = {stem: pkg["path"] for stem, pkg in override_pkgs.items()}
    for stem, pkg in override_pkgs.items():
        for rel in (f"horizon-native-mods/{stem}.hmod", f"horizon-mods/{stem}.hmod"):
            dst = SKY / rel
            if os.path.lexists(dst) and path_aliases(dst, pkg["path"]):
                raise SyncError(
                    f"Sky destination {dst} aliases the staged {stem} package {pkg['path']} "
                    "(refusing to clean/overwrite)"
                )
    if not MODLIST.is_file():
        raise SyncError(f"Sky modlist missing: {MODLIST}")
    if not CONFIG_SCRIPT.is_file():
        raise SyncError(f"subsequent Sky config phase script missing: {CONFIG_SCRIPT}")
    # scripts/pack/config.py takes an instance name under ~/.local/share/horizon/instances.
    # Refuse an arbitrary destination path whose name would make it edit some other instance.
    if CONFIG_SCRIPT.resolve() == (REPO_ROOT / "scripts/pack/config.py").resolve():
        instances_root = (H / ".local/share/horizon/instances").resolve()
        try:
            sky_resolved = SKY.resolve()
        except OSError as e:
            raise SyncError(f"cannot resolve Sky destination {SKY}: {e}") from e
        if sky_resolved.parent != instances_root or sky_resolved.name != SKY.name:
            raise SyncError(
                f"Sky destination {SKY} is not the instance path {instances_root / SKY.name} "
                "the actual config script will target (refusing to sync the wrong instance)"
            )

    # Cleanup removes anything absent from the source. Reject incomplete inputs
    # and shared directories before creating or pruning any destination files.
    for source in (SLIM, FULL):
        if path_aliases(source, SKY) or source.resolve() in SKY.resolve().parents or SKY.resolve() in source.resolve().parents:
            raise SyncError(f"Sky destination overlaps source: {source}")
        if not any(p.is_file() for p in source.glob("horizon-*mods/*.hmod")):
            raise SyncError(f"Missing or empty package source: {source}")
    for sub in ("horizon-mods", "horizon-native-mods", "jars", "config", "logs"):
        if (SKY / sub).is_symlink():
            raise SyncError(f"Refusing linked Sky destination directory: {SKY / sub}")

    skip = set(SKIP)
    full_mods_txt = FULL / "horizon-mods.txt"
    if full_mods_txt.exists():
        skip |= {
            l.strip()[4:].split(":")[0]
            for l in full_mods_txt.read_text().splitlines()
            if l.strip().startswith("mod.") and l.strip().endswith(":false")
        }

    modlist = json.loads(MODLIST.read_text(encoding="utf-8-sig"))
    sky_ids = {
        m.lower()
        for info in modlist.values()
        for m in ([info.get("modId")] if isinstance(info, dict) else [str(info)])
        if m
    }

    if not sky_ids:
        raise SyncError(f"Empty Sky mod list: {MODLIST}")

    # Scan full packages so namespaces inside packed jars are visible before slimming.
    keep_stems = set()
    pid_to_stem = {}
    deps_by_pid = {}
    stem_to_pid = {}

    full_packages = sorted(FULL.glob("horizon-*mods/*.hmod"))
    for ov_stem, ov_path in override_paths.items():
        if not any(p.stem == ov_stem for p in full_packages):
            full_packages.append(ov_path)
    for p in full_packages:
        stem = p.stem
        if stem in skip:
            continue
        package_path = override_paths.get(stem, p)
        with zipfile.ZipFile(package_path) as z:
            d = tomllib.loads(z.read("horizon-mod.toml").decode("utf-8", "replace"))
            pid = d.get("id", stem)
            nss = {
                n.split("/")[1].lower()
                for n in z.namelist()
                if n.startswith(("assets/", "data/")) and len(n.split("/")) > 2
            } - {"minecraft", "c", "forge", "neoforge", "horizon"}
        pid_to_stem[pid] = stem
        stem_to_pid[stem] = pid
        deps_by_pid[pid] = set((d.get("dependencies") or {}).keys())
        cand = {stem.lower(), pid.lower(), ALIAS.get(stem, ""), ALIAS.get(pid, "")} | nss
        if (cand & sky_ids) or stem in KEEP_ALWAYS or pid in KEEP_ALWAYS:
            keep_stems.add(stem)

    # Both verified Sky packages must survive every sync.
    keep_stems.update(override_paths)

    # Close under transitive [dependencies] in horizon-mod.toml.
    changed = True
    while changed:
        changed = False
        for stem in list(keep_stems):
            pid = stem_to_pid.get(stem, stem)
            for dep_pid in deps_by_pid.get(pid, ()):
                dep_stem = pid_to_stem.get(dep_pid, dep_pid)
                if dep_stem not in keep_stems:
                    keep_stems.add(dep_stem)
                    changed = True

    # Read block declarations before changing any files in the destination.
    sky_nss = {"minecraft"}
    sky_items = set()
    for cache_f in sorted(SKY.glob(".horizon-cache/mod-content/*/items.json"), key=lambda x: x.stat().st_mtime)[-1:]:
        d = json.loads(cache_f.read_text())
        rows = d.get("items", d) if isinstance(d, dict) else d
        sky_items = {k if isinstance(k, str) else k.get("id") for k in rows if k}
    for stem in keep_stems:
        p = FULL / "horizon-native-mods" / f"{stem}.hmod"
        if not p.exists():
            p = FULL / "horizon-mods" / f"{stem}.hmod"
        if stem in override_paths:
            p = override_paths[stem]
        if p.exists():
            with zipfile.ZipFile(p) as z:
                for n in z.namelist():
                    m = re.match(r"data/([^/]+)/horizon/(item|block|fluid|[a-z_]*item[a-z_]*)/(.+)\.json$", n)
                    if m:
                        sky_nss.add(m.group(1))
                        # The game's item list can be older than a package (GeOre and Reliquary blocks dropped nothing on
                        # 2026-12-30), so a block counts as an item unless it says it has none.
                        if m.group(2) == "block":
                            try:
                                block = json.loads(z.read(n))
                            except ValueError as exc:
                                raise SyncError(f"{p}!{n}: invalid block JSON: {exc}") from exc
                            if not isinstance(block, dict):
                                raise SyncError(f"{p}!{n}: expected a block object")
                            if block.get("item") is False:
                                continue
                        sky_items.add(f"{m.group(1)}:{m.group(3)}")
                    m2 = re.match(r"assets/([^/]+)/items/(.+)\.json$", n)
                    if m2:
                        sky_nss.add(m2.group(1))
                        sky_items.add(f"{m2.group(1)}:{m2.group(2)}")

    for d in ("horizon-mods", "horizon-native-mods", "jars", "config", "logs"):
        (SKY / d).mkdir(parents=True, exist_ok=True)

    slim_state = json.loads((SLIM / "slim-state.json").read_text()) if (SLIM / "slim-state.json").exists() else {}
    wanted_jars = set()

    for sub in ("horizon-mods", "horizon-native-mods"):
        src_dir = SLIM / sub
        dst_dir = SKY / sub
        present = set()
        if src_dir.exists():
            for f in sorted(src_dir.glob("*.hmod")):
                if f.stem not in keep_stems or f.stem in override_paths:
                    continue
                present.add(f.name)
                dst = dst_dir / f.name
                if not dst.exists() or dst.stat().st_size != f.stat().st_size or dst.stat().st_mtime_ns != f.stat().st_mtime_ns:
                    atomic_write_bytes(dst, f.read_bytes())
                st = slim_state.get(f.stem)
                if st and st.get("jar"):
                    wanted_jars.add(st["jar"])
        if sub == "horizon-native-mods":
            for stem, pkg in override_pkgs.items():
                if stem not in keep_stems:
                    continue
                present.add(f"{stem}.hmod")
                dst = dst_dir / f"{stem}.hmod"
                if not dst.exists() or dst.read_bytes() != pkg["data"]:
                    atomic_write_bytes(dst, pkg["data"])
        for f in dst_dir.glob("*.hmod"):
            if f.name not in present:
                f.unlink()

    def gone_entry(e):
        r = e.get("name") if isinstance(e, dict) and isinstance(e.get("name"), str) and str(e.get("type", "")).split(":")[-1] == "item" else None
        if not r or ":" not in r:
            return False
        ns = r.split(":")[0]
        if ns == "minecraft":
            return False
        return ns not in sky_nss or (len(sky_items) > 10000 and r not in sky_items)

    def clean_loot(o):
        c = 0
        if isinstance(o, dict):
            for k in ("entries", "children"):
                if isinstance(o.get(k), list):
                    kept = [e for e in o[k] if not gone_entry(e)]
                    c += len(o[k]) - len(kept)
                    o[k] = kept
                    for e in kept:
                        c += clean_loot(e)
            if isinstance(o.get("pools"), list):
                for q in o["pools"]:
                    c += clean_loot(q)
                if c:
                    o["pools"] = [q for q in o["pools"] if q.get("entries")]
        return c

    # Load conditions of recipes are answered here, with our packages' own ids and the ids of the originals they stand for.
    sys.path.insert(0, str(pathlib.Path(__file__).parent))
    from sky_conditions import Facts
    loaded = {i for s in keep_stems for i in (s, stem_to_pid.get(s, s), ALIAS.get(s), ALIAS.get(stem_to_pid.get(s, s))) if i}
    facts_packages = []
    for s in sorted(keep_stems):
        if s in override_paths:
            facts_packages.append(override_paths[s])
            continue
        for sub in ("horizon-native-mods", "horizon-mods"):
            f = FULL / sub / f"{s}.hmod"
            if f.exists():
                facts_packages.append(f)
                break
    facts = Facts(SKY, facts_packages, loaded)
    answered = {"keep": 0, "open": 0, "drop": 0}

    def clean_archive_bytes(raw_bytes):
        with zipfile.ZipFile(io.BytesIO(raw_bytes)) as z:
            if not any("/loot_table/" in n or "/recipe/" in n for n in z.namelist()):
                return None
            entries = [(z.getinfo(n), z.read(n)) for n in z.namelist() if not n.endswith("/")]
        out = []
        changed = 0
        for info, data in entries:
            n = info.filename
            if "/loot_table/" in n and n.endswith(".json"):
                try:
                    d = json.loads(data)
                except ValueError:
                    d = None
                if d is not None:
                    k = clean_loot(d)
                    if k:
                        changed += k
                        if not d.get("pools"):
                            continue
                        data = json.dumps(d, indent=2).encode() + b"\n"
            elif "/recipe/" in n and n.startswith("data/") and b"neoforge:conditions" in data:
                try:
                    d = json.loads(data)
                except ValueError:
                    d = None
                r = facts.recipe(d) if d is not None else "keep"
                answered[r] += 1
                if r != "keep":
                    changed += 1
                    if r == "drop":
                        continue
                    data = json.dumps(d, indent=2).encode() + b"\n"
            out.append((n, info.compress_type, data))
        if not changed:
            return None
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as w:
            for n, ctype, data in out:
                zi = zipfile.ZipInfo(n, (1980, 1, 1, 0, 0, 0))
                zi.compress_type = ctype
                w.writestr(zi, data)
        return buf.getvalue()

    # Clean content-only .hmod archives in SKY/horizon-mods/
    for f in sorted((SKY / "horizon-mods").glob("*.hmod")):
        cleaned = clean_archive_bytes(f.read_bytes())
        if cleaned is not None:
            atomic_write_bytes(f, cleaned)

    # Clean or hardlink jars/<sha512>.jar, updating sha512 in SKY/horizon-native-mods/<stem>.hmod if rewritten.
    # ftbquests and skyblockbuilder are self-contained native overrides now; never carry their stale
    # slimmed jar references.
    jar_remap = {}
    final_jars = set()
    for stem in sorted(keep_stems):
        if stem in override_paths:
            continue
        st = slim_state.get(stem)
        j = st.get("jar") if st else None
        if not j:
            continue
        src_j = SLIM / "jars" / j
        if not src_j.exists():
            continue
        if j not in jar_remap:
            cleaned = clean_archive_bytes(src_j.read_bytes())
            if cleaned is None:
                jar_remap[j] = (j, None)
            else:
                new_sha = hashlib.sha512(cleaned).hexdigest()
                jar_remap[j] = (new_sha + ".jar", cleaned)
        new_j, new_bytes = jar_remap[j]
        final_jars.add(new_j)
        dst_j = SKY / "jars" / new_j
        if not dst_j.exists():
            if new_bytes is not None:
                atomic_write_bytes(dst_j, new_bytes)
            else:
                try:
                    os.link(src_j, dst_j)
                except OSError:
                    atomic_write_bytes(dst_j, src_j.read_bytes())
        if new_j != j:
            hmod_f = SKY / "horizon-native-mods" / f"{stem}.hmod"
            if hmod_f.exists():
                old_sha = j[:-4]
                new_sha = new_j[:-4]
                with zipfile.ZipFile(hmod_f) as z:
                    items = [(z.getinfo(n), z.read(n)) for n in z.namelist()]
                buf = io.BytesIO()
                with zipfile.ZipFile(buf, "w") as w:
                    for info, data in items:
                        if info.filename == "horizon-mod.toml":
                            data = data.decode().replace(old_sha, new_sha).encode()
                        w.writestr(info, data)
                atomic_write_bytes(hmod_f, buf.getvalue())

    for f in (SKY / "jars").glob("*.jar"):
        if f.name not in final_jars:
            f.unlink()

    # Write horizon-mods.txt with only the Sky packages enabled.
    active_pids = sorted({stem_to_pid.get(s, s) for s in keep_stems})
    atomic_write_bytes(SKY / "horizon-mods.txt", "".join(f"mod.{pid}:true\n" for pid in active_pids).encode())

    for cfg_file in ("horizon-graphics.txt", "options.txt"):
        src_c = SLIM / cfg_file
        dst_c = SKY / cfg_file
        if src_c.exists() and not dst_c.exists():
            atomic_write_bytes(dst_c, src_c.read_bytes())

    # Copy Sky's config files (singularities, quests, skyblockbuilder, etc.).
    subprocess.run([sys.executable, str(CONFIG_SCRIPT), SKY.name], check=True)
    # Names the pack as Sky (modpackProjectID 1298402): mekanismgenerators takes Sky's numbers only then. Never copy it to atm10.
    pack_id = H / "horizon/work/sky/config/bcc-common.toml"
    if pack_id.exists():
        atomic_write_bytes(SKY / "config" / "bcc-common.toml", pack_id.read_bytes())
    else:
        print(f"sky_sync: WARNING {pack_id} is missing: Sky's own generator numbers stay off")

    print(f"sky_sync: {len(keep_stems)} Sky mods synced to {SKY} ({len(final_jars)} packed jars, {sum(1 for j,(nj,_) in jar_remap.items() if nj!=j)} jars rewritten; recipe conditions: {answered['open']} answered yes, {answered['drop']} no; ftbquests Sky package {override_pkgs[SKY_QUEST_STEM]['sha256']}; skyblockbuilder Sky package {override_pkgs[SKY_SKYBLOCKBUILDER_STEM]['sha256']})")


if __name__ == "__main__":
    try:
        main()
    except SyncError as e:
        print(f"sky_sync: ERROR: {e}", file=sys.stderr)
        sys.exit(2)
