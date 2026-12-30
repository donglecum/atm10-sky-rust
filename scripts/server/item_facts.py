"""item_facts.py <final folder> <items-game.json> <instance> <facts.txt> [--report r.json]
Compares what an item IS in the running original (stack size, durability, rarity, food, fire resistance, attack/armor values, enchantability, tool
speeds, fuel; written down by scripts/java/zz_final.js from real stacks) with the game's own list of ours (items.json, before corrections) and writes the
corrections for our mod zz_sky_items: one line per distinct correction, `{component: value or null}<TAB>item item ...`.
Ours stays (and is reported) where the original's value depends on charge or materials, or where our mod keeps energy in the durability."""
import collections, glob, json, re, sys, zipfile
import align_final as A
KEEP_DAMAGE = re.compile(r"modern_industrialization:(gravichestplate|diesel_jetpack)|ironjetpacks:.*|immersiveengineering:(drillhead_.*|screwdriver)|torchmaster:frozen_pearl|justdirethings:(portalgun.*|time_wand|polymorphic_wand.*)|pneumaticcraft:jackhammer|apotheosis:potion_charm")
FOOD_IN_CODE = {"occultism:nature_paste"}
SKIP = re.compile(r"minecraft:.*|silentgear:.*")  # gear: every value comes from its materials
FACTOR = {"type": "minecraft:conditional", "condition": "minecraft:block/fast_cooking", "on_false": "minecraft:cooking/normal_burn_time_reduction_factor", "on_true": "minecraft:cooking/fast_burn_time_reduction_factor"}
g = lambda d, k, df=None: d.get("minecraft:" + k, df)
short = lambda t: re.sub(r"^minecraft:(generic|player|zombie)\.", "minecraft:", A.q(t))
near = lambda a, b: abs((a or 0) - (b or 0)) < 0.002
def mods(v): return v if isinstance(v, list) else (v or {}).get("modifiers", [])
def effects_known(inst):
    s = set()
    for f in glob.glob(f"{inst}/horizon-*mods/*.hmod") + glob.glob(f"{inst}/jars/*.jar"):
        for n in zipfile.ZipFile(f).namelist():
            if m := re.fullmatch(r"data/([^/]+)/horizon/(?:mob_)?effect/(.+)\.json", n): s.add(f"{m[1]}:{m[2]}")
    return s
