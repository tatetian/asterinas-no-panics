from pathlib import Path
import json
O=Path(__file__).resolve().parent.parent
STD='/root/.rustup/toolchains/nightly-2026-11-23-x86_64-unknown-linux-gnu/lib/rustlib/src/rust/library/'
L=json.loads((O/'trust-ledger.json').read_text()); audits={}
def add(id,file,line,text,condition=None,category=None,tier=None):audits[id]=(file,line,text,condition,category,tier)
for name,line,text in [
 ('is_some',633,'Tests the Some discriminant.'),('is_none',682,'Negates is_some; no payload operation.'),
 ('as_ref',743,'Matches and reborrows without changing the discriminant.'),('take',1902,'Replaces with None and returns the old value without dropping it.'),('replace',1962,'Replaces with Some(value), returning the old option without dropping it.'),
 ('unwrap',1013,'Only the None branch calls unwrap_failed; the contract requires Some.')]:
 add('core::option::Option<T>::'+name,'core/src/option.rs',line,text,tier=2 if name=='unwrap' else 3)
for name,line,text,cond in [
 ('map',1160,'Matches Option and calls F only for Some; result discriminant is preserved.','F invocation no-panic is a checked effect; dropping an unused closure/captured values must not panic.'),
 ('map_or',1224,'Matches Option, calls F on Some or returns default on None.','F invocation no-panic is a checked effect; dropping unused default/closure captures must not panic (scheduler defaults are bool/u64).'),
 ('and_then',1539,'Calls F on Some, otherwise returns None; a Some result implies Some input.','F invocation no-panic is a checked effect; dropping unused closure captures must not panic.'),
 ('or',1619,'Returns the first Some, otherwise the second option.','Dropping the unused option payload must not panic; scheduler instantiation is Option<NonZero<u32>> (Copy, no destructor).')]:
 add('core::option::Option<T>::'+name,'core/src/option.rs',line,text,cond,'GEN')
add('<core::option::Option<T> as core::ops::Try>::branch','core/src/option.rs',2875,'Maps Some to Continue and None to Break(None), preserving the modeled discriminant.')
add('<core::option::Option<T> as core::ops::FromResidual<core::option::Option<core::convert::Infallible>>>::from_residual','core/src/option.rs',2889,'The only inhabited residual is None, returned as None.')
add('<core::result::Result<T, E> as core::ops::Try>::branch','core/src/result.rs',2181,'Maps Ok to Continue and Err to Break(Err), preserving the modeled discriminant.')
add('<core::result::Result<T, F> as core::ops::FromResidual<core::result::Result<core::convert::Infallible, E>>>::from_residual','core/src/result.rs',2194,'Always returns Err after converting its payload; this spec declares the discriminant, not unconditional no-panic.','Generic From<E> conversion may panic; scheduler uses identity conversion of &str or fmt::Error. No unconditional no-panic annotation is declared here.','GEN')
add('core::result::Result<T, E>::unwrap','core/src/result.rs',1226,'Only Err formats and panics; requiring Ok makes that branch unreachable.',tier=2)
add('core::result::Result<T, E>::is_err','core/src/result.rs',647,'Negates is_ok; observes only the discriminant.')
add('alloc::vec::Vec<T>::new','alloc/src/vec/mod.rs',473,'Builds a zero-length RawVec without allocation.',tier=3)
add('[T]::len','core/src/slice/mod.rs',118,'Returns slice metadata length.')
add('[T]::iter','core/src/slice/mod.rs',1061,'Iter::new initializes a start pointer and end/length for exactly this slice; slice/iter.rs:94-107 supplies the representation.')
add('<core::slice::Iter<\'a, T> as core::iter::Iterator>::next','core/src/slice/iter/macros.rs',157,'Checks exhaustion then advances by one; empty leaves state unchanged; handles ZST via remaining count.')
add('<I as core::iter::IntoIterator>::into_iter','core/src/iter/traits/collect.rs',322,'Blanket Iterator-to-IntoIterator implementation returns self unchanged.')
add('core::iter::IntoIterator::into_iter','core/src/iter/traits/collect.rs',312,'Trait declaration gives only the associated output type; no effect or nontrivial refinement is assumed.')
add('core::iter::Iterator::map','core/src/iter/traits/iterator.rs',849,'Constructs Map::new(self, f) without invoking F; adapters/map.rs:68-69 stores both arguments.')
add('core::ops::Deref::deref','core/src/ops/deref.rs',150,'Trait method returns a reference to Target; the inherited as_deref default is true and gives no additional fact. Concrete OSTD refinements have separate records.')
add('core::cmp::PartialEq::eq','core/src/cmp.rs',260,'Trait equality method; the external is_eq default is true, so this signature gives no equality fact for an arbitrary implementation.')
for id,file,line,text in [
 ('core::option::Option','core/src/option.rs',598,'Some(T) and None are exactly the two modeled variants.'),
 ('core::result::Result','core/src/result.rs',558,'Ok(T) and Err(E) are exactly the two modeled variants.'),
 ('core::ops::ControlFlow','core/src/ops/control_flow.rs',89,'Continue(C) and Break(B) are exactly the two modeled variants.'),
 ('core::slice::Iter','core/src/slice/iter.rs',67,'Start/end pointer or ZST remaining-length representation supports logical index and length; construction and next are reviewed separately.'),
 ('core::iter::Map','core/src/iter/adapters/map.rs',61,'Map stores its underlying iterator and closure; the declared refinement tracks only the iterator state.'),
 ('alloc::vec::Vec','alloc/src/vec/mod.rs',448,'Vec stores len: usize and RawVec; modeled length is nonnegative.'),
 ('core::ops::Deref','core/src/ops/deref.rs',138,'Trait Target association; the default as_deref predicate true adds no semantic restriction.'),
 ('core::cmp::PartialEq','core/src/cmp.rs',248,'Equality trait interface; the default predicates are true, not a claim about arbitrary user equality.'),
 ('core::cmp::Ord','core/src/cmp.rs',1046,'Ordering trait interface; defaults for min_res/max_res are true; scalar overrides are separate contracts.')]:add(id,file,line,text)
add('core::iter::Iterator','core/src/iter/traits/iterator.rs',42,'Trait interface; valid_item/step default to true and size/done are uninterpreted symbols, not a finite-size or no-panic guarantee. Concrete slice/bitvec iterator overrides and method contracts are separate records.')
for r in L:
 r.setdefault('source_reviewed',r.get('audit_status')=='source_reviewed')
 if r['id'] in audits:
  f,line,text,condition,category,tier=audits[r['id']]
  r.update(source_reviewed=True,audit_status='source_reviewed',evidence=STD+f+':'+str(line)+' — '+text,condition_not_modelled=condition,review_pass=2)
  if category:r['category']=category
  if tier:r['tier']=tier
(O/'trust-ledger.json').write_text(json.dumps(L,indent=2)+'\n')
print('audited',len([r for r in L if r.get('review_pass')==2]))
