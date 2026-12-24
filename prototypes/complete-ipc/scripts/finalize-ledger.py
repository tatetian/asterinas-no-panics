#!/usr/bin/env python3
import json,re,hashlib,collections
from pathlib import Path
OUT=Path(__file__).resolve().parent.parent;ROOT=Path('/root/no-panic-tools/aster-exp8')
p=OUT/'trust-ledger.json';xs=json.loads(p.read_text());xs=[r for r in xs if r.get('scope')!='inherited-outside-module']
for r in xs:
 r['scope']='module-generated-exclusion' if r['category']=='DERIVE' else 'module-invariant' if r['category']=='INV' else 'active-external-specification'
 id=r['id'];old=r.get('previous_ledger_id','');ev=r['evidence'];src=ev.split(';')[0].rsplit(':',1)[0]
 def at(path,n,why=None):
  r['evidence']=f'{path}:{n}; '+(why or ev.split(';',1)[-1].strip())
 if 'core::slice::Iter<' in id and id.endswith(('::next','::@model')):at('library/core/src/slice/iter/macros.rs',157)
 if 'core::slice::Windows<' in id and id.endswith(('::next','::@model')):at('library/core/src/slice/iter.rs',1354)
 if 'core::iter::Step>::@model' in id:at('library/core/src/iter/range.rs',234,'Integer Step advances through checked/wrapping primitive arithmetic; the model uses mathematical endpoint distance, clamped at the Range iterator layer for reversed ranges.')
 if 'Range<A>' in id and 'Iterator' in id:at('library/core/src/iter/range.rs',1023,'spec_next tests start < end, advances by one and returns the old start; otherwise it returns None unchanged.');r['category']='GEN';r['condition_not_modelled']='A obeys the Step/PartialOrd/Clone laws and the associated distance/step model; no no_panic effect is declared for generic Step.'
 if id.startswith('<T as core::convert::TryInto'):at('library/core/src/convert/mod.rs',810,'The blanket implementation forwards to U::try_from; its associated value and success relations are the same.')
 if 'alloc::vec::Vec' in id and 'IntoIterator' in id:at('library/alloc/src/vec/mod.rs',4285,'Borrowed Vec iteration calls self.iter(), preserving element types and the initial slice length.')
 if 'alloc::vec::Vec' in id and 'FromIterator' in id:at('library/alloc/src/vec/mod.rs',4236,'Collecting a finite iterator returns one vector element per yielded item on normal return; no panic effect is asserted here.')
 if 'alloc::vec::Vec' in id and id.endswith('::@model') and 'Deref' in id:at('library/alloc/src/vec/mod.rs',4091,'Deref returns the vector as a slice with exactly its stored length.')
 if 'alloc::string::String' in id and id.endswith('::@model'):
  at('library/alloc/src/string.rs',2433 if 'Clone' in id else 348,'String clone copies the byte vector; derived equality compares that vector, hence UTF-8 text is preserved/compared.')
 if 'RwMutexWriteGuard' in id and id.endswith('::deref'):at('ostd/src/sync/rwmutex.rs',312,'The live writer guard dereferences the owned UnsafeCell without callbacks.')
 if id=='core::mem::MaybeUninit':at('library/core/src/mem/maybe_uninit.rs',355,'The union stores either uninitialized bytes or a valid T; init=true is established by write and required for assume_init.')
 if id=='flux_alloc::string::mk_string':at('library/alloc/src/string.rs',3015,'The helper calls str::to_string; the string Display implementation writes its original UTF-8 bytes, and the returned String preserves the text; no effect is specified.')
 if id.startswith('core::sync::atomic::Atomic'):
  r['evidence']=r['evidence'].replace('while new initializes UnsafeCell','while new transmutes the integer into the transparent atomic wrapper')+' Ordering matches are at library/core/src/sync/atomic.rs:4299 and :4315.'
 if id=='bitflags::parser::__ipc_to_writer':r['evidence']='flux-vendor/bitflags/src/parser.rs:335; the named-generic forwarding helper calls to_writer (:42), which iterates flags and propagates writer errors.'
 if id=='bitflags::__ipc_extend':r['evidence']='flux-vendor/bitflags/src/lib.rs:1226; the helper invokes the iterator and explicit insert callback, with no indexing or arithmetic.'
 if 'VmIo' in id:
  r['condition_not_modelled']='Self::read_val/write_val and any overridden read_bytes/write_bytes/read/write implementation obey the nonpanicking effect; T::new_zeroed and Pod byte projections do not panic. Default methods construct exact-size buffers and fallible I/O rejects short transfers. IPC uses the CurrentUserSpace implementation.'
 if 'IdAlloc' in id:
  r['evidence']=r['evidence'].replace(':139;',':140;')
 if r['category']=='INV' and id.endswith('decode_stored'):
  r['evidence']='kernel/libs/atomic-integer-wrapper/src/lib.rs:157; decode_stored performs TryFrom<u16>::try_from(value).unwrap(); only valid Status-derived integers may have been stored.'
 if r['category'] not in ['DERIVE','INV'] and re.search(r'->[^;]*?(?:\[[^]]+\]|\{)',r['contract']):r['tier']=3
 # Tier 3 takes precedence for indexed postconditions; otherwise any explicit input restriction is tier 2.
 if r['category'] not in ['DERIVE','INV'] and re.search(r'fn\([^\n]*(?:\[true\]|\[false\]|mid <=|size > 0|in_bounds)',r['contract']) and r['tier']==1:r['tier']=2
