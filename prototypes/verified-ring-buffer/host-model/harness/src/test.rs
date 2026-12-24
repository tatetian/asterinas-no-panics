// SPDX-License-Identifier: MPL-2.0

//! Random tests of the ring buffer, run on the host against a model of OSTD.
//!
//! `nopanic_*` tests state what the proof states: no function panics, whatever the two
//! counters hold. They set the counters to arbitrary values between operations, which
//! no user of the crate can do, because the proof does not rely on the counters.
//!
//! `model_*` tests state something the proof does not: the ring buffer behaves like a
//! queue. They are here to show which defects the proof is blind to.

extern crate std;

use std::{collections::VecDeque, vec, vec::Vec};

use super::*;

/// xorshift64*.
struct Rng(u64);

impl Rng {
    fn next(&mut self) -> u64 {
        self.0 ^= self.0 >> 12;
        self.0 ^= self.0 << 25;
        self.0 ^= self.0 >> 27;
        self.0.wrapping_mul(0x2545_F491_4F6C_DD1D)
    }

    fn below(&mut self, n: usize) -> usize {
        (self.next() % n as u64) as usize
    }
}

trait Item: Pod + PartialEq + core::fmt::Debug {
    fn make(x: u64) -> Self;
}

impl Item for () {
    fn make(_: u64) -> Self {}
}

impl Item for u8 {
    fn make(x: u64) -> Self {
        x as u8
    }
}

impl Item for u16 {
    fn make(x: u64) -> Self {
        x as u16
    }
}

impl Item for u64 {
    fn make(x: u64) -> Self {
        x
    }
}

impl Item for [u8; 3] {
    fn make(x: u64) -> Self {
        [x as u8, (x >> 8) as u8, (x >> 16) as u8]
    }
}

/// The precondition of `RingBuffer::new`, as the verifier's `valid_capacity` states it.
fn valid_capacity(capacity: usize, item_size: usize) -> bool {
    capacity.is_power_of_two()
        && (capacity as u128) * (item_size as u128) <= 0x7FFF_FFFF_FFFF_F000
}

fn new_cases<T: Pod>() -> usize {
    let mut ncases = 0;
    for k in 0..64 {
        let capacity = 1usize << k;
        if valid_capacity(capacity, size_of::<T>()) {
            let rb = RingBuffer::<T>::new(capacity);
            if CHECK_SIGNATURES {
                assert_eq!(rb.capacity(), capacity);
                assert!(rb.segment().size() as u128 >= capacity as u128 * size_of::<T>() as u128);
            }
            ncases += 1;
        }
    }
    ncases
}

#[test]
fn nopanic_new() {
    let mut ncases = 0;
    ncases += new_cases::<()>();
    ncases += new_cases::<u8>();
    ncases += new_cases::<u16>();
    ncases += new_cases::<u64>();
    ncases += new_cases::<[u8; 3]>();
    ncases += new_cases::<[u8; 4095]>();
    ncases += new_cases::<[u8; 4096]>();
    ncases += new_cases::<[u8; 4097]>();
    ncases += new_cases::<[u8; 1 << 20]>();
    // With a capacity of 4096, the buffer is exactly `MAX_NBYTES` bytes.
    ncases += new_cases::<[u8; (1 << 51) - 1]>();
    // Every power of two is valid for zero-sized items.
    assert!(ncases > 64 + 62);
}

/// A value for a counter: boundary values and random ones.
fn counter(rng: &mut Rng) -> usize {
    match rng.below(7) {
        0 => 0,
        1 => usize::MAX,
        2 => usize::MAX - rng.below(64),
        3 => rng.below(200),
        4 => (1usize << 63) + rng.below(3),
        5 => (1usize << 63) - 1 - rng.below(3),
        _ => rng.next() as usize,
    }
}

fn scramble<T>(rb: &RingBuffer<T>, rng: &mut Rng) {
    rb.head.store(counter(rng), Ordering::Release);
    rb.tail.store(counter(rng), Ordering::Release);
}

/// A length for a slice or a commit: mostly small, sometimes far too large.
fn length(rng: &mut Rng, capacity: usize) -> usize {
    match rng.below(8) {
        0 => 0,
        1 => capacity,
        2 => capacity + 1,
        3 => 2 * capacity + 1,
        // Lengths between the capacity and twice the capacity: a `free_len()` or
        // `len()` that is too large by up to one capacity lets these through.
        4 => rng.below(2 * capacity + 2),
        _ => rng.below(capacity + 2),
    }
}

