#!/bin/bash
# try-ports.sh <id>... : put finished ports (built .hmod in mods-src/<id>/target/horizon-mod) into the instance "new-ports" and build it.
# Ports stay installed there from run to run. Extra packages they need: copied from atm10-next with "+<id>".
set -eu; N=~/.local/share/horizon/instances/new-ports; S=~/.local/share/horizon/instances/atm10-next; mkdir -p $N/horizon-native-mods $N/horizon-mods; touch $N/horizon-mods.txt
for m in "$@"; do if [ "${m#+}" != "$m" ]; then m=${m#+}; F=$S/horizon-native-mods/$m.hmod; [ -f $F ] || F=$S/horizon-mods/$m.hmod; else F=~/hzn/$m/target/horizon-mod/$m.hmod; fi
  D=horizon-native-mods; unzip -p "$F" horizon-mod.toml | grep -q '^\[native\]' || D=horizon-mods; cp "$F" $N/$D/; grep -q "^mod.$m:" $N/horizon-mods.txt || echo "mod.$m:true" >> $N/horizon-mods.txt; echo "$m $(unzip -p "$F" horizon-mod.toml | grep -m1 '^version') $D"; done
~/horizon/launcher/horizon-launcher native-build --instance new-ports --trust-native-code > ~/horizon/nb-new-ports.log 2>&1 || true; grep -E '^error|left out|are built|to date' ~/horizon/nb-new-ports.log | cut -c1-300
