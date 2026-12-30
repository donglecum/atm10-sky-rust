#!/bin/bash
# Sky's own recipes -> mods-src/skypack (private). Then the check whether the ATM Star can be made.
set -e
cd "$(dirname "$0")/../.."
T=$(mktemp -d)
trap 'rm -rf "$T"' EXIT
python3 scripts/pack/collect.py "$T/db.json"
node scripts/pack/kube.mjs "$T/db.json" ~/horizon/work/sky/kubejs "$T/kube.json"
python3 scripts/pack/make.py "$T/db.json" "$T/kube.json" ~/horizon/work/sky/kubejs mods-src/skypack
python3 scripts/star_chain.py | head -40 | cut -c1-200
