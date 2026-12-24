#!/bin/bash
# Interleaved getppid measurements. One build + warm-up run per kernel, then N rounds.
B=/root/no-panic-tools/unwind-bench/bench.sh
T=/root/no-panic-tools
N=${N:-12}
run() { # label-prefix round
  case $1 in
    abort8)   $B $T/aster-pa   $1-$2 ;;
    abort16)  STACK=16 $B $T/aster-pa16 $1-$2 ;;
    unwind16) STACK=16 $B $T/aster-pu   $1-$2 ;;
  esac
}
for c in abort8 abort16 unwind16; do run $c warmup; done
for i in $(seq 1 $N); do
  for c in abort8 unwind16 abort16; do run $c $i; done
done
