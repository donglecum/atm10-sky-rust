#!/bin/bash
# commit-all.sh "<message>" [mod...]: commit this project and every (or the named) port repository that has changes. Local only.
cd "$(dirname "$0")/.."; M=$1; shift; N=0
one(){ [ -d "$1/.git" ] || git -C "$1" init -q -b master; git -C "$1" config user.name >/dev/null || git -C "$1" config user.name "${PORT_COMMIT_NAME:-Port Contributor}"; git -C "$1" config user.email >/dev/null || { [ -n "${PORT_COMMIT_EMAIL:-}" ] || { echo "Set PORT_COMMIT_EMAIL in your shell before committing" >&2; return 1; }; git -C "$1" config user.email "$PORT_COMMIT_EMAIL"; }
  git -C "$1" config core.autocrlf false; git -C "$1" add -A; git -C "$1" diff --cached --quiet && return; git -C "$1" commit -q -m "$M" && N=$((N+1)); }
if [ $# = 0 ]; then one .; set -- $(cd mods-src; ls -d [a-z]*/ _rebuild/*/ _relink2/*/ 2>/dev/null | tr -d ' '); fi
for m in "$@"; do m=${m%/}; [ -f "mods-src/$m/horizon-mod.toml" ] && one "mods-src/$m"; done; echo "$N repositories committed"
