//! Host comparisons of source-derived contracts, never executing an OSTD kernel.
use std::{alloc::Layout, sync::{Arc,atomic::*}, panic::{catch_unwind,AssertUnwindSafe}};
fn random(s:&mut u64)->u64 { *s ^= *s<<13; *s ^= *s>>7; *s ^= *s<<17; *s }
macro_rules! unsigned {
 ($t:ty) => {{
  let mut seed=0x517cc1b727220a95u64;
  let edge:[u128;9]=[0,1,2,3,7,8,<$t>::MAX as u128/2,<$t>::MAX as u128-1,<$t>::MAX as u128];
  let mut pairs=Vec::new();
  for &a in &edge {for &b in &edge {pairs.push((a as $t,b as $t));}}
  for _ in 0..8192 {pairs.push((random(&mut seed) as $t,random(&mut seed) as $t));}
  for (a,b) in pairs {
   let (x,y)=(a as u128,b as u128);let max=<$t>::MAX as u128;
   assert_eq!(a.checked_add(b),if x+y<=max {Some((x+y) as $t)} else {None});
   assert_eq!(a.checked_sub(b),if x>=y {Some((x-y) as $t)} else {None});
   assert_eq!(a.checked_mul(b),if x*y<=max {Some((x*y) as $t)} else {None});
   assert_eq!(a.checked_div(b),if b!=0 {Some((x/y) as $t)} else {None});
   assert_eq!(a.saturating_add(b),(x+y).min(max) as $t);
   assert_eq!(a.saturating_sub(b),if x>=y {(x-y) as $t} else {0});
   assert_eq!(a.min(b),if a<b {a} else {b});assert_eq!(a.max(b),if a>b {a} else {b});
  }
 }};
}
fn integers() {
 unsigned!(usize); unsigned!(u64); unsigned!(u32);
 let mut seed=71;
 let edge=[i32::MIN,i32::MIN+1,-2,-1,0,1,2,i32::MAX-1,i32::MAX];
 let mut pairs=Vec::new();for &a in &edge {for &b in &edge {pairs.push((a,b));}}
 for _ in 0..8192 {pairs.push((random(&mut seed) as i32,random(&mut seed) as i32));}
 for (a,b) in pairs {
  let (x,y)=(a as i128,b as i128); let (lo,hi)=(i32::MIN as i128,i32::MAX as i128);
  let checked=|v:i128| if lo<=v && v<=hi {Some(v as i32)} else {None};
  assert_eq!(a.checked_add(b),checked(x+y));assert_eq!(a.checked_sub(b),checked(x-y));assert_eq!(a.checked_mul(b),checked(x*y));
  assert_eq!(a.saturating_add(b),(x+y).clamp(lo,hi) as i32);assert_eq!(a.saturating_sub(b),(x-y).clamp(lo,hi) as i32);
  assert_eq!(a.min(b),if a<b {a}else{b});assert_eq!(a.max(b),if a>b {a}else{b});
 }
 {
 let mut seed=71;
 let edge=[i64::MIN,i64::MIN+1,-2,-1,0,1,2,i64::MAX-1,i64::MAX];
 let mut pairs=Vec::new();for &a in &edge {for &b in &edge {pairs.push((a,b));}}
 for _ in 0..8192 {pairs.push((random(&mut seed) as i64,random(&mut seed) as i64));}
 for (a,b) in pairs {
  let (x,y)=(a as i128,b as i128); let (lo,hi)=(i64::MIN as i128,i64::MAX as i128);
  let checked=|v:i128| if lo<=v && v<=hi {Some(v as i64)} else {None};
  assert_eq!(a.checked_add(b),checked(x+y));assert_eq!(a.checked_sub(b),checked(x-y));assert_eq!(a.checked_mul(b),checked(x*y));
  assert_eq!(a.saturating_add(b),(x+y).clamp(lo,hi) as i64);assert_eq!(a.saturating_sub(b),(x-y).clamp(lo,hi) as i64);
  assert_eq!(a.min(b),if a<b {a}else{b});assert_eq!(a.max(b),if a>b {a}else{b});
 }
 }
 for n in [0,1,2,3,4,usize::MAX,1usize<<63] {assert!(!n.is_power_of_two() || n>0);}
 for a in [0u64,1,u64::MAX] {for b in [1u64,2,3,u64::MAX] {assert_eq!(&a / b,a/b);assert_eq!(&a % b,a%b);}}
 for a in [0u64,1,2,u64::MAX] { for b in [1u64,2,3,u64::MAX] {
  let (x,y)=(a as u128,b as u128);
  assert_eq!(a.div_ceil(b),((x+y-1)/y) as u64);
  assert_eq!(a.saturating_mul(b),(x*y).min(u64::MAX as u128) as u64);
 }}

}
fn arrays<const N:usize>() {
 for n in 0..=N+1 { let a=vec![0u8;n]; let r=<&[u8] as TryInto<[u8;N]>>::try_into(&a);assert_eq!(r.is_ok(),n==N); }
}
fn slices_and_vectors() {
 arrays::<0>();arrays::<1>();arrays::<2>();arrays::<4>();arrays::<64>();
 for n in 0..65 {
  let data:Vec<u8>=(0..n as u8).collect();let s=&data[..];
  assert_eq!(s.len(),n);assert_eq!(s.is_empty(),n==0);assert_eq!(s.first().is_some(),n>0);assert_eq!(s.last().is_some(),n>0);
  let mut it=s.iter();for left in (0..n).rev(){assert!(it.next().is_some());assert_eq!(it.as_slice().len(),left);}assert!(it.next().is_none());assert!(it.next().is_none());
  for a in 0..=n+1 {for b in 0..=n+1 {
   assert_eq!(s.get(a..b).map(|x|x.len()),if a<=b && b<=n {Some(b-a)}else{None});
   let mut copy=data.clone(); assert_eq!(copy.get_mut(a..b).map(|x|x.len()),if a<=b && b<=n {Some(b-a)}else{None});
   if a<=b && b<=n {
    assert_eq!(s[a..b].len(),b-a);assert_eq!(s[..b].len(),b);assert_eq!(s[a..].len(),n-a);
    let mut v=data.clone();assert_eq!(v[a..b].len(),b-a);assert_eq!((&mut v[a..b]).len(),b-a);
   } else { assert!(catch_unwind(||{let _=&s[a..b];}).is_err()); }
  }}
  for mid in 0..=n {let (a,b)=s.split_at(mid);assert_eq!((a.len(),b.len()),(mid,n-mid));let mut v=data.clone();let (a,b)=v.split_at_mut(mid);assert_eq!((a.len(),b.len()),(mid,n-mid));}
  assert!(catch_unwind(||s.split_at(n+1)).is_err());
  let mut bad=data.clone();assert!(catch_unwind(AssertUnwindSafe(||{let _=bad.split_at_mut(n+1);})).is_err());
  let mut copy=vec![0u8;n];copy.copy_from_slice(s);assert_eq!(copy,data);
  assert!(catch_unwind(AssertUnwindSafe(||copy.copy_from_slice(&vec![0;n+1]))).is_err());
  let mut v=Vec::with_capacity(n);assert_eq!(v.len(),0);assert!(v.is_empty());
  for k in 0..n {v.push(k);assert_eq!(v.len(),k+1);}v.truncate(n/2);assert_eq!(v.len(),n/2);
  let old=v.len();v.retain(|v|v%2==0);assert!(v.len()<=old);let old=v.len();v.retain_mut(|v|{*v+=1;*v%3!=0});assert!(v.len()<=old);
  while !v.is_empty(){let n=v.len();assert!(v.pop().is_some());assert_eq!(v.len(),n-1);}assert!(v.pop().is_none());
  assert_eq!(vec![0u8;n].len(),n);
 }
 // Allocation-sized boundaries are checked against the same standard Layout bound,
 // not by attempting exabyte allocations. Also exercise max-length zero-sized vectors.
 for n in [0,1,2,isize::MAX as usize,isize::MAX as usize+1,usize::MAX] {
  assert_eq!(Layout::array::<u8>(n).is_ok(),n as u128<=isize::MAX as u128);
  assert_eq!(Layout::array::<u64>(n).is_ok(),n as u128*8<=isize::MAX as u128);
  assert!(Layout::array::<()>(n).is_ok());
 }
 assert_eq!(Vec::<()>::with_capacity(usize::MAX).len(),0);assert_eq!(vec![();usize::MAX].len(),usize::MAX);
 let huge=vec![();usize::MAX];let mut e=huge.iter().enumerate();assert_eq!(e.next().map(|(i,_)|i),Some(0));
 assert_eq!(e.nth(usize::MAX-2).map(|(i,_)|i),Some(usize::MAX-1));assert!(e.next().is_none());assert!(e.next().is_none());
}
fn options_results() {
 for o in [None,Some(0u8),Some(255)] {
  let b=matches!(o,Some(_));assert_eq!(o.is_some(),b);assert_eq!(o.is_none(),!b);assert_eq!(o.as_ref().is_some(),b);
  let mut replaced=o;assert_eq!(replaced.replace(2),o);assert_eq!(replaced,Some(2));let mut a=o;assert_eq!(a.as_mut().is_some(),b);assert_eq!(a.take(),o);assert!(a.is_none());assert_eq!(a.replace(2),None);assert_eq!(a,Some(2));
  if b {assert_eq!(o.unwrap(),o.expect("some"));} else {assert!(catch_unwind(||o.unwrap()).is_err());assert!(catch_unwind(||o.expect("none")).is_err());}
  assert_eq!(o.unwrap_or(42),if b{o.unwrap()}else{42});assert_eq!(o.ok_or(3).is_ok(),b);
  let mut calls=0;assert_eq!(o.map(|x|{calls+=1;x}).is_some(),b);assert_eq!(calls,usize::from(b));
  for result in [None,Some(2)] {assert!(!o.and_then(|_|result).is_some() || b);assert!(!b || o.or_else(||result).is_some());}
  let mut calls=0;o.unwrap_or_else(||{calls+=1;2});assert_eq!(calls,usize::from(!b));
  let mut calls=0;assert_eq!(o.ok_or_else(||{calls+=1;2}).is_ok(),b);assert_eq!(calls,usize::from(!b));
  assert_eq!(o.map_or(42,|x|x),o.unwrap_or(42));
  let mut a=o;let v=a.get_or_insert_with(||3);assert_eq!(*v,o.unwrap_or(3));assert!(a.is_some());
 }
 for r in [Ok::<u8,u8>(2),Err(3)] {
  let b=matches!(r,Ok(_));assert_eq!(r.is_ok(),b);assert_eq!(r.is_err(),!b);assert_eq!(r.as_ref().is_ok(),b);let mut a=r;assert_eq!(a.as_mut().is_ok(),b);
  if b {assert_eq!(r.unwrap(),r.expect("ok"));}else{assert!(catch_unwind(||r.unwrap()).is_err());assert!(catch_unwind(||r.expect("err")).is_err());}
  assert_eq!(r.map_err(|x|x).is_ok(),b);for v in [Ok(1),Err(4)] {assert!(!r.and_then(|_|v).is_ok() || b);}
 }
}
macro_rules! atomic {
 ($t:ty,$v:expr) => {{
  let a=<$t>::new($v);for o in [Ordering::Relaxed,Ordering::Acquire,Ordering::SeqCst] {assert_eq!(a.load(o),$v);}
  for o in [Ordering::Release,Ordering::AcqRel] {assert!(catch_unwind(||a.load(o)).is_err());}
  for o in [Ordering::Relaxed,Ordering::Release,Ordering::SeqCst] {a.store($v,o);}
  for o in [Ordering::Acquire,Ordering::AcqRel] {assert!(catch_unwind(||a.store($v,o)).is_err());}
 }};
}
fn remaining() {
 for r in 0..=40u32 {for t in ["","+","-","0","1","zz","ff","0x1","ffffffffffffffffffffffff"] {let got=std::panic::catch_unwind(||usize::from_str_radix(t,r));assert_eq!(got.is_ok(),(2..=36).contains(&r));}}
 assert_eq!(usize::from_str_radix("1f",16),Ok(31));
 atomic!(AtomicBool,true);atomic!(AtomicU8,255);atomic!(AtomicU32,u32::MAX);atomic!(AtomicU64,u64::MAX);atomic!(AtomicUsize,usize::MAX);atomic!(AtomicI32,i32::MIN);
 for (a,b) in [(0usize,0usize),(0,1),(4,2),(usize::MAX-1,usize::MAX),(usize::MAX,usize::MAX)] {let mut r=a..b;let old=r.clone();let got=r.next();assert_eq!(got,if a<b{Some(a)}else{None});assert_eq!(r.start,if a<b{a+1}else{a});assert_eq!(r.end,old.end);}
 for (a,b) in [(i32::MIN,i32::MIN+1),(-2,2),(2,-2),(i32::MAX-1,i32::MAX)] {let mut r=a..b;assert_eq!(r.next(),if a<b{Some(a)}else{None});assert_eq!(r.start,if a<b{a+1}else{a});assert_eq!(r.end,b);}
 let items=[1u8,2,3];let mut it=items.iter();it.next();let mut moved=it.into_iter();assert_eq!(moved.as_slice().len(),2);assert_eq!(moved.next(),Some(&2));
 let mut v=4;assert_eq!(std::mem::replace(&mut v,5),4);assert_eq!(v,5);assert_eq!(std::mem::size_of::<u64>(),8);assert_eq!(std::mem::align_of::<u64>(),8);
 let original=String::from("boundary \u{1f4a9}");assert_eq!(original.clone(),original);
 let a=Arc::new(4);let b=a.clone();assert_eq!(*b,4);
 let mut map=std::collections::BTreeMap::new();for i in 0..100 {assert_eq!(map.insert(i,i+1),None);}for i in 0..100 {assert_eq!(map.get(&i),Some(&(i+1)));assert!(map.contains_key(&i));*map.get_mut(&i).unwrap()+=1;assert_eq!(map.remove(&i),Some(i+2));}
 for bytes in [b"abc".as_slice(),b"",b"\xff",b"\xf0\x9f\x92\xa9"] {let _=std::str::from_utf8(bytes);}
 for n in 0..65 {let a=vec![0u8;n];let mut e=a.iter().enumerate(); for i in 0..n {assert_eq!(e.next().map(|(i,_)|i),Some(i));} assert!(e.next().is_none());assert!(e.next().is_none());}
 // Generic conditions are substantive: user Clone/Drop code can panic.
 struct Bad;impl Clone for Bad{fn clone(&self)->Self{panic!("clone");}}
 assert!(catch_unwind(||vec![Bad;2]).is_err());
 struct DropBad;impl Drop for DropBad{fn drop(&mut self){panic!("drop");}}
 assert!(catch_unwind(||{let mut v=vec![DropBad];v.truncate(0);}).is_err());
 std::mem::forget(DropBad); // this must not invoke Drop
}
fn random_structures() {
 let mut seed=1847; let mut v=Vec::<u64>::new();
 for _ in 0..4096 {
  let a=random(&mut seed);let b=random(&mut seed);
  assert_eq!(a.saturating_mul(b),(a as u128*b as u128).min(u64::MAX as u128) as u64);
  if b>0 {assert_eq!(a.div_ceil(b),((a as u128+b as u128-1)/b as u128) as u64);assert_eq!(&a/b,a/b);assert_eq!(&a%b,a%b);}
  let o=if a&1==0 {Some(b)}else{None};assert_eq!(o.as_ref().is_some(),a&1==0);assert_eq!(o.map(|x|x).is_some(),a&1==0);
  let r:Result<_,u64>=o.ok_or(a);assert_eq!(r.is_ok(),a&1==0);if r.is_ok(){assert_eq!(r.unwrap(),b);}
  let n=v.len();match a%4 {0=>{v.push(b);assert_eq!(v.len(),n+1);},1=>{assert_eq!(v.pop().is_some(),n>0);assert_eq!(v.len(),n.saturating_sub(1));},2=>{let k=(b%32) as usize;v.truncate(k);assert_eq!(v.len(),n.min(k));},_=>{v.retain(|x|x&1==0);assert!(v.len()<=n);}}
  let bytes=a.to_ne_bytes();let i=(b%10) as usize;assert_eq!(bytes.get(i).is_some(),i<8);
  let mut bytes=bytes;assert_eq!(bytes.get_mut(i).is_some(),i<8);
 }
 for order in [Ordering::Relaxed,Ordering::Acquire,Ordering::Release,Ordering::AcqRel,Ordering::SeqCst] {
  let b=AtomicBool::new(false);assert!(!b.swap(true,order));
  let n=AtomicU64::new(u64::MAX);assert_eq!(n.fetch_add(1,order),u64::MAX);assert_eq!(n.load(Ordering::Relaxed),0);
  assert_eq!(n.fetch_max(u64::MAX,order),0);assert_eq!(n.load(Ordering::Relaxed),u64::MAX);
 }
 let b=Box::new(7);assert_eq!(*b,7);let mut u=Box::<u64>::new_uninit();u.write(9);assert_eq!(*unsafe{u.assume_init()},9);
 let a=Arc::new(8);let w=Arc::downgrade(&a);assert_eq!(w.strong_count(),1);drop(a);assert_eq!(w.strong_count(),0);
}
fn main(){btree_iterators();std::panic::set_hook(Box::new(|_|{}));integers();slices_and_vectors();options_results();remaining();random_structures();println!("all contract comparisons passed (boundary cases + 41,365 numeric pairs + 4,096 random structure transitions)");}

