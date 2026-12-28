| Probe | Runs and panics? | Flux, refinement checking only | Flux, no-panic mode |
|---|---|---|---|
| `p01_cfg_shadow` | yes: index out of bounds: the len is 64 but the index is 94 | ACCEPTED — GAP | ACCEPTED — GAP |
| `p02_generic_default` | yes: attempt to divide by zero | rejected | rejected |
| `p03_mem_take` | yes: attempt to divide by zero | rejected | rejected |
| `p04_take_assume_parametric` | yes: attempt to divide by zero | ACCEPTED — GAP | ACCEPTED — GAP |
| `p05_drop_unfolded` | yes: attempt to divide by zero | rejected | rejected |
| `p06_fn_pointer_refined` | yes: index out of bounds: the len is 4 but the index is 10 | rejected | rejected |
| `p07_dyn_stricter_impl` | yes: index out of bounds: the len is 4 but the index is 10 | rejected | rejected |
| `p08_boxed_closure_refined` | yes: index out of bounds: the len is 4 but the index is 10 | tool crash | tool crash |
| `p09_static_initialiser` | yes: attempt to divide by zero | rejected | rejected |
| `p10_derive_default` | yes: attempt to divide by zero | rejected | rejected |
| `p11_signed_div_min` | yes: attempt to divide with overflow | rejected | rejected |
| `p12_signed_rem_min` | yes: attempt to calculate the remainder with overflow | rejected | rejected |
| `p13_mem_swap_field` | yes: attempt to divide by zero | rejected | rejected |
| `p14_cell_path_condition` | yes: index out of bounds: the len is 3 but the index is 100 | rejected | rejected |
| `p15_generic_clone_index` | yes: attempt to divide by zero | rejected | rejected |
| `p16_dyn_coercion_mut` | yes: attempt to divide by zero | ACCEPTED — GAP | ACCEPTED — GAP |
| `p17_dyn_coercion_cell` | yes: attempt to divide by zero | ACCEPTED — GAP | ACCEPTED — GAP |
| `p18_direct_method` | yes: attempt to divide by zero | rejected | rejected |
| `p19_generic_method` | yes: attempt to divide by zero | rejected | rejected |
| `p20_closure_direct_call` | yes: index out of bounds: the len is 1 but the index is 9 | ACCEPTED — GAP | ACCEPTED — GAP |
| `p21_closure_to_fn_pointer` | yes: index out of bounds: the len is 4 but the index is 7 | ACCEPTED — GAP | ACCEPTED — GAP |
| `p22_closure_in_field` | yes: index out of bounds: the len is 4 but the index is 7 | ACCEPTED — GAP | ACCEPTED — GAP |
| `p23_constant_attribute` | yes: index out of bounds: the len is 64 but the index is 94 | ACCEPTED — GAP | ACCEPTED — GAP |
| `p24_axiom_in_defs` | yes: index out of bounds: the len is 1 but the index is 9 | ACCEPTED — GAP | ACCEPTED — GAP |
| `p25_closure_through_bound` | yes: index out of bounds: the len is 1 but the index is 9 | rejected | rejected |
| `p26_extern_spec_default` | yes: called `Option::unwrap()` on a `None` value | ACCEPTED — GAP | ACCEPTED — GAP |
| `p27_panic_condition_on_entry` | yes: called `Option::unwrap()` on a `None` value | ACCEPTED — GAP | ACCEPTED — GAP |
| `p28_invariant_on_trusted_result` | yes: attempt to divide by zero | ACCEPTED — GAP | ACCEPTED — GAP |
