# Flux version comparison

Date: 2026-12-27. Duration: 6.71 s. Controls valid: True.

Baseline: `flux 94a2273 (2026-12-17)` from the selected installation (patch status is tested separately).
Newest: `flux 9f00f61850 (2026-12-24)`. Host checks; abort_caller also rebuilds its dependency with each panic strategy.

Each row is a fresh run on a temporary copy. Diagnostics, locations, commands, and runtime evidence paths are in results.json.

| Example (under prototypes/) | Mode | 94a2273 | 9f00f61850 |
|---|---|---|---|
| `refinement-probes/p02_generic_default.rs` | no-panic | rejected | rejected |
| `refinement-probes/p02_generic_default.rs` | refine | rejected | rejected |
| `refinement-probes/p03_mem_take.rs` | no-panic | rejected | rejected |
| `refinement-probes/p03_mem_take.rs` | refine | rejected | rejected |
| `refinement-probes/p04_take_assume_parametric.rs` | no-panic | accepted | accepted |
| `refinement-probes/p04_take_assume_parametric.rs` | refine | accepted | accepted |
| `refinement-probes/p05_drop_unfolded.rs` | no-panic | rejected | rejected |
| `refinement-probes/p05_drop_unfolded.rs` | refine | rejected | rejected |
| `refinement-probes/p06_fn_pointer_refined.rs` | no-panic | rejected | rejected |
| `refinement-probes/p06_fn_pointer_refined.rs` | refine | rejected | rejected |
| `refinement-probes/p07_dyn_stricter_impl.rs` | no-panic | rejected | rejected |
| `refinement-probes/p07_dyn_stricter_impl.rs` | refine | rejected | rejected |
| `refinement-probes/p08_boxed_closure_refined.rs` | no-panic | internal error | internal error |
| `refinement-probes/p08_boxed_closure_refined.rs` | refine | internal error | internal error |
| `refinement-probes/p09_static_initialiser.rs` | no-panic | rejected | rejected |
| `refinement-probes/p09_static_initialiser.rs` | refine | rejected | rejected |
| `refinement-probes/p10_derive_default.rs` | no-panic | rejected | rejected |
| `refinement-probes/p10_derive_default.rs` | refine | rejected | rejected |
| `refinement-probes/p11_signed_div_min.rs` | no-panic | rejected | rejected |
| `refinement-probes/p11_signed_div_min.rs` | refine | rejected | rejected |
| `refinement-probes/p12_signed_rem_min.rs` | no-panic | rejected | rejected |
| `refinement-probes/p12_signed_rem_min.rs` | refine | rejected | rejected |
| `refinement-probes/p13_mem_swap_field.rs` | no-panic | rejected | rejected |
| `refinement-probes/p13_mem_swap_field.rs` | refine | rejected | rejected |
| `refinement-probes/p14_cell_path_condition.rs` | no-panic | rejected | rejected |
| `refinement-probes/p14_cell_path_condition.rs` | refine | rejected | rejected |
| `refinement-probes/p15_generic_clone_index.rs` | no-panic | rejected | rejected |
| `refinement-probes/p15_generic_clone_index.rs` | refine | rejected | rejected |
| `refinement-probes/p16_dyn_coercion_mut.rs` | no-panic | accepted | accepted |
| `refinement-probes/p16_dyn_coercion_mut.rs` | refine | accepted | accepted |
| `refinement-probes/p17_dyn_coercion_cell.rs` | no-panic | accepted | accepted |
| `refinement-probes/p17_dyn_coercion_cell.rs` | refine | accepted | accepted |
| `refinement-probes/p18_direct_method.rs` | no-panic | rejected | rejected |
| `refinement-probes/p18_direct_method.rs` | refine | rejected | rejected |
| `refinement-probes/p19_generic_method.rs` | no-panic | rejected | rejected |
| `refinement-probes/p19_generic_method.rs` | refine | rejected | rejected |
| `refinement-probes/p20_closure_direct_call.rs` | no-panic | accepted | accepted |
| `refinement-probes/p20_closure_direct_call.rs` | refine | accepted | accepted |
| `refinement-probes/p21_closure_to_fn_pointer.rs` | no-panic | accepted | accepted |
| `refinement-probes/p21_closure_to_fn_pointer.rs` | refine | accepted | accepted |
| `refinement-probes/p22_closure_in_field.rs` | no-panic | accepted | accepted |
| `refinement-probes/p22_closure_in_field.rs` | refine | accepted | accepted |
| `refinement-probes/p23_constant_attribute.rs` | no-panic | accepted | accepted |
| `refinement-probes/p23_constant_attribute.rs` | refine | accepted | accepted |
| `refinement-probes/p24_axiom_in_defs.rs` | no-panic | accepted | accepted |
| `refinement-probes/p24_axiom_in_defs.rs` | refine | accepted | accepted |
| `refinement-probes/p25_closure_through_bound.rs` | no-panic | rejected | rejected |
| `refinement-probes/p25_closure_through_bound.rs` | refine | rejected | rejected |
| `refinement-probes/p26_extern_spec_default.rs` | no-panic | accepted | accepted |
| `refinement-probes/p26_extern_spec_default.rs` | refine | accepted | accepted |
| `refinement-probes/p27_panic_condition_on_entry.rs` | no-panic | accepted | accepted |
| `refinement-probes/p27_panic_condition_on_entry.rs` | refine | accepted | accepted |
| `refinement-probes/p28_invariant_on_trusted_result.rs` | no-panic | accepted | accepted |
| `refinement-probes/p28_invariant_on_trusted_result.rs` | refine | accepted | accepted |
| `flux-census/soundness-probes/async_external_await.rs` | no-panic | accepted | accepted |
| `flux-census/soundness-probes/async_local.rs` | no-panic | rejected | rejected |
| `flux-census/soundness-probes/async_local_panic.rs` | no-panic | accepted | accepted |
| `flux-census/soundness-probes/cast_truncation.rs` | no-panic | rejected | rejected |
| `flux-census/soundness-probes/cast_usize_isize.rs` | no-panic | rejected | rejected |
| `flux-census/soundness-probes/closure_external.rs` | no-panic | rejected | rejected |
| `flux-census/soundness-probes/closure_external_panic.rs` | no-panic | rejected | rejected |
| `flux-census/soundness-probes/closure_iterator_map.rs` | no-panic | rejected | rejected |
| `flux-census/soundness-probes/closure_option_map.rs` | no-panic | rejected | rejected |
| `flux-census/soundness-probes/closure_option_panic.rs` | no-panic | rejected | rejected |
| `flux-census/soundness-probes/const_function_runtime.rs` | no-panic | rejected | rejected |
| `flux-census/soundness-probes/const_initializer.rs` | no-panic | rejected | rejected |
| `flux-census/soundness-probes/drop_external.rs` | no-panic | accepted | accepted |
| `flux-census/soundness-probes/drop_local.rs` | no-panic | rejected | rejected |
| `flux-census/soundness-probes/dyn_external.rs` | no-panic | rejected | rejected |
| `flux-census/soundness-probes/fn_pointer_external.rs` | no-panic | accepted | accepted |
| `flux-census/soundness-probes/fn_pointer_known.rs` | no-panic | accepted | accepted |
| `flux-census/soundness-probes/operator_duration_add.rs` | no-panic | rejected | rejected |
| `flux-census/soundness-probes/operator_duration_sub.rs` | no-panic | rejected | rejected |
| `flux-census/soundness-probes/operator_index.rs` | no-panic | rejected | rejected |
| `flux-census/soundness-probes/overflow_add.rs` | no-panic | rejected | rejected |
| `flux-census/soundness-probes/overflow_add.rs` | overflow-none | accepted | accepted |
| `flux-census/soundness-probes/overflow_mul.rs` | no-panic | rejected | rejected |
| `flux-census/soundness-probes/overflow_mul.rs` | overflow-none | accepted | accepted |
| `flux-census/soundness-probes/overflow_neg.rs` | no-panic | rejected | rejected |
| `flux-census/soundness-probes/overflow_neg.rs` | overflow-none | accepted | accepted |
| `flux-census/soundness-probes/overflow_shift.rs` | no-panic | rejected | rejected |
| `flux-census/soundness-probes/overflow_sub.rs` | no-panic | rejected | rejected |
| `flux-census/soundness-probes/static_initializer.rs` | no-panic | rejected | rejected |
| `flux-census/repros/closure_guard_return.rs` | no-panic | rejected | rejected |
| `flux-census/repros/dyn_fn_call.rs` | no-panic | internal error | internal error |
| `flux-census/repros/iterator_projection.rs` | no-panic | internal error | internal error |
| `flux-census/repros/opaque_trait_return.rs` | no-panic | internal error | internal error |
| `flux-census/repros/unsize_arc_dyn.rs` | no-panic | internal error | internal error |
| `flux-census/repros/unsize_arc_slice.rs` | no-panic | internal error | internal error |
| `patterns/flux/experiments/drop_glue.rs` | encoding | rejected | rejected |
| `patterns/flux/experiments/library_specs.rs` | encoding | accepted | accepted |
| `patterns/flux/experiments/p06_arc_unsize.rs` | encoding | internal error | internal error |
| `patterns/flux/experiments/p06_indexed_handle.rs` | encoding | accepted | accepted |
| `patterns/flux/experiments/p07_owner_witness.rs` | encoding | accepted | accepted |
| `patterns/flux/experiments/p08_boot_token.rs` | encoding | rejected | rejected |
| `patterns/flux/experiments/p09_task_token.rs` | encoding | rejected | rejected |
| `patterns/flux/experiments/p10_borrow_token.rs` | encoding | rejected | rejected |
| `patterns/flux/experiments/p16_annotated_iterator.rs` | encoding | rejected | rejected |
| `patterns/flux/experiments/p17_assoc_sort_crash.rs` | encoding | internal error | internal error |
| `patterns/flux/experiments/p19_boundary_specs.rs` | encoding | accepted | accepted |
| `patterns/flux/experiments/p20_affine_capability.rs` | encoding | accepted | accepted |
| `patterns/flux/experiments/p20_explicit_context.rs` | encoding | accepted | accepted |
| `patterns/flux/book-examples/lock_invariant.rs` | good | accepted | accepted |
| `patterns/flux/book-examples/lock_invariant_broken.rs` | good | rejected | rejected |
| `patterns/flux/book-examples/lock_twice.rs` | good | rejected | rejected |
| `patterns/flux/book-examples/wrapping_guard.rs` | good | rejected | rejected |
| `patterns/flux/book-examples/trait_not_repeated.rs` | good | rejected | rejected |
| `patterns/flux/book-examples/trait_repeated.rs` | good | accepted | accepted |
| `patterns/flux/book-examples/trait_zero.rs` | good | rejected | rejected |
| `patterns/flux/book-examples/p11_trusted_mutant.rs` | good | accepted | accepted |
| `patterns/flux/p03_loop_index.rs` | good | accepted | accepted |
| `patterns/flux/p06_dynamic_type.rs` | good | accepted | accepted |
| `patterns/flux/p11_locked_collection.rs` | good | accepted | accepted |
| `patterns/flux/p16_iterator_closure.rs` | good | accepted | accepted |
| `patterns/flux/p19_strings_formatting.rs` | good | rejected | rejected |
| `patterns/flux/p20_sleep_in_atomic.rs` | good | rejected | rejected |
| `refinement-probes/asm-dependency/caller.rs` | no-panic | accepted | accepted |
| `refinement-probes/asm-dependency/control.rs` | no-panic | rejected | rejected |
| `contract-ablation/repros/iterator-control/lib.rs` | bundled-model | rejected | rejected |
| `flux-status/examples/boxed_trait.rs` | no-panic | internal error | accepted |
| `flux-status/examples/boxed_fn_once.rs` | no-panic | rejected | rejected |
| `flux-status/examples/masked_index.rs` | no-panic | rejected | rejected |
| `flux-status/examples/duplicate_feature.rs` | no-panic | rejected | accepted |
| `flux-status/examples/guard_place.rs` | repeated | rejected | rejected |
| `flux-status/examples/guard_place.rs` | rebound | accepted | accepted |
| `flux-status/examples/element_type.rs` | index | rejected | rejected |
| `flux-status/examples/element_type.rs` | get | rejected | rejected |
| `flux-status/examples/abort_checks.rs` | abort | rejected | rejected |
| `flux-status/examples/abort_caller.rs` | abort | accepted | accepted |
| `flux-status/examples/abort_checks.rs` | unwind | rejected | rejected |
| `flux-status/examples/abort_caller.rs` | unwind | rejected | rejected |

