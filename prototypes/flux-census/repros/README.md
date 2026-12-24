# Reduced Flux failures

These files contain no refinement annotations. Run each with:

```sh
flux --crate-type=lib -Fno-panic -Fcheck-overflow=lazy -Fcatch-bugs FILE.rs
```

| File | Failure reproduced | Rust construct |
|---|---|---|
| `unsize_arc_dyn.rs` | `checker.rs:1739` | `Arc<T>` coercion to `Arc<dyn Trait>` |
| `unsize_arc_slice.rs` | `checker.rs:1739` | `Arc<[T; N]>` coercion to `Arc<[T]>` |
| `opaque_trait_return.rs` | `flux-desugar/src/lib.rs:107` | Return-position `impl FnMut` in a trait and its implementation |
| `dyn_fn_call.rs` | `flux-infer/src/infer.rs:1107` | Call through `&dyn Fn`, existential predicate mismatch |
| `iterator_projection.rs` | `flux-infer/src/projections.rs:402` | Generic iterator filter/map with a trait-method function item |

These reproduce four failure families (the first two are variants of unsizing), not necessarily every trigger of each internal error. Full diagnostics are saved beside each source. The separate `closure_guard_return.rs` is a negative reduction control: it is rejected for ordinary may-panic calls, and did **not** reproduce an internal error. The epoll inference-snapshot failure and overlayfs out-of-bounds checker panic were excluded in the kernel but were not independently minimized.
