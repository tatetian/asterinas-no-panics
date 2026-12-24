#!/bin/bash
# Same-program check for the ring-buffer crate.
#
# Usage: same_program.sh <tree> <out-dir>
#
# Compiles the crate twice with identical flags, once through the Flux driver (which
# sets `--cfg flux`) and once with the plain compiler, lets each write the MIR of the
# crate, and compares the two after normalising how paths are printed.
set -u
TREE=$1; mkdir -p "$2"; OUT=$(cd "$2" && pwd)
HERE=$(cd "$(dirname "$0")" && pwd)
export CARGO_TARGET_DIR=${CARGO_TARGET_DIR:-/root/no-panic-tools/target-mir9}
export CARGO_UNSTABLE_BUILD_STD=core,alloc,compiler_builtins
export CARGO_UNSTABLE_BUILD_STD_FEATURES=compiler-builtins-mem
export VDSO_LIBRARY_DIR=${VDSO_LIBRARY_DIR:-/root/linux_vdso}
export RUSTFLAGS="--check-cfg cfg(ktest) -C no-redzone=y -C relocation-model=static -C target-feature=+ermsb -C debug-assertions=off -C overflow-checks=off --emit=mir"
cd "$TREE/kernel" || exit 2
touch libs/ring-buffer/src/lib.rs
FLUXFLAGS="-Fcatch-bugs -Fsummary" cargo +nightly-2026-11-23 flux check -j4 -p ring-buffer \
    --target x86_64-unknown-none --message-format short > "$OUT/flux-build.log" 2>&1 || { echo "flux build failed"; exit 3; }
cp "$(find "$CARGO_TARGET_DIR" -path '*/flux/*' -name 'ring_buffer-*.mir' -newer "$OUT/flux-build.log" -o -path '*/flux/*' -name 'ring_buffer-*.mir' -mmin -2 | head -1)" "$OUT/with-flux.mir"
touch libs/ring-buffer/src/lib.rs
cargo +nightly-2026-11-23 check -j4 -p ring-buffer \
    --target x86_64-unknown-none --message-format short > "$OUT/plain-build.log" 2>&1 || { echo "plain build failed"; exit 3; }
cp "$(find "$CARGO_TARGET_DIR" -path '*/debug/*' -name 'ring_buffer-*.mir' -mmin -2 | head -1)" "$OUT/plain.mir"
sha256sum libs/ring-buffer/src/lib.rs > "$OUT/source.sha256"
python3 "$HERE/same_program.py" "$OUT/with-flux.mir" "$OUT/plain.mir" | tee "$OUT/result.txt"
exit ${PIPESTATUS[0]}
