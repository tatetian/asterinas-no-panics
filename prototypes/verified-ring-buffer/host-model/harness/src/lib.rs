// SPDX-License-Identifier: MPL-2.0

#![no_std]
// Definitions for the verifier.
//
// `valid_capacity` is the condition that callers of `RingBuffer::new` must establish:
// the capacity is a power of two, and the buffer of `capacity` items of `item_size`
// bytes fits in `RingBuffer::MAX_NBYTES` bytes.
//
// `MaskBound` is an axiom about bitwise AND, which the verifier treats as an unknown
// function: masking with a non-negative value yields a value between zero and the
// mask. The verifier assumes it in the one function that names it, `offset_of`, and
// does not check it.
#![cfg_attr(flux, flux::defs {
    fn valid_capacity(capacity: int, item_size: int) -> bool {
        rb_specs::core_specs::is_pow2(capacity) && capacity * item_size <= 0x7FFF_FFFF_FFFF_F000
    }

    local property MaskBound[&](x, y) {
        0 <= y => (0 <= [&](x, y) && [&](x, y) <= y)
    }
})]

extern crate alloc;
#[cfg(flux)]
extern crate flux_core;
#[cfg(flux)]
extern crate rb_specs;

use alloc::sync::Arc;
use core::{
    marker::PhantomData,
    num::Wrapping,
    sync::atomic::{AtomicUsize, Ordering},
};

use inherit_methods_macro::inherit_methods;
use ostd::mm::{FrameAllocOptions, PAGE_SIZE, Segment, VmIo, io::util::HasVmReaderWriter};
use ostd_pod::Pod;

/// A lock-free single-producer single-consumer (SPSC) FIFO ring buffer.
///
/// This ring buffer is backed by a [`Segment<()>`] and provides non-blocking
/// `push`/`pop` and `push_slice`/`pop_slice` operations for `T: Pod` items.
/// It is designed for concurrent use where one thread produces items and
/// another consumes them without requiring locks.
///
/// # Constraints
///
/// - The capacity must be a power of two.
/// - Items must implement the [`Pod`] trait for safe memory operations.
///
/// # Usage Patterns
///
/// For concurrent SPSC usage, call [`split`](Self::split) to obtain a
/// [`Producer`] and [`Consumer`] pair that can be safely used from
/// different threads. For single-threaded usage, the `push`/`pop` methods
/// can be called directly on a mutable reference.
///
/// # Example
///
/// ```ignore
/// use ring_buffer::RingBuffer;
///
/// let rb = RingBuffer::<u8>::new(16);
/// let (mut producer, mut consumer) = rb.split();
///
/// producer.push(42).unwrap();
/// assert_eq!(consumer.pop(), Some(42));
/// ```
#[cfg_attr(flux, flux::refined_by(cap: int))]
#[cfg_attr(flux, flux::invariant(cap > 0))]
pub struct RingBuffer<T> {
    // The segment has room for `capacity` items.
    #[cfg_attr(flux, flux::field(Segment<()>{n: cap * T::size_of() <= n}))]
    segment: Segment<()>,
    #[cfg_attr(flux, flux::field(usize[cap]))]
    capacity: usize,
    tail: AtomicUsize,
    head: AtomicUsize,
    phantom: PhantomData<T>,
}

/// The producer half of a [`RingBuffer`].
///
/// A `Producer` has exclusive rights to push items into the ring buffer.
/// It can be safely used from one thread while a [`Consumer`] operates
/// on the same ring buffer from another thread.
pub struct Producer<T, R: RingBufferRef<T>> {
    rb: R,
    phantom: PhantomData<T>,
}

/// The consumer half of a [`RingBuffer`].
///
/// A `Consumer` has exclusive rights to pop items from the ring buffer.
/// It can be safely used from one thread while a [`Producer`] operates
/// on the same ring buffer from another thread.
pub struct Consumer<T, R: RingBufferRef<T>> {
    rb: R,
    phantom: PhantomData<T>,
}

/// A reference to a [`RingBuffer`] that a [`Producer`] or a [`Consumer`] can be built on.
///
/// The trait is sealed. It is implemented for `Arc<RingBuffer<T>>` and
/// `&mut RingBuffer<T>`, the two kinds of reference that this crate hands out,
/// and for nothing else. A producer and a consumer therefore always reach the
/// same ring buffer through code that is known not to fail.
pub trait RingBufferRef<T>: sealed::Sealed {
    /// Returns the ring buffer.
    fn ring_buffer(&self) -> &RingBuffer<T>;
}

