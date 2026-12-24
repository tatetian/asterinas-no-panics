# Infinite iterator compatibility control

The one-body, unannotated `Infinite::next` implementation is valid Rust. The imported S2 generic Iterator model rejects it with two postcondition errors (exit 101); the corrected S3+ model accepts it (one checked body, exit 0). `results.json` records commands, and the compressed logs retain the evidence. The first temporary-manifest attempt failed workspace discovery; the retained imported-model log is the corrected run.

To reproduce the imported model, extract `../../results/S2/specs.tar.gz` into a scratch directory and point this manifest at its `specs/flux-core`; exclude those standalone spec workspaces from the scratch workspace. The delivered manifest uses the final library. Set CARGO_NET_OFFLINE=true, CARGO_TARGET_DIR to a scratch directory, and FLUXFLAGS="-Fcatch-bugs -Fsummary -Ftimings -Ffixpoint-timeout=20".
