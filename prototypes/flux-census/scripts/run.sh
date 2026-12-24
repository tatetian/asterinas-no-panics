#!/bin/bash
set -u
stage=${1:?stage name}
mode=${2:-baseline}
out=/root/Workspace/asterinas-no-panic/no-panic/prototypes/flux-census
cd /root/no-panic-tools/aster-exp/kernel
export CARGO_TARGET_DIR=/root/no-panic-tools/target-flux CARGO_UNSTABLE_BUILD_STD=core,alloc,compiler_builtins CARGO_UNSTABLE_BUILD_STD_FEATURES=compiler-builtins-mem VDSO_LIBRARY_DIR=/root/linux_vdso CARGO_NET_OFFLINE=true
export RUSTFLAGS='--check-cfg cfg(ktest) -C no-redzone=y -C relocation-model=static -C target-feature=+ermsb'
if [ "$mode" != baseline ]; then export RUSTFLAGS="$RUSTFLAGS -Zalways-encode-mir"; fi
mkdir -p "$out/results/$stage"
cp "$out/results/exclusions.json" "$out/results/$stage/exclusions-at-run.json"
touch core/src/lib.rs
export FLUX_DRIVER="$out/scripts/driver-capture.py"
export FLUXFLAGS="-Fcatch-bugs -Fflux-verbose -Fsummary -Ftimings -Ffixpoint-timeout=20 -Fdump-dep-graph -Flog-dir=$out/results/$stage ${FLUX_EXTRA_FLAGS:-}"
python3 "$out/scripts/timed.py" "$out/results/$stage/time.json" cargo flux check -p aster-core ${CARGO_EXTRA_ARGS:-} --target x86_64-unknown-none --message-format short > "$out/results/$stage/run.log" 2>&1
status=$?
printf '%s\n' "$status" > "$out/results/$stage/exit-status.txt"
exit "$status"
