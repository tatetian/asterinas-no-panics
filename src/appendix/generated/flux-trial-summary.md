| Measure | Value |
|---|---:|
| Bodies checked (functions and static initialisers, source-written and generated; closures are checked with their owner) | 21,231 |
| Accepted with zero diagnostics — no annotations, no contracts | **14,091 (66%)** |
| Exclusion records (the tool crashed or timed out on the item) | 950 |
| Diagnostics | 21,476 |
| Wall-clock time (8 cores) | **6.5 min** |
| Peak memory | 6.6 GiB |

The diagnostics break down as follows.

| Kind of diagnostic | Count | Share |
|---|---:|---:|
| Call to a function the verifier knows nothing about (no MIR, no contract) | 6,706 | 31% |
| Call to a function that, on inspection, never panics — only a contract is missing | 7,984 | 37% |
| Call to a function that panics under a condition (`unwrap`, indexing methods, …) | 4,168 | 19% |
| Call through a trait object, generic, or closure without an effect contract | 1,302 | 6% |
| Language feature the tool does not support | 842 | 4% |
| Explicit panic (`panic!`, `unreachable!`, failed `assert!`, …) | 280 | 1% |
| Compiler-inserted check (bounds, division) not proved | 193 | 1% |
| Other refinement error | 1 | 0% |

The third, sixth, and seventh rows — **4,641 diagnostics, 22%** — are places where the code itself states a condition under which it panics. The other rows are calls whose panic behaviour is unknown to the verifier: obligations too, in the ledger's sense, but ones that are closed by contracts, effect bounds on traits, and tool fixes rather than by reasoning about the kernel. (Unit: one diagnostic. A source expression can produce several, and one diagnostic can stand for many machine-code sites after inlining.)
