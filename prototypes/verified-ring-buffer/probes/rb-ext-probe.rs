// Scratch copy of `kernel/core/src/util/ring_buffer.rs` with stand-ins for the two
// traits and the error type of aster-core, for fast iteration with the verifier.
#![no_std]
#![allow(dead_code)]

#[cfg(flux)]
extern crate flux_core;
#[cfg(flux)]
extern crate rb_specs;

use core::{num::Wrapping, ops::Range};

use ostd::mm::{Infallible, VmReader, VmWriter, io::util::HasVmReaderWriter};
use ring_buffer::{Consumer, Producer, RingBuffer, RingBufferRef};

pub struct Error;
type Result<T> = core::result::Result<T, Error>;

pub trait MultiRead {
    fn read(&mut self, writer: &mut VmWriter<'_, Infallible>) -> Result<usize>;
}

pub trait MultiWrite {
    fn write(&mut self, reader: &mut VmReader<'_, Infallible>) -> Result<usize>;
}

/// Extension methods for writing bytes to a [`Producer<u8, _>`].
pub(crate) trait ProducerU8Ext {
    /// Writes data from `reader` to the ring buffer.
    ///
    /// Returns the number of bytes written.
    fn write_fallible(&mut self, reader: &mut dyn MultiRead) -> Result<usize>;

    /// Writes up to `max_len` bytes from `reader` to the ring buffer.
    ///
    /// Returns the number of bytes written.
    fn write_fallible_with_max_len(
        &mut self,
        reader: &mut dyn MultiRead,
        max_len: usize,
    ) -> Result<usize>;
}

impl<R: RingBufferRef<u8>> ProducerU8Ext for Producer<u8, R> {
    fn write_fallible(&mut self, reader: &mut dyn MultiRead) -> Result<usize> {
        self.write_fallible_with_max_len(reader, usize::MAX)
    }

    fn write_fallible_with_max_len(
        &mut self,
        reader: &mut dyn MultiRead,
        max_len: usize,
    ) -> Result<usize> {
        // All quantities below are taken from one reference to the ring buffer,
        // so that they are known to describe the same buffer.
        let rb = self.ring_buffer();
        let capacity = rb.capacity();
        let free_len = rb.free_len().min(max_len);
        let offset = rb.offset_of(rb.tail());

        let write_len = if offset + free_len > capacity {
            // Write into two separate parts
            let mut write_len = 0;

            let mut writer = rb.segment().writer();
            writer.skip(offset).limit(capacity - offset);
            write_len += reader.read(&mut writer)?;

            let mut writer = rb.segment().writer();
            writer.limit(free_len - (capacity - offset));
            write_len += reader.read(&mut writer)?;

            write_len
        } else {
            let mut writer = rb.segment().writer();
            writer.skip(offset).limit(free_len);
            reader.read(&mut writer)?
        };

        self.commit_write(write_len);
        Ok(write_len)
    }
}

/// Extension methods for byte ring buffers.
pub(crate) trait RingBufferU8Ext {
    /// Picks data from an absolute ring-counter range into `writer` without consuming it.
    ///
    /// Returns the number of bytes copied.
    fn pick_fallible(
        &self,
        range: Range<Wrapping<usize>>,
        writer: &mut dyn MultiWrite,
    ) -> Result<usize>;
}

impl RingBufferU8Ext for RingBuffer<u8> {
    fn pick_fallible(
        &self,
        range: Range<Wrapping<usize>>,
        writer: &mut dyn MultiWrite,
    ) -> Result<usize> {
        let len = (range.end - range.start).0;
        let offset = self.offset_of(range.start);

        if offset + len > self.capacity() {
            // Read from two separate parts
            let mut read_len = 0;

            let mut reader = self.segment().reader();
            reader.skip(offset).limit(self.capacity() - offset);
            read_len += writer.write(&mut reader)?;

            let mut reader = self.segment().reader();
            reader.limit(len - (self.capacity() - offset));
            read_len += writer.write(&mut reader)?;

            Ok(read_len)
        } else {
            let mut reader = self.segment().reader();
            reader.skip(offset).limit(len);
            Ok(writer.write(&mut reader)?)
        }
    }
}

/// Extension methods for reading bytes from a [`Consumer<u8, _>`].
pub(crate) trait ConsumerU8Ext {
    /// Reads data from the ring buffer into `writer`.
    ///
    /// Returns the number of bytes read.
    fn read_fallible(&mut self, writer: &mut dyn MultiWrite) -> Result<usize>;

    /// Reads up to `max_len` bytes from the ring buffer into `writer`.
    ///
    /// Returns the number of bytes read.
    fn read_fallible_with_max_len(
        &mut self,
        writer: &mut dyn MultiWrite,
        max_len: usize,
    ) -> Result<usize>;
}

impl<R: RingBufferRef<u8>> ConsumerU8Ext for Consumer<u8, R> {
    fn read_fallible(&mut self, writer: &mut dyn MultiWrite) -> Result<usize> {
        self.read_fallible_with_max_len(writer, usize::MAX)
    }

    fn read_fallible_with_max_len(
        &mut self,
        writer: &mut dyn MultiWrite,
        max_len: usize,
    ) -> Result<usize> {
        let len = self.len().min(max_len);
        let head = self.head();
        let read_len = self
            .ring_buffer()
            .pick_fallible(head..head + Wrapping(len), writer)?;
        self.commit_read(read_len);
        Ok(read_len)
    }
}


// Probes: library functions without a contract whose bodies contain built-in checks.
pub fn probe_rem_euclid(n: i64, d: i64) -> i64 {
    n.rem_euclid(d)
}

pub fn probe_div_ceil_u32(n: u32, d: u32) -> u32 {
    n.div_ceil(d)
}

pub fn probe_local_division(n: u32, d: u32) -> u32 {
    n / d
}

// Probes: the item size stated by a caller of `RingBuffer::new`.
// `Event` has 24 bytes. The verifier computes that itself at the call to `new`.
#[repr(C)]
pub struct Event {
    a: u64,
    b: u64,
    c: u64,
}

// The right size: accepted.
#[cfg_attr(flux, flux::sig(fn(n: usize{ring_buffer::valid_capacity(n, 24)}) -> RingBuffer<Event>))]
pub fn probe_size_24(n: usize) -> RingBuffer<Event> {
    RingBuffer::new(n)
}

// A wrong size that still implies the bound for a power of two: accepted, correctly.
#[cfg_attr(flux, flux::sig(fn(n: usize{ring_buffer::valid_capacity(n, 23)}) -> RingBuffer<Event>))]
pub fn probe_size_23(n: usize) -> RingBuffer<Event> {
    RingBuffer::new(n)
}

// A wrong size that is too small to imply the bound: rejected.
#[cfg_attr(flux, flux::sig(fn(n: usize{ring_buffer::valid_capacity(n, 8)}) -> RingBuffer<Event>))]
pub fn probe_size_8(n: usize) -> RingBuffer<Event> {
    RingBuffer::new(n)
}

// No statement at all: rejected.
pub fn probe_size_none(n: usize) -> RingBuffer<Event> {
    RingBuffer::new(n)
}
