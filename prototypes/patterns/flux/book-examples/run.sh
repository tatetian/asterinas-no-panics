#!/usr/bin/env bash
# Checks every file of this directory with Flux and compares the verdict with its first line.
cd -- "$(dirname -- "$0")" || exit 1
work=$(mktemp -d); trap 'rm -rf "$work"' EXIT; status=0
for f in *.rs; do
    want=$(sed -n '1s/^\/\/ expect: \([a-z]*\).*/\1/p' "$f")
    if flux --edition 2021 --crate-type=lib --cfg flux_good -Fno-panic -Fcheck-overflow=lazy --out-dir "$work" "$f" >"$work/log" 2>&1
    then got=accepted
    elif grep -q 'E0999' "$work/log" && ! grep -qE 'error\[E0[0-8]' "$work/log"; then got=rejected
    else got=failed; tail -5 "$work/log"; fi
    [ "$got" = "$want" ] || status=1
    printf '%-28s %-9s (expected %s)\n' "$f" "$got" "$want"
done
exit $status
