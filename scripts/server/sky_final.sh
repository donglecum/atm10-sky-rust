#!/bin/bash
# sky_final.sh <final folder> <instance> <items.json of the game WITHOUT zz_sky_items>: the last step of the Sky pack.
# align_final.py (recipes, groups, drops -> data package zz_original) and item_facts.py (stack sizes, armor, food, fuel -> mod zz_sky_items), side by side, after align_blocks.py; rerunnable.
set -eo pipefail; cd "$(dirname "$0")/../.."; F=$1; I=$2; G=$3; R=${4:-$F/..}; M=mods-src/zz_sky_items; T=$(mktemp -d); trap 'rm -rf "$T"' EXIT; . ~/.cargo/env
python3 scripts/server/align_blocks.py "$F" "$I" "$F/../facts/vanilla.json" --report "$R/blocks.json" --factors "$T/ground.txt"  # hardness, light, sounds ... into the packages' block files
python3 scripts/server/item_facts.py "$F" "$G" "$I" "$T/facts.txt" --report "$R/facts-left.json" > "$T/facts.out" & p=$!
python3 scripts/server/align_final.py "$F" "$I" --items "$G" --report "$R/align.json" | head -c 2500; echo
wait $p; cat "$T/facts.out"; { printf '//! Written by scripts/server/sky_final.sh; one line per correction.\n\npub const LIST: &str = r####"'; cat "$T/facts.txt"; printf '"####;\n\n/// Block, walking speed, jump height (the ordinary block: 1, 1).\npub const GROUND: &[(&str, f32, f32)] = &[\n'; cat "$T/ground.txt"; printf '];\n'; } > "$T/facts.rs"; cmp -s "$T/facts.rs" $M/src/facts.rs || cp "$T/facts.rs" $M/src/facts.rs  # only .rs files may lie in src/
python3 scripts/server/pack-mod.py $M "$T"; cp "$T/zz_sky_items.hmod" "$I/horizon-native-mods/.new" && mv "$I/horizon-native-mods/.new" "$I/horizon-native-mods/zz_sky_items.hmod"
grep -q '^mod.zz_sky_items:' "$I/horizon-mods.txt" || printf 'mod.zz_sky_items:true\n' >> "$I/horizon-mods.txt"
python3 scripts/server/check_tables.py "$I"  # one bad drop table and no world opens
python3 scripts/server/fill_jars.py "$I"  # every picture archive a mod borrows is there