impl<T> RingBufferRef<T> for Arc<RingBuffer<T>> {
    fn ring_buffer(&self) -> &RingBuffer<T> {
        self
    }
}

impl<T> RingBufferRef<T> for &mut RingBuffer<T> {
    fn ring_buffer(&self) -> &RingBuffer<T> {
        self
    }
}

mod sealed {
    use alloc::sync::Arc;

    use super::RingBuffer;

    pub trait Sealed {}

    impl<T> Sealed for Arc<RingBuffer<T>> {}
    impl<T> Sealed for &mut RingBuffer<T> {}
}

/// A producer backed by an `Arc<RingBuffer<T>>`.
pub type RbProducer<T> = Producer<T, Arc<RingBuffer<T>>>;

/// A consumer backed by an `Arc<RingBuffer<T>>`.
pub type RbConsumer<T> = Consumer<T, Arc<RingBuffer<T>>>;

// The bound in `valid_capacity` is `MAX_NBYTES`, written as a literal.
const _: () = assert!(RingBuffer::<u8>::MAX_NBYTES == 0x7FFF_FFFF_FFFF_F000);

impl<T> RingBuffer<T> {
    /// The maximum size of the buffer in bytes.
    ///
    /// This is the largest multiple of the page size that an allocation may have.
    pub const MAX_NBYTES: usize = isize::MAX as usize - (PAGE_SIZE - 1);

