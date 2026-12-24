| Pattern | Independently selected bad functions | Outcome |
|---|---|---|
| P01 | [`off_by_one`](logs/p01_guarded_index.bad.off_by_one.log), [`wrapped_guard`](logs/p01_guarded_index.bad.wrapped_guard.log) | off_by_one: REJECTED, wrapped_guard: REJECTED |
| P02 | [`wrong_base`](logs/p02_newtype_index.bad.wrong_base.log), [`weakened_constructor`](logs/p02_newtype_index.bad.weakened_constructor.log) | wrong_base: REJECTED, weakened_constructor: REJECTED |
| P03 | [`inclusive_loop`](logs/p03_loop_index.bad.inclusive_loop.log), [`wrong_radix`](logs/p03_loop_index.bad.wrong_radix.log) | inclusive_loop: REJECTED, wrong_radix: REJECTED |
| P04 | [`unvalidated_group`](logs/p04_nonzero_divisor.bad.unvalidated_group.log), [`unvalidated_size`](logs/p04_nonzero_divisor.bad.unvalidated_size.log) | unvalidated_group: REJECTED, unvalidated_size: REJECTED |
| P05 | [`use_after_teardown`](logs/p05_lifecycle_option.bad.use_after_teardown.log), [`teardown_while_borrowed`](logs/p05_lifecycle_option.bad.teardown_while_borrowed.log) | use_after_teardown: UNSUPPORTED, teardown_while_borrowed: UNSUPPORTED |
| P06 | [`wrong_constructor`](logs/p06_dynamic_type.bad.wrong_constructor.log), [`replaced_payload`](logs/p06_dynamic_type.bad.replaced_payload.log) | wrong_constructor: UNSUPPORTED, replaced_payload: UNSUPPORTED |
| P07 | [`during_construction`](logs/p07_weak_upgrade.bad.during_construction.log), [`orphan`](logs/p07_weak_upgrade.bad.orphan.log) | during_construction: UNSUPPORTED, orphan: UNSUPPORTED |
| P08 | [`before_boot`](logs/p08_init_once.bad.before_boot.log), [`early_callback`](logs/p08_init_once.bad.early_callback.log) | before_boot: UNSUPPORTED, early_callback: UNSUPPORTED |
| P09 | [`no_task`](logs/p09_task_context.bad.no_task.log), [`kernel_task`](logs/p09_task_context.bad.kernel_task.log) | no_task: UNSUPPORTED, kernel_task: UNSUPPORTED |
| P10 | [`overlapping`](logs/p10_refcell_borrow.bad.overlapping.log), [`reentrant`](logs/p10_refcell_borrow.bad.reentrant.log) | overlapping: UNSUPPORTED, reentrant: UNSUPPORTED |
| P11 | [`short_resize`](logs/p11_locked_collection.bad.short_resize.log), [`split_check`](logs/p11_locked_collection.bad.split_check.log) | short_resize: UNSUPPORTED, split_check: UNSUPPORTED |
| P12 | [`no_split`](logs/p12_ostd_contract.bad.no_split.log), [`empty_reader`](logs/p12_ostd_contract.bad.empty_reader.log) | no_split: REJECTED, empty_reader: REJECTED |
| P13 | [`missing_check`](logs/p13_caller_assert.bad.missing_check.log), [`partial_check`](logs/p13_caller_assert.bad.partial_check.log) | missing_check: REJECTED, partial_check: REJECTED |
| P14 | [`extra_console`](logs/p14_range_unreachable.bad.extra_console.log), [`extra_bit`](logs/p14_range_unreachable.bad.extra_bit.log) | extra_console: REJECTED, extra_bit: REJECTED |
| P15 | [`wrong_impl`](logs/p15_trait_dispatch.bad.wrong_impl.log), [`empty_output`](logs/p15_trait_dispatch.bad.empty_output.log) | wrong_impl: REJECTED, empty_output: REJECTED |
| P16 | [`missing_terminator`](logs/p16_iterator_closure.bad.missing_terminator.log), [`unchecked_map`](logs/p16_iterator_closure.bad.unchecked_map.log) | missing_terminator: REJECTED, unchecked_map: REJECTED |
| P17 | [`wrong_length`](logs/p17_conversions.bad.wrong_length.log), [`unchecked_narrow`](logs/p17_conversions.bad.unchecked_narrow.log) | wrong_length: REJECTED, unchecked_narrow: REJECTED |
| P18 | [`backwards`](logs/p18_time_arithmetic.bad.backwards.log), [`normalization_overflow`](logs/p18_time_arithmetic.bad.normalization_overflow.log) | backwards: REJECTED, normalization_overflow: REJECTED |
| P19 | [`failing_display`](logs/p19_strings_formatting.bad.failing_display.log), [`byte_prefix`](logs/p19_strings_formatting.bad.byte_prefix.log), [`unchecked_utf8`](logs/p19_strings_formatting.bad.unchecked_utf8.log) | failing_display: FRONTEND_ERROR, byte_prefix: REJECTED, unchecked_utf8: UNSUPPORTED |
| P20 | [`outer_still_held`](logs/p20_sleep_in_atomic.bad.outer_still_held.log), [`irq_disabled`](logs/p20_sleep_in_atomic.bad.irq_disabled.log) | outer_still_held: UNSUPPORTED, irq_disabled: UNSUPPORTED |