## Internal errors

| Example | Version | Flux source location |
|---|---|---|
| `p08_boxed_closure_refined.rs` (no-panic) | 94a2273 | crates/flux-refineck/src/checker.rs:1739:17 |
| `p08_boxed_closure_refined.rs` (no-panic) | 9f00f61850 | crates/flux-infer/src/infer.rs:1107:17 |
| `p08_boxed_closure_refined.rs` (refine) | 94a2273 | crates/flux-refineck/src/checker.rs:1739:17 |
| `p08_boxed_closure_refined.rs` (refine) | 9f00f61850 | crates/flux-infer/src/infer.rs:1107:17 |
| `dyn_fn_call.rs` (no-panic) | 94a2273 | crates/flux-infer/src/infer.rs:1107:17 |
| `dyn_fn_call.rs` (no-panic) | 9f00f61850 | crates/flux-infer/src/infer.rs:1107:17 |
| `iterator_projection.rs` (no-panic) | 94a2273 | crates/flux-infer/src/projections.rs:402:13 |
| `iterator_projection.rs` (no-panic) | 9f00f61850 | crates/flux-infer/src/projections.rs:402:13 |
| `opaque_trait_return.rs` (no-panic) | 94a2273 | crates/flux-desugar/src/lib.rs:107:24 |
| `opaque_trait_return.rs` (no-panic) | 9f00f61850 | crates/flux-desugar/src/lib.rs:107:24 |
| `unsize_arc_dyn.rs` (no-panic) | 94a2273 | crates/flux-refineck/src/checker.rs:1739:17 |
| `unsize_arc_dyn.rs` (no-panic) | 9f00f61850 | crates/flux-refineck/src/checker.rs:1745:17 |
| `unsize_arc_slice.rs` (no-panic) | 94a2273 | crates/flux-refineck/src/checker.rs:1739:17 |
| `unsize_arc_slice.rs` (no-panic) | 9f00f61850 | crates/flux-refineck/src/checker.rs:1745:17 |
| `p06_arc_unsize.rs` (encoding) | 94a2273 | crates/flux-refineck/src/checker.rs:1739:17 |
| `p06_arc_unsize.rs` (encoding) | 9f00f61850 | crates/flux-refineck/src/checker.rs:1745:17 |
| `p17_assoc_sort_crash.rs` (encoding) | 94a2273 | crates/flux-infer/src/fixpoint_encoding.rs:827:43 |
| `p17_assoc_sort_crash.rs` (encoding) | 9f00f61850 | crates/flux-infer/src/fixpoint_encoding.rs:827:43 |
| `boxed_trait.rs` (no-panic) | 94a2273 | crates/flux-refineck/src/checker.rs:1739:17 |

## Separately built assertion-fix control

The abort-dependency caller is **rejected** with the supplied patched driver. This does not replace either version column. Driver hashes and the diagnostic are in results.json.
