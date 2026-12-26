Run `python3 contract-tests/run.py` from the repository root. This compiles a std
host executable with the same pinned Rust toolchain; it never executes OSTD.
`results.json` records the last run. `coverage.json` maps declarations to test
functions and to the separate Flux probes. Regenerate it with
`python3 contract-tests/coverage.py` after changing the ledger.

The program compares numerical result formulas against wide-integer models,
checks slice/range/array/vector lengths and discriminants, exercises valid and
invalid atomic orderings, and tests callbacks/destructors that panic. It uses
41,365 boundary/random numeric pairs and 4,096 random structure transitions,
as well as exhaustive small slice ranges and zero-sized allocation boundaries.

Allocation bounds at enormous sizes are compared to `Layout::array`, the
upstream checked layout construction, without attempting exabyte allocations.
Ordinary allocations and zero-sized `usize::MAX` vectors are executed. The tests
assume available memory, lawful comparisons and the documented callback
conditions. Sampling does not establish those universal external assumptions.

No host test proves OSTD hardware, scheduler, mapping-state, or context claims.
Those are explicitly recorded in `specs/ledger.json` for separate checking.