/// Whether the tests also check what the signatures promise (`len() <= capacity()` and
/// so on). With `--cfg panics_only` they do not, so that a failing `nopanic_*` test means
/// a panic raised by the crate or by the model of OSTD, and nothing else.
const CHECK_SIGNATURES: bool = cfg!(not(panics_only));

fn observe<T>(rb: &RingBuffer<T>, rng: &mut Rng) {
    let (len, free_len) = (rb.len(), rb.free_len());
    let _ = (rb.is_empty(), rb.is_full(), rb.head(), rb.tail());
    let offset = rb.offset_of(Wrapping(counter(rng)));
    let size = rb.segment().size();
    if CHECK_SIGNATURES {
        assert!(len <= rb.capacity());
        assert!(free_len <= rb.capacity());
        assert!(offset < rb.capacity());
        assert!(size >= rb.capacity() * size_of::<T>());
    }
}

fn nopanic_owned<T: Item>(capacity: usize, seed: u64, steps: usize) {
    let mut rng = Rng(seed);
    let mut rb = RingBuffer::<T>::new(capacity);
    for _ in 0..steps {
        match rng.below(8) {
            0 => {
                let _ = rb.push(T::make(rng.next()));
            }
            1 => {
                let items = vec![T::make(rng.next()); length(&mut rng, capacity)];
                let _ = rb.push_slice(&items);
            }
            2 => {
                let _ = rb.pop();
            }
            3 => {
                let mut items = vec![T::make(0); length(&mut rng, capacity)];
                let _ = rb.pop_slice(&mut items);
            }
            4 => observe(&rb, &mut rng),
            5 => {
                if rng.below(8) == 0 {
                    rb.clear();
                }
            }
            _ => scramble(&rb, &mut rng),
        }
    }
}

fn nopanic_split<T: Item>(capacity: usize, seed: u64, steps: usize) {
    let mut rng = Rng(seed);
    let (mut producer, mut consumer) = RingBuffer::<T>::new(capacity).split();
    for _ in 0..steps {
        match rng.below(12) {
            0 => {
                let _ = producer.push(T::make(rng.next()));
            }
            1 => {
                let items = vec![T::make(rng.next()); length(&mut rng, capacity)];
                let _ = producer.push_slice(&items);
            }
            2 => {
                let len = if rng.below(4) == 0 { counter(&mut rng) } else { length(&mut rng, capacity) };
                producer.commit_write(len);
            }
            3 => {
                let _ = consumer.pop();
            }
            4 => {
                let mut items = vec![T::make(0); length(&mut rng, capacity)];
                let _ = consumer.pop_slice(&mut items);
            }
            5 => {
                let count = if rng.below(4) == 0 { counter(&mut rng) } else { length(&mut rng, capacity) };
                consumer.skip(count);
            }
            6 => {
                let len = if rng.below(4) == 0 { counter(&mut rng) } else { length(&mut rng, capacity) };
                consumer.commit_read(len);
            }
            7 => {
                if rng.below(8) == 0 {
                    consumer.clear();
                }
            }
            8 => {
                observe(producer.ring_buffer(), &mut rng);
                observe(consumer.ring_buffer(), &mut rng);
                let (len, free_len) = (producer.len(), consumer.free_len());
                if CHECK_SIGNATURES {
                    assert!(len <= producer.capacity());
                    assert!(free_len <= consumer.capacity());
                }
                let _ = (producer.is_full(), consumer.is_empty(), producer.head(), consumer.tail());
                let _ = (producer.segment().size(), consumer.segment().size());
            }
            _ => scramble(producer.ring_buffer(), &mut rng),
        }
    }
}

const CAPACITIES: [usize; 6] = [1, 2, 4, 8, 64, 4096];
const STEPS: usize = 20_000;

fn for_all_configurations(f: impl Fn(usize, u64)) {
    for (i, capacity) in CAPACITIES.into_iter().enumerate() {
        for round in 0..4u64 {
            f(capacity, 0x9E37_79B9_7F4A_7C15 ^ ((i as u64) << 32) ^ (round + 1));
        }
    }
}

