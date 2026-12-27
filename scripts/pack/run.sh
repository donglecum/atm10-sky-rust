#!/bin/bash
# Sky's own recipes -> mods-src/skypack (private). Then the check whether the ATM Star can be made.
cd "$(dirname "$0")/../.." && T=$(mktemp -d) && python3 scripts/pack/collect.py "$T/db.json" && node scripts/pack/kube.mjs "$T/db.json" ~/horizon/work/sky/kubejs "$T/kube.json" && python3 scripts/pack/make.py "$T/db.json" "$T/kube.json" ~/horizon/work/sky/kubejs mods-src/skypack; rm -rf "$T"
python3 scripts/star_chain.py | head -40 | cut -c1-200
