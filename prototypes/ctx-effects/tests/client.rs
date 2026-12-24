#![no_std]
extern crate ostd;
pub fn cross_crate() {ostd::sleeping();ostd::init();}