    /// Creates a new ring buffer with the specified capacity.
    ///
    /// # Panics
    ///
    /// Panics if `capacity` is not a power of two, or if `capacity` items take more
    /// than [`Self::MAX_NBYTES`] bytes.
    #[cfg_attr(flux, flux::sig(
        fn(capacity: usize{valid_capacity(capacity, T::size_of())}) -> RingBuffer<T>[capacity]
    ))]
    pub fn new(capacity: usize) -> Self {
        assert!(
            capacity.is_power_of_two(),
            "capacity must be a power of two"
        );

        let nbytes = capacity.checked_mul(size_of::<T>()).unwrap();
        assert!(nbytes <= Self::MAX_NBYTES, "capacity is too large");
        // A segment has at least one frame, even if the items are zero-sized.
        let nframes = nbytes.div_ceil(PAGE_SIZE).max(1);
        let segment = FrameAllocOptions::new()
            .zeroed(false)
            .alloc_segment(nframes)
            .unwrap();

        Self {
            segment,
            capacity,
            tail: AtomicUsize::new(0),
            head: AtomicUsize::new(0),
            phantom: PhantomData,
        }
    }

    /// Splits the ring buffer into a producer and consumer pair.
    ///
    /// The returned [`RbProducer`] and [`RbConsumer`] share ownership of the
    /// underlying buffer via `Arc` and can be used concurrently from different threads.
    pub fn split(self) -> (RbProducer<T>, RbConsumer<T>) {
        let producer = Producer {
            rb: Arc::new(self),
            phantom: PhantomData,
        };
        let consumer = Consumer {
            rb: Arc::clone(&producer.rb),
            phantom: PhantomData,
        };
        (producer, consumer)
    }

    /// Returns the capacity of the ring buffer in number of items.
    #[cfg_attr(flux, flux::sig(fn(&RingBuffer<T>[@cap]) -> usize[cap]))]
    pub fn capacity(&self) -> usize {
        self.capacity
    }

    /// Returns a reference to the underlying memory segment.
    ///
    /// This is intended for advanced use cases that require direct memory access.
    /// The segment has room for at least [`capacity`](Self::capacity) items.
    #[cfg_attr(flux, flux::sig(
        fn(&RingBuffer<T>[@cap]) -> &Segment<()>{n: cap * T::size_of() <= n}
    ))]
    pub fn segment(&self) -> &Segment<()> {
        &self.segment
    }

    /// Returns the position in the buffer that a head or tail counter value refers to.
    ///
    /// The position is counted in items and is always less than the capacity.
    #[cfg_attr(flux, flux::properties(MaskBound))]
    #[cfg_attr(flux, flux::sig(
        fn(&RingBuffer<T>[@cap], counter: Wrapping<usize>) -> usize{v: v < cap}
    ))]
    pub fn offset_of(&self, counter: Wrapping<usize>) -> usize {
        counter.0 & (self.capacity - 1)
    }

    /// Returns `true` if the ring buffer contains no items.
    pub fn is_empty(&self) -> bool {
        self.len() == 0
    }

    /// Returns `true` if the ring buffer is at full capacity.
    pub fn is_full(&self) -> bool {
        self.free_len() == 0
    }

    /// Returns the number of items currently in the ring buffer.
    #[cfg_attr(flux, flux::sig(fn(&RingBuffer<T>[@cap]) -> usize{v: v <= cap}))]
    pub fn len(&self) -> usize {
        // Implementation notes: This subtraction only makes sense if either the head or the tail
        // is considered frozen; if both are volatile, the number of the items may become negative
        // due to race conditions. This is always true with a `RingBuffer` or a pair of
        // `RbProducer` and `RbConsumer`.
        //
        // An observer that is neither the producer nor the consumer may see a difference
        // that is out of range. Clamping it keeps every user of this method within the
        // buffer, whatever the two counters hold.
        (self.tail() - self.head()).0.min(self.capacity)
    }

    /// Returns the number of items that can be pushed before the buffer is full.
    #[cfg_attr(flux, flux::sig(fn(&RingBuffer<T>[@cap]) -> usize{v: v <= cap}))]
    pub fn free_len(&self) -> usize {
        self.capacity - self.len()
    }

    /// Returns the head counter value.
    ///
    /// This represents the cumulative number of items that have been read from
    /// the ring buffer since creation. The value wraps on overflow.
    pub fn head(&self) -> Wrapping<usize> {
        Wrapping(self.head.load(Ordering::Acquire))
    }

    /// Returns the tail counter value.
    ///
    /// This represents the cumulative number of items that have been written to
    /// the ring buffer since creation. The value wraps on overflow.
    pub fn tail(&self) -> Wrapping<usize> {
        Wrapping(self.tail.load(Ordering::Acquire))
    }

    /// Advances the tail by `len` items starting from `tail`.
    ///
    /// This is an internal method. External users should use the safe
    /// `commit_write` method on `Producer` instead.
    pub(crate) fn advance_tail(&self, mut tail: Wrapping<usize>, len: usize) {
        tail += len;
        self.tail.store(tail.0, Ordering::Release);
    }

    /// Advances the head by `len` items starting from `head`.
    ///
    /// This is an internal method. External users should use the safe
    /// `commit_read` method on `Consumer` instead.
    pub(crate) fn advance_head(&self, mut head: Wrapping<usize>, len: usize) {
        head += len;
        self.head.store(head.0, Ordering::Release);
    }

    /// Resets the head to the current tail, effectively draining the buffer.
    ///
    /// This is an internal method. External users should use `Consumer::clear` instead.
    pub(crate) fn reset_head(&self) {
        let new_head = self.tail();
        self.head.store(new_head.0, Ordering::Release);
    }

    /// Resets the ring buffer to an empty state.
    ///
    /// This method requires exclusive access (`&mut self`) and should only be
    /// called when no concurrent producers or consumers are operating on the buffer.
    pub fn clear(&mut self) {
        self.tail.store(0, Ordering::Release);
        self.head.store(0, Ordering::Release);
    }
}

impl RingBuffer<u8> {
    /// Commits a read operation by advancing the head pointer.
    ///
    /// This method is intended for advanced use cases where the caller reads
    /// data directly from the backing segment and needs to update the head.
    /// For normal use, prefer `Consumer::pop` or `Consumer::pop_slice`.
    ///
    /// If `len` exceeds the number of available items in the buffer,
    /// all available items are committed.
    /// Passing such a `len` is a bug in the caller, which debug builds report.
    pub fn commit_read(&mut self, len: usize) {
        let available = self.len();
        debug_assert!(len <= available, "commit_read: len exceeds available items");
        let head = self.head();
        self.advance_head(head, len.min(available));
    }
}

impl<T: Pod> RingBuffer<T> {
    /// Pushes a single item into the ring buffer.
    ///
    /// Returns `Some(())` on success, or `None` if the buffer is full.
    pub fn push(&mut self, item: T) -> Option<()> {
        let mut producer = Producer {
            rb: self,
            phantom: PhantomData,
        };
        producer.push(item)
    }

