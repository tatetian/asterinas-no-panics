# No-panic soundness spot checks

Flux 94a2273, Rust nightly-2026-11-23, x86_64 host. Commands use `-Fno-panic -Fcheck-overflow=lazy`; the driver disables overflow checks. `external.rs` is compiled with `-Zalways-encode-mir` and no Flux metadata. No proof annotations are used.

**Five accepted, executable programs panic at runtime, across three mechanisms.** Acceptance was exit status 0; every runtime witness below exited 101 with a panic message.

| Probe | Flux result | Runtime witness |
|---|---|---|
| [drop_external](drop_external.rs) | ACCEPTED — gap | 101 |
| [fn_pointer_external](fn_pointer_external.rs) | ACCEPTED — gap | 101 |
| [fn_pointer_known](fn_pointer_known.rs) | ACCEPTED — gap | 101 |
| [dyn_external](dyn_external.rs) | Flux rejected | 101 |
| [const_initializer](const_initializer.rs) | rustc E0080 (compile-time rejection) | not executable: initialization fails |
| [static_initializer](static_initializer.rs) | rustc E0080 (compile-time rejection) | not executable: initialization fails |
| [const_function_runtime](const_function_runtime.rs) | Flux rejected | 101 |
| [closure_external](closure_external.rs) | Flux rejected | 101 |
| [closure_option_map](closure_option_map.rs) | Flux rejected | 101 |
| [closure_iterator_map](closure_iterator_map.rs) | Flux rejected | 101 |
| [async_local](async_local.rs) | Flux rejected | 101 |
| [async_external_await](async_external_await.rs) | ACCEPTED — gap | 101 |
| [async_local_panic](async_local_panic.rs) | ACCEPTED — gap | 101 |
| [closure_external_panic](closure_external_panic.rs) | Flux rejected | 101 |
| [closure_option_panic](closure_option_panic.rs) | Flux rejected | 101 |
| [drop_local](drop_local.rs) | Flux rejected | 101 |
| [operator_index](operator_index.rs) | Flux rejected | 101 |
| [operator_duration_add](operator_duration_add.rs) | Flux rejected | 101 |
| [operator_duration_sub](operator_duration_sub.rs) | Flux rejected | 101 |
| [overflow_add](overflow_add.rs) | Flux rejected | 101 |
| [overflow_sub](overflow_sub.rs) | Flux rejected | 101 |
| [overflow_mul](overflow_mul.rs) | Flux rejected | 101 |
| [overflow_shift](overflow_shift.rs) | Flux rejected | 101 |
| [overflow_neg](overflow_neg.rs) | Flux rejected | 101 |
| [cast_truncation](cast_truncation.rs) | Flux rejected | 101 |
| [cast_usize_isize](cast_usize_isize.rs) | Flux rejected | 101 |

## Confirmed gaps

- **External drop glue:** `drop_external.rs` accepts a by-value external `Bomb`; implicit scope exit invokes its panicking `Drop` implementation. The local `Drop` control is rejected because that implementation is checked directly.
- **Function pointers:** both an unknown `fn()` parameter and a pointer explicitly initialized to `external::explode` are accepted. `check_call` applies the no-panic predicate only when `callee_def_id` is present (`flux-refineck/src/checker.rs`, around line 847).
- **Async bodies:** a local async body containing `panic!` and an async body awaiting an external panicking future are accepted. Both panic on the first poll. A bounds check inside an async body is rejected, so the gap does not mean all coroutine verification is absent.

## Other results

- Dynamic dispatch through an external trait method was rejected as may-panic.
- Panicking const/static initializers are rejected by Rust constant evaluation, before Flux can check a valid executable program. The runtime call to a `const fn` with an invalid index is rejected by Flux.
- Panicking closures passed to an external higher-order function, `Option::map`, and an eagerly consumed iterator map are rejected. Lazy iterator construction alone would not execute a closure; the iterator probe uses `sum` to force evaluation.
- Slice indexing and overflowing/underflowing `Duration` arithmetic are rejected.
- In lazy overflow mode, the `+`, `-`, `*`, `<<`, unary `-`, narrowing `as`, and `usize -> isize` witnesses are all rejected. These operations normally wrap/truncate without panic with overflow checks off; each probe places a false assertion after the wrap/truncation. This tests that Flux does not incorrectly establish the assertion from unbounded-integer reasoning. These finite probes do not establish general soundness.

## Reproduce

Run `python3 ../scripts/probes.py` from this directory, or execute the exact Flux commands retained in `results.json`. Each `*_runtime.rs` includes the same source and supplies its concrete witness. Runtime builds use `rustc +nightly-2026-11-23 --edition=2024 -Coverflow-checks=off --extern external=libexternal.rlib`. Async drivers explicitly poll the future with a no-op waker.

Logs retain full diagnostics. `results.json` distinguishes Flux status, ordinary Rust compilation status, and execution status.
