# Panic obligation ledger

Stage: S3. 12,942 distinct open obligation/limitation records from 15,512 diagnostics.

Clean means zero reported diagnostics in a completed unfiltered traversal. Existing exclusions and soundness gaps remain outside that claim. S6 marks implicit/unclassified refinement conditions. Tool limitations have separate records with sink=null. This is not a count of invisible Drop/function-pointer/async obligations.

| Module | Bodies | Clean | S1 checks | S2 panic | S3 library | S4 external | S5 indirect | S6 implicit/model | Tool limitations |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| arch | 315 | 193 | 0 | 2 | 48 | 110 | 3 | 0 | 66 |
| boot | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| context | 16 | 3 | 0 | 0 | 17 | 12 | 1 | 0 | 0 |
| device | 1640 | 1109 | 14 | 6 | 386 | 426 | 44 | 1 | 133 |
| driver | 1 | 0 | 0 | 0 | 1 | 3 | 0 | 0 | 0 |
| error | 31 | 24 | 0 | 1 | 5 | 0 | 1 | 0 | 0 |
| events | 347 | 271 | 3 | 1 | 62 | 35 | 8 | 0 | 0 |
| fs | 6376 | 4215 | 64 | 92 | 2147 | 1681 | 323 | 2 | 194 |
| init | 16 | 3 | 0 | 1 | 20 | 27 | 3 | 0 | 2 |
| ipc | 436 | 308 | 3 | 0 | 88 | 48 | 21 | 0 | 41 |
| net | 2509 | 1730 | 15 | 29 | 640 | 567 | 71 | 2 | 81 |
| power | 18 | 16 | 0 | 0 | 1 | 2 | 0 | 0 | 0 |
| process | 2776 | 1909 | 15 | 54 | 756 | 469 | 113 | 2 | 86 |
| sched | 155 | 62 | 12 | 5 | 82 | 59 | 30 | 0 | 0 |
| security | 249 | 138 | 1 | 0 | 74 | 110 | 10 | 0 | 2 |
| syscall | 4436 | 3389 | 36 | 7 | 822 | 599 | 277 | 0 | 171 |
| thread | 105 | 43 | 0 | 0 | 72 | 68 | 6 | 0 | 0 |
| time | 444 | 307 | 2 | 3 | 90 | 134 | 21 | 0 | 11 |
| util | 726 | 487 | 1 | 8 | 247 | 156 | 42 | 0 | 44 |
| vdso | 110 | 69 | 1 | 2 | 28 | 33 | 1 | 0 | 14 |
| vm | 524 | 304 | 3 | 33 | 238 | 284 | 51 | 2 | 1 |

IDs use def path + sink + occurrence ordinal, never line numbers. Def-path impl numbering and ordinal shifts limit cross-refactor stability; use this as a review ratchet, not a semantic correspondence proof.

Flux summary:
```
summary. 0 functions processed: 0 checked; 0 trusted; 0 ignored. 0 constraints solved. Finished in 300.42ms
summary. 1 functions processed: 0 checked; 1 trusted; 0 ignored. 0 constraints solved. Finished in 44.70ms
summary. 0 functions processed: 0 checked; 0 trusted; 0 ignored. 0 constraints solved. Finished in 22.85ms
summary. 0 functions processed: 0 checked; 0 trusted; 0 ignored. 0 constraints solved. Finished in 51.96ms
```