    /// Pushes all items from the slice into the ring buffer.
    ///
    /// Returns `Some(())` if all items were successfully pushed, or `None` if
    /// there is not enough free space to fit all items. This is an all-or-nothing
    /// operation; no items are pushed if the slice cannot fit entirely.
    pub fn push_slice(&mut self, items: &[T]) -> Option<()> {
        let mut producer = Producer {
            rb: self,
            phantom: PhantomData,
        };
        producer.push_slice(items)
    }

    /// Pops a single item from the ring buffer.
    ///
    /// Returns `Some(item)` on success, or `None` if the buffer is empty.
    pub fn pop(&mut self) -> Option<T> {
        let mut consumer = Consumer {
            rb: self,
            phantom: PhantomData,
        };
        consumer.pop()
    }

    /// Pops items from the ring buffer into the provided slice.
    ///
    /// Returns `Some(())` if all slots in the slice were filled, or `None` if
    /// there are not enough items available. This is an all-or-nothing operation;
    /// no items are popped if the slice cannot be filled entirely.
    pub fn pop_slice(&mut self, items: &mut [T]) -> Option<()> {
        let mut consumer = Consumer {
            rb: self,
            phantom: PhantomData,
        };
        consumer.pop_slice(items)
    }
}

impl<T: Pod, R: RingBufferRef<T>> Producer<T, R> {
    /// Pushes a single item into the ring buffer.
    ///
    /// Returns `Some(())` on success, or `None` if the buffer is full.
    pub fn push(&mut self, item: T) -> Option<()> {
        let rb = self.rb.ring_buffer();
        if rb.is_full() {
            return None;
        }

        let tail = rb.tail();
        let offset = rb.offset_of(tail);
        let byte_offset = offset * size_of::<T>();

        let mut writer = rb.segment.writer();
        writer.skip(byte_offset);
        writer.write_val(&item).unwrap();

        rb.advance_tail(tail, 1);
        Some(())
    }

    /// Pushes all items from the slice into the ring buffer.
    ///
    /// Returns `Some(())` if all items were successfully pushed, or `None` if
    /// there is not enough free space. This is an all-or-nothing operation;
    /// no items are pushed if the slice cannot fit entirely.
    pub fn push_slice(&mut self, items: &[T]) -> Option<()> {
        let rb = self.rb.ring_buffer();
        let nitems = items.len();
        if rb.free_len() < nitems {
            return None;
        }

        let tail = rb.tail();
        let offset = rb.offset_of(tail);
        let byte_offset = offset * size_of::<T>();

        if nitems > rb.capacity - offset {
            // Write into two separate parts due to wraparound.
            rb.segment
                .write_slice(byte_offset, &items[..rb.capacity - offset])
                .unwrap();
            rb.segment
                .write_slice(0, &items[rb.capacity - offset..])
                .unwrap();
        } else {
            rb.segment.write_slice(byte_offset, items).unwrap();
        }

        rb.advance_tail(tail, nitems);
        Some(())
    }
}

#[inherit_methods(from = "self.rb.ring_buffer()")]
impl<T, R: RingBufferRef<T>> Producer<T, R> {
    pub fn capacity(&self) -> usize;
    pub fn is_empty(&self) -> bool;
    pub fn is_full(&self) -> bool;
    pub fn len(&self) -> usize;
    pub fn free_len(&self) -> usize;
    pub fn head(&self) -> Wrapping<usize>;
    pub fn tail(&self) -> Wrapping<usize>;
    pub fn segment(&self) -> &Segment<()>;
}

impl<T, R: RingBufferRef<T>> Producer<T, R> {
    /// Returns the underlying ring buffer.
    pub fn ring_buffer(&self) -> &RingBuffer<T> {
        self.rb.ring_buffer()
    }

    /// Commits a write operation by advancing the tail pointer.
    ///
    /// This method is intended for advanced use cases where the caller writes
    /// data directly to the backing segment and needs to update the tail.
    /// For normal use, prefer `Producer::push` or `Producer::push_slice`.
    ///
    /// If `len` exceeds the available free space in the buffer,
    /// all free space is committed.
    /// Passing such a `len` is a bug in the caller, which debug builds report.
    pub fn commit_write(&mut self, len: usize) {
        let rb = self.rb.ring_buffer();
        let free_len = rb.free_len();
        debug_assert!(len <= free_len, "commit_write: len exceeds free space");
        let tail = rb.tail();
        rb.advance_tail(tail, len.min(free_len));
    }
}