def main():
    a = sys.argv[1:]; rep = a[a.index("--report") + 1] if "--report" in a else None; src, items, inst, out = a[:4]
    O = json.load(open(f"{src}/items.json")); U = json.load(open(items)); our = A.Ours(inst, U); n = collections.Counter(); left = collections.defaultdict(list); fix = {}
    attrs = {short(m["type"]) for u in U.values() for m in mods(g(u, "attribute_modifiers"))} | {"minecraft:" + x for x in "armor armor_toughness attack_damage attack_speed attack_knockback knockback_resistance max_health movement_speed luck block_break_speed mining_efficiency submerged_mining_speed sneaking_speed step_height gravity jump_strength safe_fall_distance fall_damage_multiplier block_interaction_range entity_interaction_range oxygen_bonus water_movement_efficiency movement_efficiency explosion_knockback_resistance burning_time sweeping_damage_ratio scale flying_speed follow_range max_absorption".split()}
    fx = effects_known(inst) | {A.q(e["id"]) for u in U.values() for c in (g(u, "consumable") or {}).get("on_consume_effects", []) for e in c.get("effects", []) if isinstance(e, dict)} | {"minecraft:" + x for x in "speed slowness haste mining_fatigue strength instant_health instant_damage jump_boost nausea regeneration resistance fire_resistance water_breathing invisibility blindness night_vision hunger weakness poison wither health_boost absorption saturation glowing levitation luck unluck slow_falling conduit_power dolphins_grace bad_omen hero_of_the_village darkness".split()}
    blocks = set(json.load(open(f"{src}/ids.json"))["block"]); groups = {t for t, l in json.load(open(f"{src}/tags.json", encoding="utf-8"))["block"].items() if l}
    for i, o in O.items():
        u = U.get(i)
        if u is None or SKIP.fullmatch(i): continue
        m = o.get("components", {}); c = fix[i] = {}
        def put(what, k, v): c["minecraft:" + k] = v; n[what] += 1
        md, ud = int(o.get("max_damage", 0)), g(u, "max_damage", 0); real = md > 1
        if md != ud and md != 1:
            if md == 0 and KEEP_DAMAGE.fullmatch(i) or ud and KEEP_DAMAGE.fullmatch(i): left["durability is ours"].append([i, md, ud])
            elif md: put("durability", "max_damage", md); c["minecraft:damage"] = 0
            else: put("durability taken away", "max_damage", None); c["minecraft:damage"] = None
        st = 1 if real or ud and "minecraft:max_damage" not in c else int(o.get("max_stack", 64))  # what wears out never stacks
        if st != g(u, "max_stack_size", 64):
            if 1 <= st <= 99: put("stack size", "max_stack_size", st)
            else: left["stack size over 99"].append([i, st])
        r = o.get("rarity", "").lower()
        if r != g(u, "rarity", "common"): put("rarity", "rarity", r) if r in ("common", "uncommon", "rare", "epic") else left["rarity of its own"].append([i, r])
        f, uf = o.get("food"), g(u, "food")
        if f:
            w = {"nutrition": f.get("nutrition", 0), "saturation": round(f.get("saturation", 0), 4), **({"can_always_eat": True} if f.get("can_always_eat") else {})}
            if not uf or uf.get("nutrition", 0) != w["nutrition"] or not near(uf.get("saturation"), w["saturation"]) or bool(uf.get("can_always_eat")) != bool(f.get("can_always_eat")): put("food", "food", w)
            uc = g(u, "consumable"); co = dict(uc or {}); sec = f.get("eat_seconds", 1.6)
            if not near(co.get("consume_seconds", 1.6), sec): co["consume_seconds"] = sec
            if f.get("effects") and not co.get("on_consume_effects"):
                e = [{"type": "minecraft:apply_effects", "effects": [x["effect"]], **({"probability": x["probability"]} if x.get("probability", 1) != 1 else {})} for x in f["effects"] if A.q(x["effect"]["id"]) in fx]
                if e: co["on_consume_effects"] = e
                if len(e) != len(f["effects"]): left["food effect not here"].append([i, [x["effect"]["id"] for x in f["effects"]]])
            if uc is None or co != uc: put("eating", "consumable", co)
            if (b := f.get("using_converts_to")) and not g(u, "use_remainder"):
                if b.get("id") in U: put("left after eating", "use_remainder", {"id": b["id"], "count": b.get("count", 1)})
        elif uf and i in FOOD_IN_CODE: left["food only here"].append([i, uf])
        elif uf: put("food taken away", "food", None); c["minecraft:consumable"] = None
        if ("minecraft:fire_resistant" in m) != (g(u, "damage_resistant") is not None):
            if "minecraft:fire_resistant" in m: put("fire resistant", "damage_resistant", {"types": "#minecraft:is_fire"})
            elif g(u, "damage_resistant").get("types") == "#minecraft:is_fire": put("fire resistant taken away", "damage_resistant", None)
        if ("minecraft:unbreakable" in m) != ("minecraft:unbreakable" in u): put("unbreakable", "unbreakable", {} if "minecraft:unbreakable" in m else None)
        k = lambda l: sorted((short(x["type"]), x["id"], round(x["amount"], 3), x["operation"], x.get("slot", "any")) for x in l)
        oa, ua = mods(o.get("attributes")), mods(g(u, "attribute_modifiers")); w = [{**x, "type": short(x["type"])} for x in oa if short(x["type"]) in attrs]
        if len(w) != len(oa): left["attribute not here"].append([i, sorted({short(x["type"]) for x in oa} - attrs)])
        if not oa: w = [x for x in ua if not x["type"].endswith("waypoint_transmit_range")]  # a worn item that shows nothing without charge keeps ours
        if not oa and w: left["attack/armor values only here"].append([i, [x[0:1] + x[2:3] for x in k(w)]])
        if k(w) != k(ua): put("attack/armor values", "attribute_modifiers", w)
        e, ue = int(o.get("enchant", 0)), (g(u, "enchantable") or {}).get("value", 0)
        if e != ue and (e > 0 and real or ue): put("enchantability", "enchantable", {"value": e} if e > 0 else None)
        t, ut = g(m, "tool"), g(u, "tool")
        if t is None and ut: left["mining rules only here"].append([i])
        elif t:
            nm = lambda b: [b] if isinstance(b, str) else b
            rk = lambda x: sorted((json.dumps(sorted(nm(r["blocks"]))), round(r.get("speed", 0), 2), r.get("correct_for_drops")) for r in x.get("rules", []))
            rules = [{**r, "blocks": r["blocks"] if isinstance(r["blocks"], str) and r["blocks"][0] == "#" else [b for b in nm(r["blocks"]) if b in blocks]} for r in t.get("rules", [])]; rules = [r for r in rules if r["blocks"] and not (isinstance(r["blocks"], str) and r["blocks"][1:] not in groups and not our.tag("block", r["blocks"][1:]))]  # a group that is empty there says nothing
            miss = [r["blocks"] for r in rules if isinstance(r["blocks"], str) and r["blocks"][1:] not in groups and not our.tag("block", r["blocks"][1:])]
            if ut and ("sword_efficient" in json.dumps(t) or "shears" in i): pass  # the game's own newer sword and shears rules
            elif miss: left["mining group not here"].append([i, miss])
            elif not ut or rk(ut) != rk({"rules": rules}) or t.get("default_mining_speed", 1) != ut.get("default_mining_speed", 1): put("mining rules", "tool", {**{x: y for x, y in (ut or {}).items() if x == "can_destroy_blocks_in_creative"}, **t, "rules": rules})
        b, uf = int(o.get("burn") or 0), g(u, "cooking_fuel")
        ut = None if uf is None else burn(uf["burn_time"])
        if b != (ut or 0): put("fuel", "cooking_fuel", {"burn_time": {"type": "minecraft:div", "left": b, "right": FACTOR}, "speed_multiplier": "minecraft:cooking/speed_default"} if b > 0 else None)
    by = collections.defaultdict(list)
    for i, c in fix.items():
        if c: by[json.dumps(c, sort_keys=True, separators=(",", ":"))].append(i)
    with open(out, "w") as f: f.writelines(f"{c}\t{' '.join(sorted(l))}\n" for c, l in sorted(by.items(), key=lambda x: (-len(x[1]), x[0])))
    print(f"item_facts: {sum(map(len, by.values()))} items corrected in {len(by)} ways:", ", ".join(f"{k} {v}" for k, v in n.most_common())); print("OURS STAYS:", {k: len(v) for k, v in left.items()})
    if rep: json.dump(left, open(rep, "w"), indent=0)
TIMES = {}
def burn(v): return v if isinstance(v, (int, float)) else TIMES.get(v, -1) if isinstance(v, str) else v["left"] if v.get("type") == "minecraft:div" and isinstance(v.get("left"), int) else v["value"] if v.get("type") == "minecraft:constant" else -1
def times():
    with zipfile.ZipFile(A.V + "26.4.1/26.4.1.jar") as z: return {f"minecraft:cooking/{m[1]}": json.loads(z.read(n)).get("left") for n in z.namelist() if (m := re.fullmatch(r"data/minecraft/context_int_provider/cooking/(time_\w+)\.json", n))}
if __name__ == "__main__": TIMES.update(times()); main()
