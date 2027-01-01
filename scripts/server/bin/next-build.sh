#!/bin/bash
# next-build.sh: rebuild atm10-next and print the interesting part
T=~/.local/share/horizon/instances/atm10-next/horizon-native-mods; mkdir -p ~/horizon/work && cd ~/horizon/work && rm -rf mc && mkdir mc && cd mc
if unzip -p $T/minecolonies.hmod Cargo.toml | grep -q 'unsafe_code = "forbid"'; then unzip -q $T/minecolonies.hmod && sed -i 's/unsafe_code = "forbid"/unsafe_code = "deny"/' Cargo.toml && sed -i 's/^version = "\([0-9.]*\)"/version = "\1+hzport1"/' horizon-mod.toml && python3 "${ATM10_PROJECT:-$HOME/Projects/ATM 10 Rust Port}/scripts/server/pack-mod.py" . $T; fi
~/horizon/launcher/horizon-launcher native-build --instance atm10-next --trust-native-code > ~/horizon/nb-atm10-next.log 2>&1; R=$?; echo "exit $R"
grep -E '^error|left out|were built|are built|selected for' ~/horizon/nb-atm10-next.log | cut -c1-300 | head -20; exit $R
