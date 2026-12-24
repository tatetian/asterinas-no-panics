| | Without dependency MIR | With dependency MIR |
|---|---:|---:|
| Diagnostics | 21,476 | 14,999 |
| Bodies with zero diagnostics | 14,091 (66%) | 14,937 (70%) |
| Callee that never panics, but not inferred | 7,984 | 2,854 |
| Callee not yet classified | 6,706 | 5,430 |
| Callee with a real precondition | 4,168 | 4,159 |
| Indirect call | 1,302 | 1,240 |
| Direct call to a panic entry point | 280 | 280 |
| Assertion | 193 | 193 |
| Language feature the tool does not support | 842 | 842 |
| Effect reason `NoMIRAvailable` | 12,796 | 191 |
| Effect reason `Transitive` (a callee's body was inspected and may panic) | 6,505 | 12,592 |
| Wall-clock time | 389 s | 390 s |
