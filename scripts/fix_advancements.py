#!/usr/bin/env python3
"""fix_advancements.py [--apply] <package or mod folder>...: advancements in the 1.21.1 shape stop the world from opening.
Converts them with Horizon's own converter (~/horizon/tools-src/loot-upgrade), and turns criteria with a trigger that only
the Java mod had into `minecraft:impossible` (the advancement stays in the tree; the port may grant it by itself)."""
import json, os, pathlib, re, subprocess, sys, zipfile
APPLY = "--apply" in sys.argv; TOOL = pathlib.Path.home() / "horizon/tools-src/loot-upgrade/target/release/loot-upgrade"
WANT = re.compile(r"(^|/)data/[^/]+/advancement/.*\.json$")
JAR = pathlib.Path.home() / ".local/share/horizon-launcher/minecraft/versions/26.4.1/26.4.1.jar"
with zipfile.ZipFile(JAR) as z: T = {c.get("trigger") for n in z.namelist() if WANT.search(n) for c in json.loads(z.read(n)).get("criteria", {}).values()}
T |= {"minecraft:" + t for t in "impossible any_block_use default_block_use entity_killed_player item_used_on_block tick location recipe_crafted crafter_recipe_crafted avoid_vibration using_item slept_in_bed started_riding thrown_item_picked_up_by_entity thrown_item_picked_up_by_player item_durability_changed player_hurt_entity entity_hurt_player player_interacted_with_entity player_sheared_equipment villager_trade recipe_unlocked allay_drop_item_on_block brewed_potion bred_animals changed_dimension channeled_lightning construct_beacon consume_item cured_zombie_villager effects_changed enchanted_item enter_block fall_after_explosion fall_from_height filled_bucket fishing_rod_hooked hero_of_the_village inventory_changed killed_by_arrow kill_mob_near_sculk_catalyst levitation lightning_strike nether_travel placed_block player_generates_container_loot player_killed_entity ride_entity_in_lava spear_mobs summoned_entity tame_animal target_hit used_ender_eye used_totem voluntary_exile bee_nest_destroyed".split()}
ns = lambda t: t if ":" in str(t) else f"minecraft:{t}"
n_all = 0
for a in [x for x in sys.argv[1:] if x != "--apply"]:
    p = pathlib.Path(a); pkg = p.suffix == ".hmod"
    if pkg:
        with zipfile.ZipFile(p) as z:
            if not any(map(WANT.search, z.namelist())): continue
            files = [(n, z.read(n)) for n in z.namelist() if not n.endswith("/")]
    else: files = [(str(f.relative_to(p)), f.read_bytes()) for f in p.rglob("*.json") if f.is_file() and f.relative_to(p).parts[0] not in ("target", ".git", ".horizon", "reference")]
    todo = []
    for i, (n, b) in enumerate(files):
        if WANT.search(n):
            try: todo.append((i, n, json.loads(b)))
            except ValueError: print("UNREADABLE", p.name, n)
    if not todo: continue
    new = json.loads(subprocess.run([TOOL, "advancements"], input=json.dumps([d for _, _, d in todo]).encode(), stdout=subprocess.PIPE, check=True).stdout)
    ch = 0; own = set(); code = b"".join(b for n, b in files if n.endswith(".rs")) if pkg else b"".join(f.read_bytes() for f in (p / "src").rglob("*.rs"))
    for (i, n, old), d in zip(todo, new):
        for c in d.get("criteria", {}).values():
            if ns(c.get("trigger")) not in T: own.add(c["trigger"]); c.clear(); c["trigger"] = "minecraft:impossible"
        # "Visible advancement roots must have background": without one the advancement does not load
        if isinstance(d.get("display"), dict) and not d.get("parent") and "background" not in d["display"] and not d["display"].get("hidden"): d["display"]["background"] = "minecraft:gui/advancements/backgrounds/adventure"
        if d != old: ch += 1; files[i] = (n, json.dumps(d, indent=2).encode() + b"\n")
        if d != old and APPLY and not pkg: (p / n).write_bytes(files[i][1])
    if ch:
        n_all += ch; print(p.name, ch, "of", len(todo), *(["own triggers:", ", ".join(sorted(own))] if own else []))
        if APPLY and pkg:
            t = p.with_suffix(".tmp")
            with zipfile.ZipFile(t, "w", zipfile.ZIP_DEFLATED) as z:
                for n, b in files: z.writestr(zipfile.ZipInfo(n), b, zipfile.ZIP_DEFLATED)
            t.replace(p)
print(n_all, "advancements", "converted" if APPLY else "need converting")
