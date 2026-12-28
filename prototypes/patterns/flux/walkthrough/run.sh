#!/usr/bin/env bash
# Where does the error appear when MAX_RT_SIG_NUM grows from 64 to 96 and the table does not?
cd -- "$(dirname -- "$0")" || exit 1
work=$(mktemp -d); trap 'rm -rf "$work"' EXIT
for bound in 64 MAX_RT_SIG_NUM; do for max in 64 96; do
    sed "s/BOUND/$bound/; s/= MAX;/= $max;/" sig_num.rs >"$work/sig_num.rs"
    echo "== annotation says $bound, constant is $max"
    (cd "$work" && flux --edition 2021 --crate-type=lib -Fno-panic -Fcheck-overflow=lazy sig_num.rs 2>&1 | grep -vE "^ *$|aborting|warning" ) || echo accepted
done; done
