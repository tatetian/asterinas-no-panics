#![no_std]
extern crate flux_core;
pub struct Infinite;
impl Iterator for Infinite {
    type Item = u8;
    fn next(&mut self) -> Option<u8> { Some(0) }
}
