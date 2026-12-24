Source-level candidates in non-test code: **1981** (regex census; see `collect_sites.py`). Sample: **246** sites, stratified by syntactic kind; **165** were real panic sites after inspection (81 regex false positives, mostly indexing-like syntax that is not an index expression).

| Class | Where the justifying fact lives | Sites | Share | 95% CI |
|---|---|---:|---:|---:|
| **J1 Local** | control flow in the same function | 19 | 12% | 7–17% |
| **J2 Caller** | a precondition on the arguments | 18 | 11% | 7–17% |
| **J3 Callee** | a postcondition of a called function | 17 | 10% | 7–16% |
| **J4 Type** | an invariant of an owned data type | 21 | 13% | 8–19% |
| **J5 Shared** | an invariant of lock-protected / interior-mutable state | 11 | 7% | 4–12% |
| **J6 Context** | the ambient execution context (boot phase, task context, borrow state) | 35 | 21% | 16–28% |
| **J7 Structure** | the shape of the object graph (dynamic type, `Weak` liveness, membership) | 36 | 22% | 16–29% |
| **J8 Environment** | well-formedness of unvalidated external data | 1 | 1% | 0–3% |
| **J9 None** | nothing: a real or intentional panic | 7 | 4% | 2–8% |
| | **Total** | 165 | 100% | |