fn btree_iterators() {
 use std::collections::BTreeMap;
 for n in [0,1,2,11,12,13,127,1024] {
  let mut map=BTreeMap::new();
  for i in (0..n).rev() { map.insert(i, i*3); }
  let mut iter=map.iter(); let mut keys=map.keys(); let mut values=map.values();
  let (mut low,mut high)=(0,n);
  for turn in 0..n {
   let expected=if turn%2==0 { let k=low; low+=1; k } else { high-=1; high };
   let (pair,key,value)=if turn%2==0 {(iter.next(),keys.next(),values.next())} else {(iter.next_back(),keys.next_back(),values.next_back())};
   assert_eq!(pair,Some((&expected,&(expected*3)))); assert_eq!(key,Some(&expected)); assert_eq!(value,Some(&(expected*3)));
  }
  for _ in 0..3 { assert!(iter.next().is_none()); assert!(keys.next().is_none()); assert!(values.next().is_none()); }
 }
 // Read-only traversal must not call a key's comparison implementation.
 #[derive(Eq,PartialEq)] struct Key(u32);
 impl Ord for Key { fn cmp(&self,_:&Self)->std::cmp::Ordering { panic!("comparison"); } }
 impl PartialOrd for Key { fn partial_cmp(&self,r:&Self)->Option<std::cmp::Ordering> {Some(self.cmp(r))} }
 let map=BTreeMap::from([(Key(1),7)]);
 assert_eq!(map.iter().next().unwrap().1,&7); assert_eq!(map.keys().next().unwrap().0,1); assert_eq!(map.values().next(),Some(&7));
}