impl<T: Pod, R: RingBufferRef<T>> Consumer<T, R> {
    /// Pops a single item from the ring buffer.
    ///
    /// Returns `Some(item)` on success, or `None` if the buffer is empty.
    pub fn pop(&mut self) -> Option<T> {
        let rb = self.rb.ring_buffer();
        if rb.is_empty() {
            return None;
        }

        let head = rb.head();
        let offset = rb.offset_of(head);
        let byte_offset = offset * size_of::<T>();

        let mut reader = rb.segment.reader();
        reader.skip(byte_offset);
        let item = reader.read_val::<T>().unwrap();

        rb.advance_head(head, 1);
        Some(item)
    }

    /// Pops items from the ring buffer into the provided slice.
    ///
    /// Returns `Some(())` if all slots in the slice were filled, or `None` if
    /// there are not enough items available. This is an all-or-nothing operation;
    /// no items are popped if the slice cannot be filled entirely.
    pub fn pop_slice(&mut self, items: &mut [T]) -> Option<()> {
        let rb = self.rb.ring_buffer();
        let nitems = items.len();
        if rb.len() < nitems {
            return None;
        }

        let head = rb.head();
        let offset = rb.offset_of(head);
        let byte_offset = offset * size_of::<T>();

        if nitems > rb.capacity - offset {
            // Read from two separate parts due to wraparound.
            rb.segment
                .read_slice(byte_offset, &mut items[..rb.capacity - offset])
                .unwrap();
            rb.segment
                .read_slice(0, &mut items[rb.capacity - offset..])
                .unwrap();
        } else {
            rb.segment.read_slice(byte_offset, items).unwrap();
        }

        rb.advance_head(head, nitems);
        Some(())
    }

    /// Discards `count` items from the ring buffer without reading them.
    ///
    /// If `count` exceeds the number of available items in the buffer,
    /// all available items are discarded.
    /// Passing such a `count` is a bug in the caller, which debug builds report.
    pub fn skip(&mut self, count: usize) {
        let rb = self.rb.ring_buffer();
        let len = rb.len();
        debug_assert!(len >= count, "skip: count exceeds available items");

        let head = rb.head();
        rb.advance_head(head, count.min(len));
    }

    /// Discards all items from the ring buffer.
    ///
    /// After this call, the buffer will be empty from the consumer's perspective.
    pub fn clear(&mut self) {
        self.rb.ring_buffer().reset_head();
    }
}

#[inherit_methods(from = "self.rb.ring_buffer()")]
impl<T, R: RingBufferRef<T>> Consumer<T, R> {
    pub fn capacity(&self) -> usize;
    pub fn is_empty(&self) -> bool;
    pub fn is_full(&self) -> bool;
    pub fn len(&self) -> usize;
    pub fn free_len(&self) -> usize;
    pub fn head(&self) -> Wrapping<usize>;
    pub fn tail(&self) -> Wrapping<usize>;
    pub fn segment(&self) -> &Segment<()>;
}

impl<T, R: RingBufferRef<T>> Consumer<T, R> {
    /// Returns the underlying ring buffer.
    pub fn ring_buffer(&self) -> &RingBuffer<T> {
        self.rb.ring_buffer()
    }

    /// Commits a read operation by advancing the head pointer.
    ///
    /// This method is intended for advanced use cases where the caller reads
    /// data directly from the backing segment and needs to update the head.
    /// For normal use, prefer `Consumer::pop` or `Consumer::pop_slice`.
    ///
    /// If `len` exceeds the number of available items in the buffer,
    /// all available items are committed.
    /// Passing such a `len` is a bug in the caller, which debug builds report.
    pub fn commit_read(&mut self, len: usize) {
        let rb = self.rb.ring_buffer();
        let available = rb.len();
        debug_assert!(len <= available, "commit_read: len exceeds available items");
        let head = rb.head();
        rb.advance_head(head, len.min(available));
    }
}

#[cfg(ktest)]
mod test;
