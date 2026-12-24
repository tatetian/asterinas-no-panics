#!/usr/bin/env python3
from pathlib import Path
S=Path(__file__).resolve().parents[1]/'specs'
p=S/'stoic-core-specs/Cargo.toml';p.write_text(p.read_text().replace('[dependencies]', '[dependencies]\nalign_ext = { path = "/root/no-panic-tools/aster-exp4/ostd/libs/align_ext" }'))
p=S/'stoic-core-specs/src/lib.rs';p.write_text(p.read_text()+'#[cfg(flux)] mod align;\n')
s='''#![cfg_attr(flux, flux::defs {
 fn pow2(a: int) -> bool { a > 0 && bv_and(bv_int_to_bv64(a), bv_sub(bv_int_to_bv64(a), bv_int_to_bv64(1))) == bv_int_to_bv64(0) }
})]
use flux_attrs::*;
use align_ext::AlignExt;
'''
for typ in ['u8','u16','u32','u64','usize']:
 s+=f'''// T-cond. Source: ostd/libs/align_ext/src/lib.rs:51,57; assert power-of-two >=2, checked_add for up only (including release).
#[extern_spec]
impl AlignExt for {typ} {{
 #[no_panic_if(a >= 2 && pow2(a) && x + a - 1 <= {typ}::MAX)]
 #[sig(fn(x: {typ}, a: {typ}) -> {typ})]
 fn align_up(self, align: {typ}) -> {typ};
 #[no_panic_if(a >= 2 && pow2(a))]
 #[sig(fn(x: {typ}, a: {typ}) -> {typ})]
 fn align_down(self, align: {typ}) -> {typ};
}}
'''
(S/'stoic-core-specs/src/align.rs').write_text(s)
