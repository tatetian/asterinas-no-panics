| Cause | Excluded items |
|---|---:|
| Unsizing coercion to a trait object (`Arc<T>` → `Arc<dyn Trait>`) | 423 |
| `bitflags`-generated forwarding methods (associated-type mismatch) | 356 |
| Subtyping between trait-object types with existential predicates | 57 |
| Macro-generated trait-object coercions | 24 |
| Associated-type projection normalisation | 17 |
| Higher-ranked `dyn FnMut` predicate subtyping | 16 |
| Solver timeout (20 s) | 13 |
| Return-position `impl Trait` | 5 |
| Other (type inference failures, derives on trait-object fields, static initialisers, …) | 39 |
| **Total** | **950** |
