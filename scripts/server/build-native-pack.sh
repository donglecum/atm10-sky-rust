#!/bin/bash
# build-native-pack.sh [instance]: converts <instance>/wasm-originals/*.hmod to native mods and builds the pack.
set -eu; I=${1:-atm10-native}; T=~/.local/share/horizon/instances/$I; cd "$(dirname "$0")/../.."
python3 scripts/server/to_native.py $T/horizon-native-mods $T/wasm-originals/*.hmod > ~/horizon/convert-$I.log
~/horizon/launcher/horizon-launcher native-build --instance $I --trust-native-code > ~/horizon/nb-$I.log 2>&1 && R=0 || R=$?
grep -v '^Compiling' ~/horizon/nb-$I.log | tail -${LINES_OUT:-40} | cut -c1-500; exit $R
