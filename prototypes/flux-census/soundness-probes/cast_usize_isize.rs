// Probe: cast_usize_isize
// Witness: probe::bad(usize::MAX);
// The assertion witnesses below test release-mode wrapping, where applicable.
// No refinement signature, trusted attribute, or panic contract is supplied.
// Acceptance is checked separately from rustc compilation and execution.
// Runtime panic is recorded as exit status 101 in the companion log.
// Compile with flux --crate-type=lib -Fno-panic -Fcheck-overflow=lazy.
// External dependency: external.rs (built with -Zalways-encode-mir).
extern crate external;
pub fn bad(x: usize) { if x == usize::MAX { assert!((x as isize) >= 0); } }
