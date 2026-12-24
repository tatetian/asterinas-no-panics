#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Regression tests for graph/sink distinctions important to this audit."""
import unittest

from panic_audit import (
    Function, Instruction, Crates, ROOT, build_graph, collect_sites,
    error_type, identify_sinks, must_hit_sink, named_sink, parse_instruction,
    reverse_reachable,
)


def ins(pc, op, target=None, indirect=False, size=1):
    return Instruction(pc, size, op, "", target, indirect)


def fun(pc, name, instructions):
    return Function(pc, max(i.address + i.size for i in instructions) - pc,
                    name, [name], ".text", "STT_FUNC", instructions=instructions)


class AuditTests(unittest.TestCase):
    def test_decode_direct_call_bytes(self):
        i = parse_instruction("ffffffff884298f9: e8 02 00 00 00       \tcallq\t0xffffffff88429900 <core::panicking::panic_fmt>\n")
        self.assertEqual((i.size, i.target, i.call, i.indirect), (5, 0xffffffff88429900, True, False))

    def test_indirect_memory_register_and_notrack(self):
        for text in ("10: ff 50 18  callq *0x18(%rax)", "10: ff d0  callq *%rax", "10: 3e ff e0 notrack jmpq *%rax"):
            i = parse_instruction(text)
            self.assertTrue(i.indirect)
            self.assertIsNone(i.target)

    def test_tail_call_and_local_branch(self):
        a = fun(10, "a", [ins(10, "jne", 12), ins(11, "nop"), ins(12, "jmp", 20)])
        b = fun(20, "core::panicking::panic", [ins(20, "ud2")])
        owner = build_graph([a, b])
        self.assertEqual(a.edges, {20})
        self.assertTrue(must_hit_sink(a, {20}, owner))

    def test_returning_branch_is_not_sink(self):
        a = fun(10, "a", [ins(10, "jne", 12), ins(11, "retq"), ins(12, "jmp", 20)])
        b = fun(20, "core::panicking::panic", [ins(20, "ud2")])
        owner = build_graph([a, b])
        self.assertFalse(must_hit_sink(a, {20}, owner))

    def test_cycle_is_not_unconditional_failure(self):
        a = fun(10, "a", [ins(10, "jne", 10), ins(11, "jmp", 20)])
        b = fun(20, "core::panicking::panic", [ins(20, "ud2")])
        owner = build_graph([a, b])
        self.assertFalse(must_hit_sink(a, {20}, owner))

    def test_successful_nonreturn_followed_by_panic_is_not_sink(self):
        a = fun(10, "a", [ins(10, "callq", 30), ins(11, "callq", 20)])
        panic = fun(20, "core::panicking::panic", [ins(20, "ud2")])
        poweroff = fun(30, "normal_poweroff", [ins(30, "jmp", 30)])
        fs = [a, panic, poweroff]
        owner = build_graph(fs)
        identify_sinks(fs, owner)
        self.assertIsNone(a.sink)
        self.assertTrue(must_hit_sink(a, {20}, owner, allow_returning_calls=True))

    def test_transitive_indirect_callee_is_not_closed_clean(self):
        a = fun(10, "a", [ins(10, "callq", 20), ins(11, "retq")])
        b = fun(20, "b", [ins(20, "callq", indirect=True), ins(21, "retq")])
        build_graph([a, b])
        self.assertEqual(a.indirect_calls, 0)
        self.assertEqual(reverse_reachable({20}, [a, b]), {10, 20})

    def test_allocation_exclusion_blocks_internal_panic_path(self):
        caller = fun(10, "caller", [ins(10, "callq", 20), ins(11, "retq")])
        alloc = fun(20, "alloc::alloc::handle_alloc_error", [ins(20, "jmp", 30)])
        panic = fun(30, "core::panicking::panic", [ins(30, "ud2")])
        fs = [caller, alloc, panic]
        build_graph(fs)
        self.assertEqual(reverse_reachable({30}, fs), {10, 20, 30})
        self.assertEqual(reverse_reachable({30}, fs, {20}), {30})

    def test_nonentry_target_does_not_prove_sink_wrapper(self):
        a = fun(10, "a", [ins(10, "jmp", 21)])
        b = fun(20, "b", [ins(20, "nop"), ins(21, "ud2")])
        owner = build_graph([a, b])
        self.assertEqual(a.edges, {20})
        self.assertFalse(must_hit_sink(a, {20}, owner))

    def test_sink_match_ignores_panic_in_generic_type(self):
        self.assertIsNone(named_sink("core::ptr::drop_in_place::<core::panic::PanicInfo>"))
        self.assertIsNone(named_sink("core::slice::sort::<failure::Thing>"))
        self.assertEqual(named_sink("core::slice::copy_from_slice_impl::len_mismatch_fail"), "slice_index")
        self.assertEqual(named_sink("core::panicking::panic_const::panic_const_add_overflow"), "arith")

    def test_nested_result_error_type(self):
        self.assertEqual(error_type("core::result::unwrap_failed::<Vec<Result<(), E>>> (.llvm.3)"), "Vec<Result<(), E>>")
        self.assertIsNone(error_type("core::result::unwrap_failed::unwrap_failed_inner"))

    def test_manifest_source_mapping_and_symbol_scope(self):
        crates = Crates(ROOT)
        self.assertEqual(crates.source(str(ROOT / "kernel/core/src/fs/mod.rs"))[:2], ("aster-core", "aster-core"))
        self.assertEqual(crates.source("/root/.cargo/registry/src/index-abc/some-crate-1.2.3/src/lib.rs")[:2], ("some-crate", "third-party"))
        self.assertEqual(crates.source("/rustc/abc/library/core/src/option.rs")[:2], ("core", "core"))
        self.assertEqual(crates.symbol("core::ptr::drop_in_place::<aster_core::Thing>"), "core")

    def test_conditional_cross_function_edge_is_not_panic_call_site(self):
        a = fun(10, "a", [ins(10, "jne", 20), ins(11, "retq")])
        b = fun(20, "core::panicking::panic", [ins(20, "ud2")])
        fs = [a, b]
        owner = build_graph(fs)
        identify_sinks(fs, owner)
        self.assertEqual(a.edges, {20})
        self.assertEqual(collect_sites(fs, Crates(ROOT)), [])


if __name__ == "__main__":
    unittest.main()
