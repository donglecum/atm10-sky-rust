#!/bin/bash
# commit-all.sh "<message>" [mod...]: commit this project and every (or the named) port repository that has changes. Local only.
cd "$(dirname "$0")/.."; M=$1; shift; N=0
one(){ [ -d "$1/.git" ] || git -C "$1" init -q -b master; git -C "$1" config user.name >/dev/null || git -C "$1" config user.name "USER"; git -C "$1" config user.email >/dev/null || git -C "$1" config user.email "USER@testserver"
  git -C "$1" config core.autocrlf false; git -C "$1" add -A; git -C "$1" diff --cached --quiet && return; git -C "$1" commit -q -m "$M" -m "Co-Authored-By: Claude Code <noreply@anthropic.com>" && N=$((N+1)); }
if [ $# = 0 ]; then one .; set -- $(cd mods-src; ls -d [a-z]*/ _rebuild/*/ _relink2/*/ 2>/dev/null | tr -d ' '); fi
for m in "$@"; do m=${m%/}; [ -f "mods-src/$m/horizon-mod.toml" ] && one "mods-src/$m"; done; echo "$N repositories committed"
