// SPDX-License-Identifier: MPL-2.0

//! The defects of the unmodified crate that the verifier's diagnostics led to,
//! reproduced on the host against the model of OSTD. Each test passes if the
//! unmodified crate panics in the way described.

extern crate std;

use std::{
    panic::{AssertUnwindSafe, catch_unwind},
    string::String,
    vec,
};

use super::*;

fn panic_message(f: impl FnOnce()) -> Option<String> {
    let err = catch_unwind(AssertUnwindSafe(f)).err()?;
    Some(
        err.downcast_ref::<String>()
            .cloned()
            .or_else(|| err.downcast_ref::<&str>().map(|s| String::from(*s)))
            .unwrap_or_default(),
    )
}

/// A ring buffer of zero-sized items asks OSTD for zero frames, which OSTD refuses.
#[test]
fn original_panics_for_zero_sized_items() {
    let message = panic_message(|| {
        let _ = RingBuffer::<()>::new(4);
    })
    .expect("the unmodified crate should panic");
    assert!(message.contains("InvalidArgs"), "{message}");
}

/// A capacity whose size in bytes fits in a `usize` but not in an allocation reaches a
/// panic inside OSTD that neither OSTD nor the crate documents.
#[test]
fn original_panics_inside_ostd_for_a_large_capacity() {
    let message = panic_message(|| {
        let _ = RingBuffer::<u8>::new(1 << 63);
    })
    .expect("the unmodified crate should panic");
    assert!(message.contains("LayoutError"), "{message}");
}

/// Once `tail - head` exceeds the capacity, `free_len` wraps around and `push_slice`
/// accepts a slice that does not fit in the segment.
///
/// The state is reached here by storing to the counters. Through the public interface
/// it takes two threads that share a `&Producer` and call `commit_write`, which takes
/// `&self`: the first reads the free length, the second commits, the first commits.
#[test]
fn original_panics_in_push_slice_after_an_overcommit() {
    let message = panic_message(|| {
        let capacity = 4096;
        let (mut producer, _consumer) = RingBuffer::<u8>::new(capacity).split();
        producer.rb.tail.store(capacity + 1, Ordering::Release);
        let items = vec![0u8; 2 * capacity + 1];
        let _ = producer.push_slice(&items);
    })
    .expect("the unmodified crate should panic");
    assert!(message.contains("InvalidArgs"), "{message}");
}

/// The three methods that take a count from the caller panic by design.
#[test]
fn original_panics_on_a_count_that_is_too_large() {
    let (producer, mut consumer) = RingBuffer::<u8>::new(4).split();
    assert!(panic_message(|| producer.commit_write(5)).is_some());
    assert!(panic_message(|| consumer.commit_read(1)).is_some());
    assert!(panic_message(|| consumer.skip(1)).is_some());
}