# Refresh source digests after citation corrections.
for r in xs:
 m=re.match(r'(.+?):\d+',r['evidence'])
 if m:
  q=m[1];root=Path('/root/.rustup/toolchains/nightly-2026-11-23-x86_64-unknown-linux-gnu/lib/rustlib/src/rust') if q.startswith('library/') else ROOT
  source=Path(q) if q.startswith('/') else root/q
  if source.is_file():r['source_sha256']=hashlib.sha256(source.read_bytes()).hexdigest()
# Preserve all inherited exclusions individually. Their bodies are NOT source-justified totality claims.
inherited_seen={}
for i,x in enumerate(json.loads((OUT/'baseline/active-inherited-exclusions.json').read_text())):
 source=ROOT/x['file'];lines=source.read_text().splitlines();n=x['line_before']
 candidates=[j for j,l in enumerate(lines) if 'cfg_attr(flux' in l and ('trusted' in l or 'ignore' in l)]
 name=x['item'].split('::')[-1]
 matching=[]
 for k in candidates:
  header='\n'.join(lines[k+1:k+15])
  declaration=re.search(r'\b(?:fn|struct|enum|static|macro_rules!)\s+(\w+)',header)
  if declaration and declaration[1]==name:matching.append(k)
 j=min(matching or candidates,key=lambda j:abs(j+1-n)) if candidates else max(0,n-1)
 key=(x['file'],x['item'],j)
 if key in inherited_seen:
  inherited_seen[key].setdefault('historical_records',[]).append(x)
  continue
 attr=lines[j].strip();ctx='\n'.join(lines[j:min(len(lines),j+8)])
 item_path=x['item'] if '::' in x['item'] else x['file'].removeprefix('kernel/core/src/').removesuffix('.rs').replace('/','::')+'::'+x['item']
 id='aster_core::'+item_path+'@inherited-'+str(i)
 xs.append(dict(id=id,category='INV',tier=2,contract=attr,evidence=f"{x['file']}:{j+1}; inherited exclusion for {x['reason']} ({x['feature']}); original diagnostic is in {x['run']}. This is an exclusion record, not a source proof of totality.",condition_not_modelled='The excluded body must satisfy its declared refinements and applicable no-panic obligation. This was not established: the inherited verification workaround bypasses the body. It is outside the requested IPC module.',used_by=0,scope='inherited-outside-module',audit_status='excluded; unproved inherited obligation',inherited_exclusion=x,source_context=ctx,source_sha256=hashlib.sha256(source.read_bytes()).hexdigest()))
 inherited_seen[key]=xs[-1]
assert len({r['id'] for r in xs})==len(xs)
p.write_text(json.dumps(xs,indent=2)+'\n')
counts={'total':len(xs),'by_category':dict(collections.Counter(r['category'] for r in xs)),'by_tier':dict(collections.Counter(str(r['tier']) for r in xs)),'by_scope':dict(collections.Counter(r['scope'] for r in xs)),'active_and_module_by_category':dict(collections.Counter(r['category'] for r in xs if r['scope']!='inherited-outside-module')),'active_and_module_by_tier':dict(collections.Counter(str(r['tier']) for r in xs if r['scope']!='inherited-outside-module'))}
(OUT/'logs/ledger-counts.json').write_text(json.dumps(counts,indent=2)+'\n');print(json.dumps(counts,indent=2))
