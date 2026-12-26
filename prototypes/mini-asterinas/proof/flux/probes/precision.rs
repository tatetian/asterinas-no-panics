// Positive checks that result refinements are available to callers.
#[flux_attrs::sig(fn(&[u8][@n])->usize[n])]
pub fn precision_slice_length(s:&[u8])->usize {s.len()}
#[flux_attrs::sig(fn(&[u8][@n], mid:usize{mid<=n})->usize[n-mid])]
pub fn precision_split(s:&[u8],mid:usize)->usize {s.split_at(mid).1.len()}
#[flux_attrs::sig(fn(&[u8][2])->[u8;2])]
pub fn precision_array(s:&[u8])->[u8;2] {<[u8;2]>::try_from(s).unwrap()}
#[flux_attrs::sig(fn(a:usize,b:usize)->usize{v:v<=a && v<=b})]
pub fn precision_min(a:usize,b:usize)->usize {a.min(b)}
#[flux_attrs::sig(fn(a:usize,b:usize)->usize{v:v<=a})]
pub fn precision_saturating_sub(a:usize,b:usize)->usize {a.saturating_sub(b)}
#[flux_attrs::sig(fn(n:usize{n<=1024}))]
pub fn precision_vec(n:usize) {
 let mut v=alloc::vec![0u8;n];assert!(v.len()==n);
 v.push(1);assert!(v.len()==n+1);assert!(v.pop().is_some());assert!(v.len()==n);
}
pub fn precision_range(n:usize) {for i in 0usize..n {assert!(i<n);}}
#[flux_attrs::sig(fn(&[u8][@n]))]
pub fn precision_enumerate(s:&[u8]) {for (i,_) in s.iter().enumerate() {assert!(i<s.len());}}
