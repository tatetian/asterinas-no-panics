#!/bin/bash
# regress.sh: checks every program of the three reviews and of our probes, with the contracts
# and the patched Flux (FLUX_SYSROOT), and lists each `bad_*` function that is not reported.
# IN HELPER means: reported in an item that the function uses. What remains ACCEPTED must be
# the programs for the assumptions that the book lists (specialization, a lawful `Ord`, the
# length of a join, zero-sized items, conditions in words). The programs of review1 that are
# not in review1/lib are checked without the contracts.
# Run proof/setup.sh first: the contracts are taken from the workspace that it assembles (build/proof).
R=$(cd "$(dirname "$0")" && pwd); O=${1:-$R/../../../build/reviews}; mkdir -p $O/lib/t/src; O=$(cd $O && pwd); : > $O/ALL.txt
S=${FLUX_SYSROOT:-/root/.flux-patched3/sysroot}; FLUX_SRC=${FLUX_SRC:-/root/no-panic-tools/flux-src}
W=${PROOF_WORKSPACE:-$R/../../../build/proof}; W=$(cd $W && pwd) || exit 1
[ -d $W/specs/flux-core ] || { echo "no contracts in $W: run proof/setup.sh"; exit 1; }
printf '[workspace]\nresolver = "2"\nmembers = ["t"]\n' > $O/lib/Cargo.toml
printf '[package]\nname = "t"\nversion = "0.1.0"\nedition = "2024"\n[dependencies]\nflux-core = { path = "%s/specs/flux-core" }\nflux-attrs = { path = "%s/lib/flux-attrs" }\nflux-alloc = { path = "%s/specs/flux-alloc" }\n[package.metadata.flux]\nenabled = true\nno-panic = true\ncheck-overflow = "lazy"\n' $W $FLUX_SRC $W > $O/lib/t/Cargo.toml
for f in $R/review3/*.rs $R/review2/*.rs $R/review1/lib/*.rs $R/probes/*.rs; do
  n=$(basename $(dirname $f))_$(basename $f .rs); cp $f $O/lib/t/src/lib.rs
  (cd $O/lib && FLUX_SYSROOT=$S CARGO_TARGET_DIR=$O/target CARGO_NET_OFFLINE=true CARGO_INCREMENTAL=0 FLUXFLAGS="-Fcatch-bugs" timeout 580 cargo +nightly-2026-11-23 flux check -p t -j2 --message-format short 2>&1 | grep error | grep -v "could not compile\|aborting") > $O/$n.log
  echo "== $n: $(grep -c error $O/$n.log) reports" >> $O/ALL.txt; python3 -I $R/verdict2.py $f $O/$n.log | grep -v REPORTED >> $O/ALL.txt
done
for f in $R/review1/*.rs; do
  n=review1_$(basename $f .rs)
  FLUX_SYSROOT=$S timeout 280 $S/bin/flux --edition=2024 --crate-type=lib --cfg flux -Fno-panic -Fcheck-overflow=lazy -Fcatch-bugs --out-dir $O $f 2>&1 | sed 's/\x1b\[[0-9;]*m//g' | python3 -I -c 'import re,sys
for m in re.finditer(r"(error[^\n]*)\n\s*--> [^\n:]*:(\d+):(\d+)",sys.stdin.read()): print(f"lib.rs:{m[2]}:{m[3]}: {m[1]}")' > $O/$n.log
  echo "== $n: $(grep -c error $O/$n.log) reports" >> $O/ALL.txt; python3 -I $R/verdict2.py $f $O/$n.log | grep -v REPORTED >> $O/ALL.txt
done
grep ACCEPTED $O/ALL.txt | sort | uniq -c
