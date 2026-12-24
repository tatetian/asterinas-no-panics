#!/bin/bash
# Runs the patched verifier on the ring-buffer crate of the scratch tree. Usage: rbflux-patched.sh <log>
FLUX_SYSROOT=/root/.flux-patched/sysroot RELEASE=1 JOBS=2 /root/no-panic-tools/fluxrun.sh /root/no-panic-tools/aster-exp9x /root/no-panic-tools/target-flux9p ring-buffer "$1"
