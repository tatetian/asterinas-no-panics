#!/bin/bash
# setup.sh [DIR]: assembles the verified workspace (default build/proof) from the kernel and the contracts.
# FLUX_SRC is a checkout of Flux at the revision in flux/FLUX_REV with flux/flux.patch applied, and
# FLUX_SYSROOT is its sysroot (Appendix H.5 of the book).
set -e
H=$(cd "$(dirname "$0")" && pwd); W=${1:-$H/../build/proof}; mkdir -p "$W/kernel/src"; W=$(cd "$W" && pwd)
FLUX_SRC=${FLUX_SRC:-/root/no-panic-tools/flux-src}
rm -rf "$W/specs" "$W/kernel"; mkdir -p "$W/kernel"
cp -r "$H"/flux/{specs,probes,contract-tests,minicheck.py,mutants.py,canary.py,canary_groups.py,coverage.py,expected-open.tsv,Cargo.toml,Cargo.lock,rust-toolchain.toml} "$W/"
cp -r "$H/../kernel/src" "$W/kernel/src"; cp "$H/flux/kernel.toml" "$W/kernel/Cargo.toml"
ln -sfn "$(cd "$H/../asterinas" && pwd -P)" "$W/asterinas"
sed -i 's/^extern crate alloc;/extern crate alloc;\n#[cfg(flux)]\nextern crate stoic_core_specs;\n#[cfg(flux)]\nextern crate stoic_ostd_specs;/' "$W/kernel/src/lib.rs"
find "$W/specs" -name Cargo.toml -exec sed -i "s#/root/no-panic-tools/flux-src#$FLUX_SRC#" {} +
echo "$W"
