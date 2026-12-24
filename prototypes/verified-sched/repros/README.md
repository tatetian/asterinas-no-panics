# Reproduction notes

`api-panics.rs` compiles the unchanged aster-seed Nice and ranged-integer source
files on the host, using the actual atomic-integer-wrapper proc macro compiled
for the experiment. The exact command and seven observed panic paths are in
`logs/api-panics.log`. This is an executable API counterexample, not a booted
kernel trace, and is separate from the seven seeded-bug tests.

`logs/11-unexclude.log.gz` removes all three inherited scheduler exclusions and
reproduces the enum-place failure and both dyn-FnMut/LocalRunQueue failures.
`logs/12-workaround.log.gz` tries value reconstruction for the setter and explicit
local dyn references for the two runqueue callbacks: the setter works, both
callback failures remain. `logs/pre-retry-*.txt` retain their original bodies.
The setter workaround is in the main patch; the unsuccessful callback rewrites
were restored and the two original exclusions retained.

`logs/atomic-hrn-attempt.rs` records the attempted stable-predicate Atomic model.
The generic constructor fails in `logs/14-atomic-state.log.gz` at fixpoint encoding
with `unexpected expr: $k0(a2)`. Using ordinary function-valued parameters instead
is rejected as undetermined (`logs/15-atomic-state.log`). This model is not linked
in the final candidate, and no atomic shared-state invariant is claimed.

A new fixpoint int/ADT sort crash in ClassScheduler::select_cpu is recorded in
`logs/17-cpu-model.log.gz`. Replacing for_each calls with explicit for loops removes
it (`logs/20-cpu-loop.log.gz`). A subsequent false-assertion probe inside the
closure was not reported in its already-failing iterator owner. The final patch
therefore extracts candidate evaluation into `consider_cpu`, exposing three
remaining obligations (`logs/21-helper.log.gz`). A false assertion in that helper
is rejected (`logs/helper-coverage.log.gz`). Both probe patches and
`logs/coverage-probes.json` retain this coverage audit. This is not an
accepted-program soundness counterexample.

No independent minimal compiler repro was completed. These are in-place retry
logs and source formulations, not evidence of successful verification of a
crashed body.
