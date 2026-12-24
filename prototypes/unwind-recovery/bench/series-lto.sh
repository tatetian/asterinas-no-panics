#!/bin/bash
# The project's fastest configuration (fat LTO, abort), interleaved with today's release build.
B=/root/no-panic-tools/unwind-bench/bench.sh
T=/root/no-panic-tools
PROFILE_ARGS="RELEASE_LTO=1" $B $T/aster-pa16 lto8-warmup
for i in $(seq 1 ${N:-8}); do
  PROFILE_ARGS="RELEASE_LTO=1" $B $T/aster-pa16 lto8-$i
  $B $T/aster-pa abort8b-$i
done
