| Callee | Call sites | Audit |
|---|---:|---|
| `ostd::log::level::{impl#2}::is_enabled` | 1,658 | never panics |
| `core::option::{impl#0}::unwrap` | 1,045 | conditional |
| `ostd::log::logger::max_level` | 829 | never panics |
| `ostd::log::logger::{impl#0}::new` | 584 | never panics |
| `ostd::log::logger::__write_log_record` | 584 | needs study |
| `core::result::{impl#28}::from_residual` | 506 | needs study |
| `core::option::{impl#0}::expect` | 332 | conditional |
| `ostd::sync::mutex::{impl#6}::deref` | 273 | never panics |
| `alloc::rcs::arc::{impl#32}::clone` | 269 | never panics |
| `ostd::sync::mutex::{impl#1}::lock` | 267 | conditional |
| `ostd::sync::rwmutex::{impl#11}::deref` | 261 | never panics |
| `core::fmt::{impl#13}::debug_struct_field1_finish` | 258 | needs study |
| `core::result::{impl#0}::unwrap` | 253 | conditional |
| `ostd::sync::rwmutex::{impl#16}::deref_mut` | 249 | never panics |
| `ostd::sync::mutex::{impl#7}::deref_mut` | 246 | never panics |
| `core::ptr::non_null::{impl#3}::new_unchecked` | 241 | conditional |
| `ostd::sync::spin::{impl#2}::lock` | 211 | needs study |
| `core::iter::traits::iterator::Iterator::next` | 209 | indirect |
| `ostd::sync::spin::{impl#8}::deref_mut` | 198 | never panics |
| `core::iter::traits::collect::IntoIterator::into_iter` | 187 | indirect |
| `bitflags::iter::{impl#1}::__private_const_new` | 183 | never panics |
| `bitflags::iter::{impl#4}::__private_const_new` | 183 | never panics |
| `ostd::sync::rwlock::{impl#12}::deref` | 181 | never panics |
| `ostd::sync::spin::{impl#7}::deref` | 172 | never panics |
| `ostd::sync::rwmutex::{impl#1}::read` | 170 | conditional |
