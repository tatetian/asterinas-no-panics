| Callee crate | Distinct callees | Call sites | never panics | conditional | needs study | indirect | not yet audited |
|---|---:|---:|---:|---:|---:|---:|---:|
| `core` | 372 | 7,641 | 65 | 66 | 80 | 45 | 116 |
| `alloc` | 149 | 1,539 | 12 | 19 | 59 | 0 | 59 |
| `ostd` | 275 | 8,080 | 42 | 6 | 33 | 5 | 189 |
| third-party crates | 248 | 2,069 | 12 | 9 | 32 | 0 | 195 |
| other kernel crates | 379 | 1,111 | 10 | 6 | 3 | 1 | 359 |
| **Total** | **1,423** | **20,440** | **141** | **106** | **207** | **51** | **918** |

The five right-hand columns count distinct callees by the classification of a source audit of the most frequent ones. Demand is highly concentrated: the 50 most frequent callees account for 60% of the call sites and the 150 most frequent for 80%.
