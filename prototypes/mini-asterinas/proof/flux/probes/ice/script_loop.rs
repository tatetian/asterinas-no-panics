#![no_std]
extern crate alloc;
#[cfg(flux)] extern crate stoic_core_specs;
#[cfg(flux)] extern crate stoic_ostd_specs;
use alloc::{vec,vec::Vec,string::{String,ToString}};
pub fn script(path:&str, mut args:Vec<String>, input:Vec<u8>, env:&[String]) -> Result<(String,Vec<u8>,Vec<String>),()> {
 let total=args.iter().chain(env.iter()).try_fold(0usize,|n,s|n.checked_add(s.len()+9)).ok_or(())?;
 if total>2097152 {return Err(());}
 let mut path=path.to_string();
 let mut bytes=Vec::new();
 for depth in 0..5 {
  bytes=input.clone();
  if !bytes.starts_with(b"#!") {break;}
  if depth==4 {return Err(());}
  let line=core::str::from_utf8(bytes.get(2..bytes.iter().position(|b|*b==b'\n').unwrap_or(bytes.len())).ok_or(())?).map_err(|_|())?.trim();
  let (interp,arg)=line.split_once(char::is_whitespace).unwrap_or((line,""));
  let mut new_args=vec![interp.to_string()];
  if !arg.trim().is_empty() {new_args.push(arg.trim().to_string());}
  new_args.push(path.clone());
  new_args.extend(args.into_iter().skip(1));
  args=new_args; path=interp.to_string();
 }
 Ok((path,bytes,args))
}
