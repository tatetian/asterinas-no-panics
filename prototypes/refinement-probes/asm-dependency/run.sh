#!/usr/bin/env bash
# Is inline assembly in a dependency treated as something that may stop the kernel?
# caller.rs is accepted (a gap); control.rs, whose dependency contains a bounds check, is rejected.
cd -- "$(dirname -- "$0")" || exit 1
work=$(mktemp -d); trap 'rm -rf "$work"' EXIT
flux --edition 2021 --crate-type=rlib --crate-name=dep -Zalways-encode-mir --out-dir "$work" dep.rs >"$work/dep.log" 2>&1 || {
    # The dependency need not pass the verifier; it only has to be compiled by the same compiler.
    rustc +nightly-2026-11-23 --edition 2021 --crate-type=rlib --crate-name=dep -Zalways-encode-mir --out-dir "$work" dep.rs || exit 1; }
for f in caller control; do
    if flux --edition 2021 --crate-type=lib -Fno-panic -Fcheck-overflow=lazy -L "$work" --out-dir "$work" $f.rs >"$work/$f.log" 2>&1
    then echo "$f: accepted"; else echo "$f: rejected"; grep -m2 -E "^error|MightPanic|might panic" "$work/$f.log"; fi
done
