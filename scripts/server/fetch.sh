#!/bin/bash
# usage: fetch.sh <remote file on the server> <local file>
# Copies one file (e.g. a screenshot from hz-shot) from the home server to this PC. Uses Windows' ssh.exe.
set -e
R=$1; OUT=$2
TMP=$(mktemp)
printf 'base64 -w0 %q\n' "$R" > "$TMP"
"$(dirname "$0")/remote.sh" "$TMP" | base64 -d > "$OUT"
rm -f "$TMP"
ls -la "$OUT"
