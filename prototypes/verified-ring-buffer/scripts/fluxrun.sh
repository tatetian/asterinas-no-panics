#!/bin/bash
# Usage: fluxrun.sh <tree> <target-dir> <package> <log>
# Environment: FLUX_SYSROOT selects the verifier build; RELEASE=1 adds the release-profile
# flags (no debug assertions, wrapping arithmetic); JOBS sets the parallelism.
cd "$1/kernel" || exit 2
export CARGO_TARGET_DIR=$2 CARGO_UNSTABLE_BUILD_STD=core,alloc,compiler_builtins CARGO_UNSTABLE_BUILD_STD_FEATURES=compiler-builtins-mem VDSO_LIBRARY_DIR=/root/linux_vdso CARGO_NET_OFFLINE=true CARGO_INCREMENTAL=0
export RUSTFLAGS="--check-cfg cfg(ktest) -C no-redzone=y -C relocation-model=static -C target-feature=+ermsb"
[ "${RELEASE:-0}" = 1 ] && RUSTFLAGS="$RUSTFLAGS -C debug-assertions=off -C overflow-checks=off"
export FLUXFLAGS="-Fcatch-bugs -Fsummary -Ftimings -Ffixpoint-timeout=20"
cargo +nightly-2026-11-23 flux check -p "$3" -j${JOBS:-6} --target x86_64-unknown-none --message-format short > "$4" 2>&1
echo "exit $?" >> "$4"
grep -ac "error\[" "$4"
