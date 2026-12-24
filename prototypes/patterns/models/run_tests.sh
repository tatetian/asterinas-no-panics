#!/usr/bin/env bash
# SPDX-License-Identifier: MPL-2.0
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"

# Refuse to remove a directory that this invocation did not create.
mkdir -- target-tmp
trap 'rm -rf -- target-tmp' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

count=0
for source in p[0-9][0-9]_*.rs; do
    name=${source%.rs}
    for mode in debug release; do
        flags=()
        if [[ $mode == release ]]; then
            flags=(-O -C overflow-checks=off -C debug-assertions=off)
        fi
        printf '\n%s (%s)\n' "$source" "$mode"
        rustc --edition 2021 --test "${flags[@]}" "$source" -o "target-tmp/$name"
        "target-tmp/$name" --quiet
        rm -- "target-tmp/$name"
    done
    count=$((count + 1))
done
printf '\nPassed %s models in debug and release modes.\n' "$count"
