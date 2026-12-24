# Induced obligations

A module can reach zero diagnostics by exporting its hard facts: a precondition on a
function other modules call, an invariant on a type other modules construct. Those
diagnostics appear in other modules' bodies. `induced.py` attributes every diagnostic
outside each round-3 module, in that module's final unfiltered run, to the annotation it
depends on, using the verifier's own secondary spans ("this is the condition that cannot
be proved") and the callee named in "call to … may panic" messages.

| | Scheduler | IPC |
|---|---:|---:|
| Error records in the final run | 17,824 | 10,467 |
| With primary location in the module | 0 | 0 |
| Outside the module, depending on an annotation in the module's files or on one of its functions | 0 | 0 |
| Outside the module, depending on a contract in the shared specification crates | 1,791 | 1,979 |

Limits. The last row cannot be attributed from one run: a contract in a specification
crate is shared, and telling whether a module's proof added or strengthened it needs a
second run with the module's specification changes reverted. That run was not made.
The scheduler proof also changed four files outside `sched/` (two system calls, `clone`,
and a `procfs` file), which is where the obligations it exported were discharged.
