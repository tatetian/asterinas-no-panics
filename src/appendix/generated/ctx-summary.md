The mechanism was prototyped outside Flux, as a compiler driver plus an effect analysis,
in two iterations ([Appendix E](../appendix/ctx-prototype.md)).

| | Iteration 1 (generic bodies, joined callees) | Iteration 2 (this chapter's formulation) |
|---|---:|---:|
| Graph | 39,885 bodies | 165,135 monomorphic instances |
| Call sites with a live atomic-mode guard | 8,412 | 12,996 |
| Sleep-in-atomic sites flagged (implementations joined) | 270 | 48 |
| Sleep-in-atomic sites flagged (31 declared interface bounds) | — | 133, of which 117 await an interface decision |
| Unwrapping reads of once-globals proved initialised | 48 of 180 | 97 of 180 with the base protocol; 94 of 180 with the 31-bound protocol of the row above |
| Confirmed hazards | 1 family (5 sites) | the same family |
| Protocol and primitive declarations | — | one file, about 60 entries |
| Analysis time, whole kernel | minutes | 5.5 minutes including extraction |

What the numbers support: the analysis scales to the whole kernel; with the modular
formulation its output is small enough to act on; it found a real sleep-in-atomic bug that
spans two subsystems; and declared interface bounds converge after a few dozen
declarations, each mechanically checked against all implementations.
What they do not support yet: a closed proof. Half of the initialisation readers are
outside the simple monotone model (conditional, hardware-dependent, per-CPU), and the
bridge into the refinement checker has not been built.
