# Panic obligation ledger

Stage: S5. 12,261 distinct open obligation/limitation records from 14,782 diagnostics.

Clean means zero reported diagnostics in a completed unfiltered traversal. Existing exclusions and soundness gaps remain outside that claim. S6 marks implicit/unclassified refinement conditions. Tool limitations have separate records with sink=null. This is not a count of invisible Drop/function-pointer/async obligations.

| Module | Bodies | Clean | S1 checks | S2 panic | S3 library | S4 external | S5 indirect | S6 implicit/model | Tool limitations |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| arch | 315 | 193 | 0 | 2 | 48 | 105 | 3 | 0 | 66 |
| boot | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| context | 16 | 4 | 0 | 0 | 14 | 10 | 1 | 0 | 0 |
| device | 1640 | 1122 | 14 | 6 | 361 | 400 | 40 | 1 | 133 |
| driver | 1 | 0 | 0 | 0 | 1 | 3 | 0 | 0 | 0 |
| error | 31 | 24 | 0 | 1 | 5 | 0 | 1 | 0 | 0 |
| events | 347 | 278 | 3 | 1 | 52 | 33 | 7 | 0 | 0 |
| fs | 6376 | 4263 | 64 | 92 | 2001 | 1615 | 323 | 2 | 194 |
| init | 16 | 3 | 0 | 1 | 20 | 27 | 3 | 0 | 2 |
| ipc | 436 | 311 | 3 | 0 | 81 | 48 | 21 | 0 | 41 |
| net | 2509 | 1756 | 15 | 29 | 569 | 545 | 71 | 2 | 81 |
| power | 18 | 16 | 0 | 0 | 1 | 2 | 0 | 0 | 0 |
| process | 2776 | 1951 | 15 | 54 | 654 | 464 | 113 | 2 | 86 |
| sched | 155 | 63 | 12 | 5 | 69 | 59 | 30 | 0 | 0 |
| security | 249 | 138 | 1 | 0 | 69 | 106 | 10 | 0 | 2 |
| syscall | 4436 | 3395 | 36 | 7 | 752 | 577 | 277 | 0 | 171 |
| thread | 105 | 50 | 0 | 0 | 59 | 68 | 6 | 0 | 0 |
| time | 444 | 312 | 2 | 3 | 84 | 133 | 20 | 0 | 11 |
| util | 726 | 492 | 1 | 8 | 236 | 134 | 42 | 0 | 44 |
| vdso | 110 | 69 | 1 | 2 | 27 | 33 | 1 | 0 | 14 |
| vm | 524 | 315 | 3 | 34 | 230 | 277 | 51 | 2 | 0 |

IDs use def path + sink + occurrence ordinal, never line numbers. Def-path impl numbering and ordinal shifts limit cross-refactor stability; use this as a review ratchet, not a semantic correspondence proof.

Flux summary:
```
summary. 0 functions processed: 0 checked; 0 trusted; 0 ignored. 0 constraints solved. Finished in 294.67ms
summary. 1 functions processed: 0 checked; 1 trusted; 0 ignored. 0 constraints solved. Finished in 44.40ms
summary. 0 functions processed: 0 checked; 0 trusted; 0 ignored. 0 constraints solved. Finished in 61.02ms
summary. 0 functions processed: 0 checked; 0 trusted; 0 ignored. 0 constraints solved. Finished in 70.67ms
```
