| Baseline diagnostics | Root cause | Technique | Class |
|---:|---|---|---|
| 2 | Arc allocation/dereference contracts | source-audited extern contract or ported standard-library spec | J3 |
| 4 | conditional atomic ordering contracts | source-audited extern contract or ported standard-library spec | J3 |
| 2 | generic callback effect | no_panic_if(F::no_panic()) with checked callback callers still required | J2 |
| 5 | guard/reference contract | source-audited extern contract or ported standard-library spec | J3 |
| 21 | guard/reference or constructor contract | source-audited extern contract or ported standard-library spec | J3 |
| 3 | iterator/index control flow | explicit bounded loop | J1 |
| 3 | lossless primitive conversion contract | source-audited extern contract or ported standard-library spec | J3 |
| 13 | ported slice/iterator contracts | source-audited extern contract or ported standard-library spec | J3 |
| 9 | ranged ID representation and accessor contracts | source-audited extern contract or ported standard-library spec | J3 |
