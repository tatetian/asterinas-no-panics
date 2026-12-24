// SPDX-License-Identifier: MPL-2.0

use ostd::prelude::ktest;

use super::*;

#[ktest]
fn rb_basics() {
    let mut rb = RingBuffer::<i32>::new(4);
    rb.push(-100).unwrap();
    rb.push_slice(&[-1]).unwrap();
    assert_eq!(rb.len(), 2);

    let mut popped = [0i32; 2];
    rb.pop_slice(&mut popped).unwrap();
    assert_eq!(popped, [-100i32, -1]);
    assert!(rb.is_empty());

    rb.push_slice(&[i32::MAX, 1, -2, 100]).unwrap();
    assert!(rb.is_full());

    let popped = rb.pop();
    assert_eq!(popped, Some(i32::MAX));
    assert_eq!(rb.free_len(), 1);

    let mut popped = [0i32; 3];
    rb.pop_slice(&mut popped).unwrap();
    assert_eq!(popped, [1i32, -2, 100]);
    assert_eq!(rb.free_len(), 4);
}

#[ktest]
fn rb_write_read_one() {
    let rb = RingBuffer::<u8>::new(1);

    let (mut prod, mut cons) = rb.split();
    assert_eq!(prod.capacity(), 1);
    assert_eq!(cons.capacity(), 1);

    assert!(cons.pop().is_none());
    assert!(prod.push(1).is_some());
    assert!(prod.is_full());

    assert!(prod.push(2).is_none());
    assert!(prod.push_slice(&[2]).is_none());
    assert_eq!(cons.pop().unwrap(), 1u8);
    assert!(cons.is_empty());
}

#[ktest]
fn rb_write_read_all() {
    use ostd::mm::PAGE_SIZE;

    let rb = RingBuffer::<u8>::new(4 * PAGE_SIZE);
    assert_eq!(rb.capacity(), 4 * PAGE_SIZE);

    let (mut prod, mut cons) = rb.split();
    prod.push(u8::MIN).unwrap();
    assert_eq!(cons.pop().unwrap(), u8::MIN);

    prod.push_slice(&[u8::MAX]).unwrap();
    let mut popped = [0u8];
    cons.pop_slice(&mut popped).unwrap();
    assert_eq!(popped, [u8::MAX]);

    let step = 128;
    let mut input = alloc::vec![0u8; step];
    for i in (0..4 * PAGE_SIZE).step_by(step) {
        input.fill(i as _);
        prod.push_slice(&input).unwrap();
    }
    assert!(cons.is_full());

    let mut output = alloc::vec![0u8; step];
    for i in (0..4 * PAGE_SIZE).step_by(step) {
        cons.pop_slice(&mut output).unwrap();
        assert_eq!(output[0], i as u8);
        assert_eq!(output[step - 1], i as u8);
    }
    assert!(prod.is_empty());
}

#[ktest]
fn rb_zero_sized_items() {
    // A ring buffer of zero-sized items needs no memory, but it still counts items.
    let mut rb = RingBuffer::<()>::new(4);
    assert_eq!(rb.capacity(), 4);

    rb.push(()).unwrap();
    rb.push_slice(&[(), (), ()]).unwrap();
    assert!(rb.is_full());
    assert!(rb.push(()).is_none());

    assert_eq!(rb.pop(), Some(()));
    let mut popped = [(); 3];
    rb.pop_slice(&mut popped).unwrap();
    assert!(rb.is_empty());
    assert!(rb.pop().is_none());
}

#[ktest]
fn rb_wraps_around_the_end() {
    // Moves the head and the tail past the end of the buffer several times, with
    // slices that straddle the end.
    let mut rb = RingBuffer::<u16>::new(8);
    let mut next = 0u16;
    let mut expected = 0u16;
    for round in 0..64 {
        let nitems = 1 + round % 7;
        let mut items = [0u16; 7];
        for item in items[..nitems].iter_mut() {
            *item = next;
            next += 1;
        }
        rb.push_slice(&items[..nitems]).unwrap();
        assert_eq!(rb.len(), nitems);

        let mut popped = [0u16; 7];
        rb.pop_slice(&mut popped[..nitems]).unwrap();
        for item in &popped[..nitems] {
            assert_eq!(*item, expected);
            expected += 1;
        }
        assert!(rb.is_empty());
    }
}
