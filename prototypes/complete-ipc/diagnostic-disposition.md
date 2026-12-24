# Starting diagnostic disposition

Matching uses definition owner and canonical diagnostic/callee; repeated records remain separate. This is not subtraction of compiler headline counts.

| Index | Original primary location | Owner | Status | Technique | Ledger IDs |
|---|---|---|---|---|---|
| 0 | `kernel/core/src/ipc/ipc_ids.rs:25` | `ipc::ipc_ids::IpcIds::<T>::new` | open | unresolved |  |
| 1 | `kernel/core/src/ipc/ipc_ids.rs:23` | `ipc::ipc_ids::IpcIds::<T>::new` | open | unresolved |  |
| 2 | `kernel/core/src/ipc/ipc_ids.rs:25` | `ipc::ipc_ids::IpcIds::<T>::new` | open | unresolved |  |
| 3 | `kernel/core/src/ipc/ipc_ids.rs:29` | `ipc::ipc_ids::IpcIds::<T>::new` | closed | declared OSTD contract | ostd::sync::SpinLock::new |
| 4 | `kernel/core/src/ipc/ipc_ns.rs:55` | `ipc::ipc_ns::IpcNamespace::get_init_singleton` | open | unresolved |  |
| 5 | `kernel/core/src/ipc/ipc_ns.rs:56` | `ipc::ipc_ns::IpcNamespace::get_init_singleton` | closed | declared GEN contract | alloc::sync::Arc::clone |
| 6 | `kernel/core/src/ipc/semaphore/system_v/sem.rs:106` | `ipc::semaphore::system_v::sem::PendingOp::blocker` | closed | proved queue index/set-length relation | core::iter::IntoIterator::into_iter<I: Iterator> |
| 7 | `kernel/core/src/ipc/semaphore/system_v/sem.rs:136` | `<ipc::semaphore::system_v::sem::PendingOp as core::fmt::Debug>::fmt` | closed | declared FMT contract | core::fmt::Formatter::debug_struct |
| 8 | `kernel/core/src/ipc/semaphore/system_v/sem.rs:136` | `<ipc::semaphore::system_v::sem::PendingOp as core::fmt::Debug>::fmt` | closed | declared FMT contract | core::fmt::DebugStruct::field |
| 9 | `kernel/core/src/ipc/semaphore/system_v/sem.rs:136` | `<ipc::semaphore::system_v::sem::PendingOp as core::fmt::Debug>::fmt` | closed | declared FMT contract | core::fmt::DebugStruct::field |
| 10 | `kernel/core/src/ipc/semaphore/system_v/sem.rs:136` | `<ipc::semaphore::system_v::sem::PendingOp as core::fmt::Debug>::fmt` | closed | declared FMT contract | core::fmt::DebugStruct::field |
| 11 | `kernel/core/src/ipc/semaphore/system_v/sem.rs:136` | `<ipc::semaphore::system_v::sem::PendingOp as core::fmt::Debug>::fmt` | closed | declared FMT contract | core::fmt::DebugStruct::finish |
| 12 | `kernel/core/src/ipc/semaphore/system_v/sem.rs:291` | `ipc::semaphore::system_v::sem::sem_op` | open | unresolved |  |
| 13 | `kernel/core/src/ipc/semaphore/system_v/sem.rs:276` | `ipc::semaphore::system_v::sem::sem_op` | open | unresolved |  |
| 14 | `kernel/core/src/ipc/semaphore/system_v/sem.rs:219` | `ipc::semaphore::system_v::sem::sem_op` | open | unresolved |  |
| 15 | `kernel/core/src/ipc/semaphore/system_v/sem.rs:244` | `ipc::semaphore::system_v::sem::sem_op` | closed | declared GEN contract | alloc::collections::LinkedList::push_back |
| 16 | `kernel/core/src/ipc/semaphore/system_v/sem.rs:225` | `ipc::semaphore::system_v::sem::sem_op` | closed | declared GEN contract | alloc::collections::linked_list::IntoIter::next |
| 17 | `kernel/core/src/ipc/semaphore/system_v/sem.rs:227` | `ipc::semaphore::system_v::sem::sem_op` | open | unresolved |  |
| 18 | `kernel/core/src/ipc/semaphore/system_v/sem.rs:246` | `ipc::semaphore::system_v::sem::sem_op` | closed | declared GEN contract | alloc::collections::LinkedList::push_back |
| 19 | `kernel/core/src/ipc/semaphore/system_v/sem.rs:238` | `ipc::semaphore::system_v::sem::sem_op` | closed | declared GEN contract | alloc::sync::Arc::clone |
| 20 | `kernel/core/src/ipc/semaphore/system_v/sem.rs:239` | `ipc::semaphore::system_v::sem::sem_op` | open | unresolved |  |
| 21 | `kernel/core/src/ipc/semaphore/system_v/sem.rs:388` | `ipc::semaphore::system_v::sem::update_pending_alter` | closed | declared LIB contract | alloc::collections::LinkedList::append |
| 22 | `kernel/core/src/ipc/semaphore/system_v/sem.rs:386` | `ipc::semaphore::system_v::sem::update_pending_alter` | closed | indexed cursor/library result contract | alloc::collections::linked_list::CursorMut::current, alloc::collections::linked_list::CursorMut::remove_current_as_list |
| 23 | `kernel/core/src/ipc/semaphore/system_v/sem.rs:387` | `ipc::semaphore::system_v::sem::update_pending_alter` | open | unresolved |  |
| 24 | `kernel/core/src/ipc/semaphore/system_v/sem.rs:394` | `ipc::semaphore::system_v::sem::update_pending_alter` | closed | declared LIB contract | alloc::collections::LinkedList::append |
| 25 | `kernel/core/src/ipc/semaphore/system_v/sem.rs:393` | `ipc::semaphore::system_v::sem::update_pending_alter` | closed | indexed cursor/library result contract | alloc::collections::linked_list::CursorMut::current, alloc::collections::linked_list::CursorMut::remove_current_as_list, alloc::collections::LinkedList::front |
| 26 | `kernel/core/src/ipc/semaphore/system_v/sem.rs:414` | `ipc::semaphore::system_v::sem::do_smart_wakeup_zero` | closed | proved queue index/set-length relation | core::iter::IntoIterator::into_iter<I: Iterator> |
| 27 | `kernel/core/src/ipc/semaphore/system_v/sem.rs:440` | `ipc::semaphore::system_v::sem::wake_const_ops` | closed | declared LIB contract | alloc::collections::LinkedList::append |
| 28 | `kernel/core/src/ipc/semaphore/system_v/sem.rs:440` | `ipc::semaphore::system_v::sem::wake_const_ops` | closed | indexed cursor/library result contract | alloc::collections::linked_list::CursorMut::current, alloc::collections::linked_list::CursorMut::remove_current_as_list |
| 29 | `kernel/core/src/ipc/semaphore/system_v/sem.rs:465` | `ipc::semaphore::system_v::sem::perform_atomic_semop` | closed | proved queue index/set-length relation | core::iter::IntoIterator::into_iter<I: Iterator> |
| 30 | `kernel/core/src/ipc/semaphore/system_v/sem_set.rs:140` | `ipc::semaphore::system_v::sem_set::SemaphoreSet::pending_zero_count` | closed | explicit loop and pattern matching |  |
| 31 | `kernel/core/src/ipc/semaphore/system_v/sem_set.rs:134` | `ipc::semaphore::system_v::sem_set::SemaphoreSet::pending_zero_count` | closed | declared CTX contract | ostd::sync::Mutex::lock |
| 32 | `kernel/core/src/ipc/semaphore/system_v/sem_set.rs:143` | `ipc::semaphore::system_v::sem_set::SemaphoreSet::pending_zero_count` | closed | explicit loop and pattern matching |  |
| 33 | `kernel/core/src/ipc/semaphore/system_v/sem_set.rs:138` | `ipc::semaphore::system_v::sem_set::SemaphoreSet::pending_zero_count` | closed | explicit loop and pattern matching |  |
| 34 | `kernel/core/src/ipc/semaphore/system_v/sem_set.rs:135` | `ipc::semaphore::system_v::sem_set::SemaphoreSet::pending_zero_count` | closed | explicit loop and pattern matching |  |
| 35 | `kernel/core/src/ipc/semaphore/system_v/sem_set.rs:156` | `ipc::semaphore::system_v::sem_set::SemaphoreSet::pending_decrease_count` | closed | explicit loop and pattern matching |  |
| 36 | `kernel/core/src/ipc/semaphore/system_v/sem_set.rs:159` | `ipc::semaphore::system_v::sem_set::SemaphoreSet::pending_decrease_count` | closed | explicit loop and pattern matching |  |
| 37 | `kernel/core/src/ipc/semaphore/system_v/sem_set.rs:155` | `ipc::semaphore::system_v::sem_set::SemaphoreSet::pending_decrease_count` | closed | declared CTX contract | ostd::sync::Mutex::lock |
| 38 | `kernel/core/src/ipc/semaphore/system_v/sem_set.rs:193` | `ipc::semaphore::system_v::sem_set::SemaphoreSet::setval` | open | unresolved |  |
| 39 | `kernel/core/src/ipc/semaphore/system_v/sem_set.rs:191` | `ipc::semaphore::system_v::sem_set::SemaphoreSet::setval` | closed | declared GEN contract | alloc::collections::linked_list::IntoIter::next |
| 40 | `kernel/core/src/ipc/semaphore/system_v/sem_set.rs:236` | `ipc::semaphore::system_v::sem_set::SemaphoreSet::inner` | closed | declared CTX contract | ostd::sync::Mutex::lock |
| 41 | `kernel/core/src/ipc/semaphore/system_v/sem_set.rs:254` | `ipc::semaphore::system_v::sem_set::SemaphoreSet::new` | closed | declared GEN contract | alloc::vec::Vec::push |
| 42 | `kernel/core/src/ipc/semaphore/system_v/sem_set.rs:252` | `ipc::semaphore::system_v::sem_set::SemaphoreSet::new` | closed | declared LIB contract | alloc::vec::Vec::with_capacity |
| 43 | `kernel/core/src/ipc/semaphore/system_v/sem_set.rs:253` | `ipc::semaphore::system_v::sem_set::SemaphoreSet::new` | closed | length-controlled loop |  |
| 44 | `kernel/core/src/ipc/semaphore/system_v/sem_set.rs:263` | `ipc::semaphore::system_v::sem_set::SemaphoreSet::new` | closed | declared GEN contract | alloc::vec::Vec::into_boxed_slice |
| 45 | `kernel/core/src/ipc/semaphore/system_v/sem_set.rs:308` | `<ipc::semaphore::system_v::sem_set::SemaphoreSet as core::ops::Drop>::drop` | closed | declared LIB contract | alloc::collections::linked_list::IterMut::next |
| 46 | `kernel/core/src/ipc/semaphore/system_v/sem_set.rs:299` | `<ipc::semaphore::system_v::sem_set::SemaphoreSet as core::ops::Drop>::drop` | closed | declared LIB contract | alloc::collections::linked_list::IterMut::next |
| 47 | `kernel/core/src/ipc/semaphore/system_v/sem_set.rs:302` | `<ipc::semaphore::system_v::sem_set::SemaphoreSet as core::ops::Drop>::drop` | open | unresolved |  |
| 48 | `kernel/core/src/ipc/semaphore/system_v/sem_set.rs:311` | `<ipc::semaphore::system_v::sem_set::SemaphoreSet as core::ops::Drop>::drop` | open | unresolved |  |
| 49 | `kernel/core/src/syscall/semctl.rs:50` | `syscall::semctl::sys_semctl` | open | unresolved |  |
| 50 | `kernel/core/src/syscall/semctl.rs:42` | `syscall::semctl::sys_semctl` | open | unresolved |  |
| 51 | `kernel/core/src/syscall/semctl.rs:42` | `syscall::semctl::sys_semctl` | open | unresolved |  |
| 52 | `kernel/core/src/syscall/semctl.rs:60` | `syscall::semctl::sys_semctl` | open | unresolved |  |
| 53 | `kernel/core/src/syscall/semctl.rs:25` | `syscall::semctl::sys_semctl` | open | unresolved |  |
| 54 | `kernel/core/src/syscall/semop.rs:40` | `syscall::semop::sys_semtimedop` | open | unresolved |  |
| 55 | `kernel/core/src/syscall/semop.rs:40` | `syscall::semop::sys_semtimedop` | open | unresolved |  |
| 56 | `kernel/core/src/syscall/semop.rs:73` | `syscall::semop::do_sys_semtimedop` | open | unresolved |  |
| 57 | `kernel/core/src/syscall/semop.rs:72` | `syscall::semop::do_sys_semtimedop` | closed | length-controlled loop |  |
| 58 | `kernel/core/src/syscall/semop.rs:73` | `syscall::semop::do_sys_semtimedop` | closed | declared GEN contract | alloc::vec::Vec::push |
| 59 | `kernel/core/src/syscall/semop.rs:71` | `syscall::semop::do_sys_semtimedop` | closed | declared LIB contract | alloc::vec::Vec::with_capacity |
| 60 | `kernel/core/src/syscall/semop.rs:73` | `syscall::semop::do_sys_semtimedop` | open | unresolved |  |
| 61 | `kernel/core/src/ipc/ipc_ids.rs:40` | `ipc::ipc_ids::IpcIds::<T>::with` | closed | declared CTX contract | ostd::sync::RwMutex::read |
| 62 | `kernel/core/src/ipc/ipc_ids.rs:42` | `ipc::ipc_ids::IpcIds::<T>::with` | open | unresolved |  |
| 63 | `kernel/core/src/ipc/ipc_ids.rs:58` | `ipc::ipc_ids::IpcIds::<T>::remove` | closed | declared CTX contract | ostd::sync::RwMutex::write |
| 64 | `kernel/core/src/ipc/ipc_ids.rs:60` | `ipc::ipc_ids::IpcIds::<T>::remove` | open | unresolved |  |
| 65 | `kernel/core/src/ipc/ipc_ids.rs:64` | `ipc::ipc_ids::IpcIds::<T>::remove` | open | unresolved |  |
| 66 | `kernel/core/src/ipc/ipc_ids.rs:67` | `ipc::ipc_ids::IpcIds::<T>::remove` | open | unresolved |  |
| 67 | `kernel/core/src/ipc/ipc_ids.rs:65` | `ipc::ipc_ids::IpcIds::<T>::remove` | open | unresolved |  |
| 68 | `kernel/core/src/ipc/ipc_ids.rs:67` | `ipc::ipc_ids::IpcIds::<T>::remove` | open | unresolved |  |
| 69 | `kernel/core/src/ipc/ipc_ids.rs:79` | `ipc::ipc_ids::IpcIds::<T>::insert_auto` | closed | declared CTX contract | ostd::sync::RwMutex::write |
| 70 | `kernel/core/src/ipc/ipc_ids.rs:85` | `ipc::ipc_ids::IpcIds::<T>::insert_auto` | open | unresolved |  |
| 71 | `kernel/core/src/ipc/ipc_ids.rs:93` | `ipc::ipc_ids::IpcIds::<T>::insert_auto` | open | unresolved |  |
| 72 | `kernel/core/src/ipc/ipc_ids.rs:90` | `ipc::ipc_ids::IpcIds::<T>::insert_auto` | open | unresolved |  |
| 73 | `kernel/core/src/ipc/ipc_ids.rs:81` | `ipc::ipc_ids::IpcIds::<T>::insert_auto` | open | unresolved |  |
| 74 | `kernel/core/src/ipc/ipc_ids.rs:81` | `ipc::ipc_ids::IpcIds::<T>::insert_auto` | open | unresolved |  |
| 75 | `kernel/core/src/ipc/ipc_ids.rs:85` | `ipc::ipc_ids::IpcIds::<T>::insert_auto` | open | unresolved |  |
| 76 | `kernel/core/src/ipc/ipc_ids.rs:97` | `ipc::ipc_ids::IpcIds::<T>::insert_auto` | open | unresolved |  |
| 77 | `kernel/core/src/ipc/ipc_ids.rs:93` | `ipc::ipc_ids::IpcIds::<T>::insert_auto` | open | unresolved |  |
| 78 | `kernel/core/src/ipc/ipc_ids.rs:123` | `ipc::ipc_ids::IpcIds::<T>::insert_at` | open | unresolved |  |
| 79 | `kernel/core/src/ipc/ipc_ids.rs:123` | `ipc::ipc_ids::IpcIds::<T>::insert_at` | open | unresolved |  |
| 80 | `kernel/core/src/ipc/ipc_ids.rs:111` | `ipc::ipc_ids::IpcIds::<T>::insert_at` | open | unresolved |  |
| 81 | `kernel/core/src/ipc/ipc_ids.rs:109` | `ipc::ipc_ids::IpcIds::<T>::insert_at` | closed | declared CTX contract | ostd::sync::RwMutex::write |
| 82 | `kernel/core/src/ipc/ipc_ids.rs:111` | `ipc::ipc_ids::IpcIds::<T>::insert_at` | open | unresolved |  |
| 83 | `kernel/core/src/ipc/ipc_ids.rs:127` | `ipc::ipc_ids::IpcIds::<T>::insert_at` | open | unresolved |  |
| 84 | `kernel/core/src/ipc/ipc_ids.rs:120` | `ipc::ipc_ids::IpcIds::<T>::insert_at` | open | unresolved |  |
| 85 | `kernel/core/src/ipc/ipc_ids.rs:133` | `<ipc::ipc_ids::IdNotExistError as core::fmt::Debug>::fmt` | closed | declared FMT contract | core::fmt::Formatter::write_str |
| 86 | `kernel/core/src/ipc/ipc_ns.rs:107` | `ipc::ipc_ns::IpcNamespace::with_sem_set` | open | unresolved |  |
| 87 | `kernel/core/src/ipc/ipc_ns.rs:106` | `ipc::ipc_ns::IpcNamespace::with_sem_set` | open | unresolved |  |
| 88 | `kernel/core/src/ipc/ipc_ns.rs:105` | `ipc::ipc_ns::IpcNamespace::with_sem_set` | open | unresolved |  |
| 89 | `kernel/core/src/ipc/semaphore/system_v/sem.rs:23` | `<ipc::semaphore::system_v::sem::SemBuf as core::fmt::Debug>::fmt` | open | unresolved |  |
| 90 | `kernel/core/src/ipc/semaphore/system_v/sem.rs:23` | `ipc::semaphore::system_v::sem::_::_::<impl ostd_pod::KnownLayout for ipc::semaphore::system_v::sem::SemBuf>::raw_from_ptr_len` | open | unresolved |  |
| 91 | `kernel/core/src/ipc/semaphore/system_v/sem.rs:23` | `ipc::semaphore::system_v::sem::_::_::<impl ostd_pod::KnownLayout for ipc::semaphore::system_v::sem::SemBuf>::raw_from_ptr_len` | open | unresolved |  |
| 92 | `kernel/core/src/ipc/semaphore/system_v/sem.rs:23` | `ipc::semaphore::system_v::sem::_::_::<impl ostd_pod::KnownLayout for ipc::semaphore::system_v::sem::SemBuf>::pointer_to_metadata` | open | unresolved |  |
| 93 | `kernel/core/src/ipc/semaphore/system_v/sem.rs:23` | `<ipc::semaphore::system_v::sem::_::_::__ZerocopyKnownLayoutMaybeUninit as ostd_pod::KnownLayout>::raw_from_ptr_len` | open | unresolved |  |
| 94 | `kernel/core/src/ipc/semaphore/system_v/sem.rs:23` | `<ipc::semaphore::system_v::sem::_::_::__ZerocopyKnownLayoutMaybeUninit as ostd_pod::KnownLayout>::raw_from_ptr_len` | open | unresolved |  |
| 95 | `kernel/core/src/ipc/semaphore/system_v/sem.rs:23` | `<ipc::semaphore::system_v::sem::_::_::__ZerocopyKnownLayoutMaybeUninit as ostd_pod::KnownLayout>::pointer_to_metadata` | open | unresolved |  |
| 96 | `kernel/core/src/ipc/semaphore/system_v/sem.rs:31` | `<ipc::semaphore::system_v::sem::Status as core::fmt::Debug>::fmt` | open | unresolved |  |
| 97 | `kernel/core/src/ipc/semaphore/system_v/sem.rs:31` | `<ipc::semaphore::system_v::sem::Status as core::cmp::PartialEq>::eq` | open | unresolved |  |
| 98 | `kernel/core/src/ipc/semaphore/system_v/sem.rs:48` | `ipc::semaphore::system_v::sem::AtomicStatus::new` | open | unresolved |  |
| 99 | `kernel/core/src/ipc/semaphore/system_v/sem.rs:48` | `ipc::semaphore::system_v::sem::AtomicStatus::load` | open | unresolved |  |
| 100 | `kernel/core/src/ipc/semaphore/system_v/sem.rs:48` | `ipc::semaphore::system_v::sem::AtomicStatus::load` | open | unresolved |  |
| 101 | `kernel/core/src/ipc/semaphore/system_v/sem.rs:48` | `ipc::semaphore::system_v::sem::AtomicStatus::load` | open | unresolved |  |
| 102 | `kernel/core/src/ipc/semaphore/system_v/sem.rs:48` | `ipc::semaphore::system_v::sem::AtomicStatus::store` | open | unresolved |  |
| 103 | `kernel/core/src/ipc/semaphore/system_v/sem.rs:48` | `ipc::semaphore::system_v::sem::AtomicStatus::store` | open | unresolved |  |
| 104 | `kernel/core/src/ipc/semaphore/system_v/sem.rs:48` | `ipc::semaphore::system_v::sem::AtomicStatus::store` | open | unresolved |  |
| 105 | `kernel/core/src/ipc/semaphore/system_v/sem.rs:48` | `ipc::semaphore::system_v::sem::AtomicStatus::swap` | open | unresolved |  |
| 106 | `kernel/core/src/ipc/semaphore/system_v/sem.rs:48` | `ipc::semaphore::system_v::sem::AtomicStatus::swap` | open | unresolved |  |
| 107 | `kernel/core/src/ipc/semaphore/system_v/sem.rs:48` | `ipc::semaphore::system_v::sem::AtomicStatus::swap` | open | unresolved |  |
| 108 | `kernel/core/src/ipc/semaphore/system_v/sem.rs:48` | `ipc::semaphore::system_v::sem::AtomicStatus::compare_exchange` | open | unresolved |  |
| 109 | `kernel/core/src/ipc/semaphore/system_v/sem.rs:48` | `ipc::semaphore::system_v::sem::AtomicStatus::compare_exchange` | open | unresolved |  |
| 110 | `kernel/core/src/ipc/semaphore/system_v/sem.rs:48` | `ipc::semaphore::system_v::sem::AtomicStatus::compare_exchange` | open | unresolved |  |
| 111 | `kernel/core/src/ipc/semaphore/system_v/sem.rs:48` | `ipc::semaphore::system_v::sem::AtomicStatus::update` | open | unresolved |  |
| 112 | `kernel/core/src/ipc/semaphore/system_v/sem.rs:48` | `ipc::semaphore::system_v::sem::AtomicStatus::update` | open | unresolved |  |
| 113 | `kernel/core/src/ipc/semaphore/system_v/sem.rs:48` | `ipc::semaphore::system_v::sem::AtomicStatus::update` | open | unresolved |  |
| 114 | `kernel/core/src/ipc/semaphore/system_v/sem.rs:48` | `ipc::semaphore::system_v::sem::AtomicStatus::try_update` | open | unresolved |  |
| 115 | `kernel/core/src/ipc/semaphore/system_v/sem.rs:48` | `ipc::semaphore::system_v::sem::AtomicStatus::try_update` | open | unresolved |  |
| 116 | `kernel/core/src/ipc/semaphore/system_v/sem.rs:48` | `ipc::semaphore::system_v::sem::AtomicStatus::try_update` | open | unresolved |  |
| 117 | `kernel/core/src/ipc/semaphore/system_v/sem.rs:48` | `ipc::semaphore::system_v::sem::AtomicStatus::try_update` | open | unresolved |  |
| 118 | `kernel/core/src/ipc/semaphore/system_v/sem.rs:60` | `<ipc::semaphore::system_v::sem::PendingBlocker as core::fmt::Debug>::fmt` | closed | declared FMT contract | core::fmt::Formatter::write_str |
| 119 | `kernel/core/src/ipc/semaphore/system_v/sem.rs:60` | `<ipc::semaphore::system_v::sem::PendingBlocker as core::fmt::Debug>::fmt` | open | unresolved |  |
| 120 | `kernel/core/src/ipc/semaphore/system_v/sem.rs:60` | `<ipc::semaphore::system_v::sem::PendingBlocker as core::cmp::PartialEq>::eq` | open | unresolved |  |
| 121 | `kernel/core/src/ipc/semaphore/system_v/sem.rs:144` | `<ipc::semaphore::system_v::sem::Semaphore as core::fmt::Debug>::fmt` | open | unresolved |  |
| 122 | `kernel/core/src/ipc/semaphore/system_v/sem_set.rs:34` | `<ipc::semaphore::system_v::sem_set::SemaphoreSet as core::fmt::Debug>::fmt` | open | unresolved |  |
| 123 | `kernel/core/src/ipc/semaphore/system_v/sem_set.rs:54` | `<ipc::semaphore::system_v::sem_set::IpcPerm as core::fmt::Debug>::fmt` | open | unresolved |  |
| 124 | `kernel/core/src/ipc/semaphore/system_v/sem_set.rs:54` | `ipc::semaphore::system_v::sem_set::_::_::<impl ostd_pod::KnownLayout for ipc::semaphore::system_v::sem_set::IpcPerm>::raw_from_ptr_len` | open | unresolved |  |
| 125 | `kernel/core/src/ipc/semaphore/system_v/sem_set.rs:54` | `ipc::semaphore::system_v::sem_set::_::_::<impl ostd_pod::KnownLayout for ipc::semaphore::system_v::sem_set::IpcPerm>::raw_from_ptr_len` | open | unresolved |  |
| 126 | `kernel/core/src/ipc/semaphore/system_v/sem_set.rs:54` | `ipc::semaphore::system_v::sem_set::_::_::<impl ostd_pod::KnownLayout for ipc::semaphore::system_v::sem_set::IpcPerm>::pointer_to_metadata` | open | unresolved |  |
| 127 | `kernel/core/src/ipc/semaphore/system_v/sem_set.rs:54` | `<ipc::semaphore::system_v::sem_set::_::_::__ZerocopyKnownLayoutMaybeUninit as ostd_pod::KnownLayout>::raw_from_ptr_len` | open | unresolved |  |
| 128 | `kernel/core/src/ipc/semaphore/system_v/sem_set.rs:54` | `<ipc::semaphore::system_v::sem_set::_::_::__ZerocopyKnownLayoutMaybeUninit as ostd_pod::KnownLayout>::raw_from_ptr_len` | open | unresolved |  |
| 129 | `kernel/core/src/ipc/semaphore/system_v/sem_set.rs:54` | `<ipc::semaphore::system_v::sem_set::_::_::__ZerocopyKnownLayoutMaybeUninit as ostd_pod::KnownLayout>::pointer_to_metadata` | open | unresolved |  |
| 130 | `kernel/core/src/ipc/semaphore/system_v/sem_set.rs:75` | `<ipc::semaphore::system_v::sem_set::SemidDs as core::fmt::Debug>::fmt` | open | unresolved |  |
| 131 | `kernel/core/src/ipc/semaphore/system_v/sem_set.rs:75` | `ipc::semaphore::system_v::sem_set::_::_::<impl ostd_pod::KnownLayout for ipc::semaphore::system_v::sem_set::SemidDs>::raw_from_ptr_len` | open | unresolved |  |
| 132 | `kernel/core/src/ipc/semaphore/system_v/sem_set.rs:75` | `ipc::semaphore::system_v::sem_set::_::_::<impl ostd_pod::KnownLayout for ipc::semaphore::system_v::sem_set::SemidDs>::raw_from_ptr_len` | open | unresolved |  |
| 133 | `kernel/core/src/ipc/semaphore/system_v/sem_set.rs:75` | `ipc::semaphore::system_v::sem_set::_::_::<impl ostd_pod::KnownLayout for ipc::semaphore::system_v::sem_set::SemidDs>::pointer_to_metadata` | open | unresolved |  |
| 134 | `kernel/core/src/ipc/semaphore/system_v/sem_set.rs:75` | `<ipc::semaphore::system_v::sem_set::_::_::__ZerocopyKnownLayoutMaybeUninit as ostd_pod::KnownLayout>::raw_from_ptr_len` | open | unresolved |  |
| 135 | `kernel/core/src/ipc/semaphore/system_v/sem_set.rs:75` | `<ipc::semaphore::system_v::sem_set::_::_::__ZerocopyKnownLayoutMaybeUninit as ostd_pod::KnownLayout>::raw_from_ptr_len` | open | unresolved |  |
| 136 | `kernel/core/src/ipc/semaphore/system_v/sem_set.rs:75` | `<ipc::semaphore::system_v::sem_set::_::_::__ZerocopyKnownLayoutMaybeUninit as ostd_pod::KnownLayout>::pointer_to_metadata` | open | unresolved |  |
| 137 | `kernel/core/src/ipc/semaphore/system_v/sem_set.rs:100` | `<ipc::semaphore::system_v::sem_set::SemSetInner as core::fmt::Debug>::fmt` | open | unresolved |  |
| 138 | `kernel/core/src/ipc/semaphore/system_v/mod.rs:11` | `<ipc::semaphore::system_v::PermissionMode as core::fmt::Debug>::fmt` | open | unresolved |  |
| 139 | `kernel/core/src/ipc/mod.rs:27` | `<ipc::IpcFlags as core::fmt::Debug>::fmt` | open | unresolved |  |
| 140 | `kernel/core/src/ipc/mod.rs:43` | `<ipc::IpcControlCmd as core::fmt::Debug>::fmt` | open | unresolved |  |
| 141 | `kernel/core/src/ipc/mod.rs:58` | `<ipc::IpcPermission as core::fmt::Debug>::fmt` | open | unresolved |  |
| 142 | `ostd/src/log/macros.rs:119` | `ipc::ipc_ns::IpcNamespace::validate_sem_set` | closed | declared FMT contract | ostd::log::__write_log_record |
| 143 | `ostd/src/log/macros.rs:119` | `ipc::semaphore::system_v::sem::sem_op` | closed | declared FMT contract | ostd::log::__write_log_record |
| 144 | `ostd/src/log/macros.rs:119` | `ipc::semaphore::system_v::sem::sem_op` | closed | declared FMT contract | ostd::log::__write_log_record |
| 145 | `ostd/src/log/macros.rs:119` | `syscall::semctl::sys_semctl` | closed | declared FMT contract | ostd::log::__write_log_record |
| 146 | `ostd/src/log/macros.rs:119` | `syscall::semget::sys_semget` | closed | declared FMT contract | ostd::log::__write_log_record |
| 147 | `ostd/src/log/macros.rs:119` | `syscall::semop::do_sys_semtimedop` | closed | declared FMT contract | ostd::log::__write_log_record |
| 148 | `/root/.rustup/toolchains/nightly-2026-11-23-x86_64-unknown-linux-gnu/lib/rustlib/src/rust/library/core/src/ptr/mod.rs:2859` | `` | open | unresolved |  |
| 149 | `/root/.rustup/toolchains/nightly-2026-11-23-x86_64-unknown-linux-gnu/lib/rustlib/src/rust/library/core/src/ptr/mod.rs:2859` | `` | open | unresolved |  |
| 150 | `/root/.rustup/toolchains/nightly-2026-11-23-x86_64-unknown-linux-gnu/lib/rustlib/src/rust/library/core/src/ptr/mod.rs:2859` | `` | open | unresolved |  |
| 151 | `/root/.rustup/toolchains/nightly-2026-11-23-x86_64-unknown-linux-gnu/lib/rustlib/src/rust/library/core/src/ptr/mod.rs:2859` | `` | open | unresolved |  |
| 152 | `/root/.rustup/toolchains/nightly-2026-11-23-x86_64-unknown-linux-gnu/lib/rustlib/src/rust/library/core/src/ptr/mod.rs:2859` | `` | open | unresolved |  |
| 153 | `/root/.rustup/toolchains/nightly-2026-11-23-x86_64-unknown-linux-gnu/lib/rustlib/src/rust/library/core/src/ptr/mod.rs:2859` | `` | open | unresolved |  |
| 154 | `/root/.rustup/toolchains/nightly-2026-11-23-x86_64-unknown-linux-gnu/lib/rustlib/src/rust/library/core/src/ptr/mod.rs:2859` | `` | open | unresolved |  |
| 155 | `/root/.rustup/toolchains/nightly-2026-11-23-x86_64-unknown-linux-gnu/lib/rustlib/src/rust/library/core/src/ptr/mod.rs:2859` | `` | open | unresolved |  |
| 156 | `/root/.rustup/toolchains/nightly-2026-11-23-x86_64-unknown-linux-gnu/lib/rustlib/src/rust/library/core/src/ptr/mod.rs:2859` | `` | open | unresolved |  |
| 157 | `/root/.rustup/toolchains/nightly-2026-11-23-x86_64-unknown-linux-gnu/lib/rustlib/src/rust/library/core/src/ptr/mod.rs:2859` | `` | open | unresolved |  |
| 158 | `/root/.rustup/toolchains/nightly-2026-11-23-x86_64-unknown-linux-gnu/lib/rustlib/src/rust/library/core/src/ptr/mod.rs:2859` | `` | open | unresolved |  |
| 159 | `/root/.rustup/toolchains/nightly-2026-11-23-x86_64-unknown-linux-gnu/lib/rustlib/src/rust/library/core/src/ptr/mod.rs:2859` | `` | open | unresolved |  |
| 160 | `/root/.rustup/toolchains/nightly-2026-11-23-x86_64-unknown-linux-gnu/lib/rustlib/src/rust/library/core/src/ptr/mod.rs:2859` | `` | open | unresolved |  |
| 161 | `/root/.rustup/toolchains/nightly-2026-11-23-x86_64-unknown-linux-gnu/lib/rustlib/src/rust/library/core/src/ptr/mod.rs:2859` | `` | open | unresolved |  |
| 162 | `/root/.rustup/toolchains/nightly-2026-11-23-x86_64-unknown-linux-gnu/lib/rustlib/src/rust/library/core/src/ptr/mod.rs:2859` | `` | open | unresolved |  |
| 163 | `/root/.rustup/toolchains/nightly-2026-11-23-x86_64-unknown-linux-gnu/lib/rustlib/src/rust/library/core/src/ptr/mod.rs:2859` | `` | open | unresolved |  |
| 164 | `/root/.rustup/toolchains/nightly-2026-11-23-x86_64-unknown-linux-gnu/lib/rustlib/src/rust/library/core/src/ptr/mod.rs:2859` | `` | open | unresolved |  |
| 165 | `/root/.rustup/toolchains/nightly-2026-11-23-x86_64-unknown-linux-gnu/lib/rustlib/src/rust/library/core/src/ptr/mod.rs:2859` | `` | open | unresolved |  |
| 166 | `/root/.rustup/toolchains/nightly-2026-11-23-x86_64-unknown-linux-gnu/lib/rustlib/src/rust/library/core/src/ptr/mod.rs:2859` | `` | open | unresolved |  |
| 167 | `/root/.rustup/toolchains/nightly-2026-11-23-x86_64-unknown-linux-gnu/lib/rustlib/src/rust/library/core/src/ptr/mod.rs:2859` | `` | open | unresolved |  |
| 168 | `/root/.rustup/toolchains/nightly-2026-11-23-x86_64-unknown-linux-gnu/lib/rustlib/src/rust/library/core/src/ptr/mod.rs:2859` | `` | open | unresolved |  |
| 169 | `/root/.rustup/toolchains/nightly-2026-11-23-x86_64-unknown-linux-gnu/lib/rustlib/src/rust/library/core/src/ptr/mod.rs:2859` | `` | open | unresolved |  |
| 170 | `/root/.rustup/toolchains/nightly-2026-11-23-x86_64-unknown-linux-gnu/lib/rustlib/src/rust/library/core/src/ptr/mod.rs:2859` | `` | open | unresolved |  |
| 171 | `/root/.rustup/toolchains/nightly-2026-11-23-x86_64-unknown-linux-gnu/lib/rustlib/src/rust/library/core/src/ptr/mod.rs:2859` | `` | open | unresolved |  |
| 172 | `/root/.rustup/toolchains/nightly-2026-11-23-x86_64-unknown-linux-gnu/lib/rustlib/src/rust/library/core/src/ptr/mod.rs:2859` | `` | open | unresolved |  |
| 173 | `/root/.rustup/toolchains/nightly-2026-11-23-x86_64-unknown-linux-gnu/lib/rustlib/src/rust/library/core/src/ptr/mod.rs:2859` | `` | open | unresolved |  |
| 174 | `/root/.rustup/toolchains/nightly-2026-11-23-x86_64-unknown-linux-gnu/lib/rustlib/src/rust/library/core/src/ptr/mod.rs:2859` | `` | open | unresolved |  |
| 175 | `/root/.rustup/toolchains/nightly-2026-11-23-x86_64-unknown-linux-gnu/lib/rustlib/src/rust/library/core/src/ptr/mod.rs:2859` | `` | open | unresolved |  |
| 176 | `/root/.rustup/toolchains/nightly-2026-11-23-x86_64-unknown-linux-gnu/lib/rustlib/src/rust/library/core/src/ptr/mod.rs:2859` | `` | open | unresolved |  |
| 177 | `/root/.rustup/toolchains/nightly-2026-11-23-x86_64-unknown-linux-gnu/lib/rustlib/src/rust/library/core/src/ptr/mod.rs:2859` | `` | open | unresolved |  |
| 178 | `/root/.rustup/toolchains/nightly-2026-11-23-x86_64-unknown-linux-gnu/lib/rustlib/src/rust/library/core/src/ptr/mod.rs:2859` | `` | open | unresolved |  |
| 179 | `/root/.rustup/toolchains/nightly-2026-11-23-x86_64-unknown-linux-gnu/lib/rustlib/src/rust/library/core/src/ptr/mod.rs:2859` | `` | open | unresolved |  |
| 180 | `/root/.rustup/toolchains/nightly-2026-11-23-x86_64-unknown-linux-gnu/lib/rustlib/src/rust/library/core/src/ptr/mod.rs:2859` | `` | open | unresolved |  |
| 181 | `/root/.rustup/toolchains/nightly-2026-11-23-x86_64-unknown-linux-gnu/lib/rustlib/src/rust/library/core/src/ptr/mod.rs:2859` | `` | open | unresolved |  |
| 182 | `/root/.rustup/toolchains/nightly-2026-11-23-x86_64-unknown-linux-gnu/lib/rustlib/src/rust/library/core/src/ptr/mod.rs:2859` | `` | open | unresolved |  |
| 183 | `/root/.rustup/toolchains/nightly-2026-11-23-x86_64-unknown-linux-gnu/lib/rustlib/src/rust/library/core/src/ptr/mod.rs:2859` | `` | open | unresolved |  |
| 184 | `/root/.rustup/toolchains/nightly-2026-11-23-x86_64-unknown-linux-gnu/lib/rustlib/src/rust/library/core/src/ptr/mod.rs:2859` | `` | open | unresolved |  |
| 185 | `/root/.rustup/toolchains/nightly-2026-11-23-x86_64-unknown-linux-gnu/lib/rustlib/src/rust/library/core/src/ptr/mod.rs:2859` | `` | open | unresolved |  |
| 186 | `/root/.rustup/toolchains/nightly-2026-11-23-x86_64-unknown-linux-gnu/lib/rustlib/src/rust/library/core/src/ptr/mod.rs:2859` | `` | open | unresolved |  |
| 187 | `/root/.rustup/toolchains/nightly-2026-11-23-x86_64-unknown-linux-gnu/lib/rustlib/src/rust/library/core/src/ptr/mod.rs:2859` | `` | open | unresolved |  |
| 188 | `/root/.rustup/toolchains/nightly-2026-11-23-x86_64-unknown-linux-gnu/lib/rustlib/src/rust/library/core/src/ptr/mod.rs:2859` | `` | open | unresolved |  |
| 189 | `flux-vendor/bitflags/src/internal.rs:20` | `<ipc::semaphore::system_v::_::InternalBitFlags as core::hash::Hash>::hash` | open | unresolved |  |
| 190 | `/root/.rustup/toolchains/nightly-2026-11-23-x86_64-unknown-linux-gnu/lib/rustlib/src/rust/library/core/src/macros/mod.rs:610` | `<ipc::semaphore::system_v::_::InternalBitFlags as core::fmt::Debug>::fmt` | closed | declared FMT contract | core::fmt::Formatter::write_fmt |
| 191 | `flux-vendor/bitflags/src/internal.rs:74` | `<ipc::semaphore::system_v::_::InternalBitFlags as core::fmt::Display>::fmt` | open | unresolved |  |
| 192 | `flux-vendor/bitflags/src/internal.rs:82` | `<ipc::semaphore::system_v::_::InternalBitFlags as core::str::FromStr>::from_str` | open | unresolved |  |
| 193 | `flux-vendor/bitflags/src/public.rs:171` | `ipc::semaphore::system_v::_::InternalBitFlags::all` | open | unresolved |  |
| 194 | `flux-vendor/bitflags/src/public.rs:171` | `ipc::semaphore::system_v::_::InternalBitFlags::all` | open | unresolved |  |
| 195 | `flux-vendor/bitflags/src/public.rs:224` | `ipc::semaphore::system_v::_::InternalBitFlags::from_name` | open | unresolved |  |
| 196 | `flux-vendor/bitflags/src/public.rs:365` | `<ipc::semaphore::system_v::_::InternalBitFlags as core::fmt::Binary>::fmt` | open | unresolved |  |
| 197 | `flux-vendor/bitflags/src/public.rs:376` | `<ipc::semaphore::system_v::_::InternalBitFlags as core::fmt::Octal>::fmt` | open | unresolved |  |
| 198 | `flux-vendor/bitflags/src/public.rs:387` | `<ipc::semaphore::system_v::_::InternalBitFlags as core::fmt::LowerHex>::fmt` | open | unresolved |  |
| 199 | `flux-vendor/bitflags/src/public.rs:398` | `<ipc::semaphore::system_v::_::InternalBitFlags as core::fmt::UpperHex>::fmt` | open | unresolved |  |
| 200 | `flux-vendor/bitflags/src/public.rs:506` | `<ipc::semaphore::system_v::_::InternalBitFlags as core::iter::Extend<ipc::semaphore::system_v::_::InternalBitFlags>>::extend` | open | unresolved |  |
| 201 | `flux-vendor/bitflags/src/public.rs:506` | `<ipc::semaphore::system_v::_::InternalBitFlags as core::iter::Extend<ipc::semaphore::system_v::_::InternalBitFlags>>::extend` | open | unresolved |  |
| 202 | `flux-vendor/bitflags/src/public.rs:316` | `ipc::semaphore::system_v::_::InternalBitFlags::iter` | open | unresolved |  |
| 203 | `flux-vendor/bitflags/src/public.rs:329` | `ipc::semaphore::system_v::_::InternalBitFlags::iter_names` | open | unresolved |  |
| 204 | `flux-vendor/bitflags/src/public.rs:506` | `ipc::semaphore::system_v::_::<impl core::iter::Extend<ipc::semaphore::system_v::PermissionMode> for ipc::semaphore::system_v::PermissionMode>::extend` | open | unresolved |  |
| 205 | `flux-vendor/bitflags/src/public.rs:506` | `ipc::semaphore::system_v::_::<impl core::iter::Extend<ipc::semaphore::system_v::PermissionMode> for ipc::semaphore::system_v::PermissionMode>::extend` | open | unresolved |  |
| 206 | `flux-vendor/bitflags/src/public.rs:316` | `ipc::semaphore::system_v::_::<impl ipc::semaphore::system_v::PermissionMode>::iter` | open | unresolved |  |
| 207 | `flux-vendor/bitflags/src/public.rs:329` | `ipc::semaphore::system_v::_::<impl ipc::semaphore::system_v::PermissionMode>::iter_names` | open | unresolved |  |
| 208 | `flux-vendor/bitflags/src/internal.rs:20` | `<ipc::_::InternalBitFlags as core::hash::Hash>::hash` | open | unresolved |  |
| 209 | `/root/.rustup/toolchains/nightly-2026-11-23-x86_64-unknown-linux-gnu/lib/rustlib/src/rust/library/core/src/macros/mod.rs:610` | `<ipc::_::InternalBitFlags as core::fmt::Debug>::fmt` | closed | declared FMT contract | core::fmt::Formatter::write_fmt |
| 210 | `flux-vendor/bitflags/src/internal.rs:74` | `<ipc::_::InternalBitFlags as core::fmt::Display>::fmt` | open | unresolved |  |
| 211 | `flux-vendor/bitflags/src/internal.rs:82` | `<ipc::_::InternalBitFlags as core::str::FromStr>::from_str` | open | unresolved |  |
| 212 | `flux-vendor/bitflags/src/public.rs:171` | `ipc::_::InternalBitFlags::all` | open | unresolved |  |
| 213 | `flux-vendor/bitflags/src/public.rs:171` | `ipc::_::InternalBitFlags::all` | open | unresolved |  |
| 214 | `flux-vendor/bitflags/src/public.rs:224` | `ipc::_::InternalBitFlags::from_name` | open | unresolved |  |
| 215 | `flux-vendor/bitflags/src/public.rs:365` | `<ipc::_::InternalBitFlags as core::fmt::Binary>::fmt` | open | unresolved |  |
| 216 | `flux-vendor/bitflags/src/public.rs:376` | `<ipc::_::InternalBitFlags as core::fmt::Octal>::fmt` | open | unresolved |  |
| 217 | `flux-vendor/bitflags/src/public.rs:387` | `<ipc::_::InternalBitFlags as core::fmt::LowerHex>::fmt` | open | unresolved |  |
| 218 | `flux-vendor/bitflags/src/public.rs:398` | `<ipc::_::InternalBitFlags as core::fmt::UpperHex>::fmt` | open | unresolved |  |
| 219 | `flux-vendor/bitflags/src/public.rs:506` | `<ipc::_::InternalBitFlags as core::iter::Extend<ipc::_::InternalBitFlags>>::extend` | open | unresolved |  |
| 220 | `flux-vendor/bitflags/src/public.rs:506` | `<ipc::_::InternalBitFlags as core::iter::Extend<ipc::_::InternalBitFlags>>::extend` | open | unresolved |  |
| 221 | `flux-vendor/bitflags/src/public.rs:316` | `ipc::_::InternalBitFlags::iter` | open | unresolved |  |
| 222 | `flux-vendor/bitflags/src/public.rs:329` | `ipc::_::InternalBitFlags::iter_names` | open | unresolved |  |
| 223 | `flux-vendor/bitflags/src/public.rs:506` | `ipc::_::<impl core::iter::Extend<ipc::IpcFlags> for ipc::IpcFlags>::extend` | open | unresolved |  |
| 224 | `flux-vendor/bitflags/src/public.rs:506` | `ipc::_::<impl core::iter::Extend<ipc::IpcFlags> for ipc::IpcFlags>::extend` | open | unresolved |  |
| 225 | `flux-vendor/bitflags/src/public.rs:316` | `ipc::_::<impl ipc::IpcFlags>::iter` | open | unresolved |  |
| 226 | `flux-vendor/bitflags/src/public.rs:329` | `ipc::_::<impl ipc::IpcFlags>::iter_names` | open | unresolved |  |