#[test]
fn nopanic_owned_operations() {
    for_all_configurations(|capacity, seed| {
        nopanic_owned::<()>(capacity, seed, STEPS);
        nopanic_owned::<u8>(capacity, seed, STEPS);
        nopanic_owned::<u16>(capacity, seed, STEPS);
        nopanic_owned::<u64>(capacity, seed, STEPS);
        nopanic_owned::<[u8; 3]>(capacity, seed, STEPS);
    });
}

#[test]
fn nopanic_split_operations() {
    for_all_configurations(|capacity, seed| {
        nopanic_split::<()>(capacity, seed, STEPS);
        nopanic_split::<u8>(capacity, seed, STEPS);
        nopanic_split::<u16>(capacity, seed, STEPS);
        nopanic_split::<u64>(capacity, seed, STEPS);
        nopanic_split::<[u8; 3]>(capacity, seed, STEPS);
    });
}

#[test]
fn nopanic_commit_read_of_bytes() {
    for_all_configurations(|capacity, seed| {
        let mut rng = Rng(seed);
        let mut rb = RingBuffer::<u8>::new(capacity);
        for _ in 0..STEPS {
            match rng.below(4) {
                0 => {
                    let _ = rb.push(rng.next() as u8);
                }
                1 => {
                    let len = if rng.below(4) == 0 { counter(&mut rng) } else { length(&mut rng, capacity) };
                    rb.commit_read(len);
                }
                2 => observe(&rb, &mut rng),
                _ => scramble(&rb, &mut rng),
            }
        }
    });
}

/// Compares the ring buffer with a queue. The counters start at `start`, so that runs
/// cross the point where they wrap around.
fn model_split<T: Item>(capacity: usize, seed: u64, steps: usize, start: usize) {
    let mut rng = Rng(seed);
    let rb = RingBuffer::<T>::new(capacity);
    rb.head.store(start, Ordering::Release);
    rb.tail.store(start, Ordering::Release);
    let (mut producer, mut consumer) = rb.split();
    let mut queue = VecDeque::<T>::new();

    for _ in 0..steps {
        match rng.below(7) {
            0 => {
                let item = T::make(rng.next());
                let pushed = producer.push(item);
                assert_eq!(pushed.is_some(), queue.len() < capacity);
                if pushed.is_some() {
                    queue.push_back(item);
                }
            }
            1 => {
                let items: Vec<T> = (0..length(&mut rng, capacity)).map(|_| T::make(rng.next())).collect();
                let pushed = producer.push_slice(&items);
                assert_eq!(pushed.is_some(), items.len() <= capacity - queue.len());
                if pushed.is_some() {
                    queue.extend(items);
                }
            }
            2 => {
                assert_eq!(consumer.pop(), queue.pop_front());
            }
            3 => {
                let mut items = vec![T::make(0); length(&mut rng, capacity)];
                let popped = consumer.pop_slice(&mut items);
                assert_eq!(popped.is_some(), items.len() <= queue.len());
                if popped.is_some() {
                    let expected: Vec<T> = queue.drain(..items.len()).collect();
                    assert_eq!(items, expected);
                }
            }
            4 => {
                let count = rng.below(queue.len() + 1);
                consumer.skip(count);
                queue.drain(..count);
            }
            5 => {
                if rng.below(16) == 0 {
                    consumer.clear();
                    queue.clear();
                }
            }
            _ => {}
        }
        assert_eq!(producer.len(), queue.len());
        assert_eq!(consumer.free_len(), capacity - queue.len());
        assert_eq!(consumer.is_empty(), queue.is_empty());
        assert_eq!(producer.is_full(), queue.len() == capacity);
    }
}

#[test]
fn model_queue_behaviour() {
    for_all_configurations(|capacity, seed| {
        for start in [0, usize::MAX - 5, usize::MAX / 2] {
            model_split::<()>(capacity, seed, STEPS / 4, start);
            model_split::<u8>(capacity, seed, STEPS / 4, start);
            model_split::<u16>(capacity, seed, STEPS / 4, start);
            model_split::<u64>(capacity, seed, STEPS / 4, start);
            model_split::<[u8; 3]>(capacity, seed, STEPS / 4, start);
        }
    });
}
