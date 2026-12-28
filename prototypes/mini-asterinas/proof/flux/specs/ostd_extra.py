# Executed by generate.py inside the OSTD module.
raw('use core::ops::Range; use ostd::mm::{VmSpace,Frame,FrameAllocOptions,VmReader,VmWriter,Fallible,Infallible};\nuse ostd::mm::vm_space::CursorMut; use ostd::task::atomic_mode::AsAtomicModeGuard;')
decl('CursorMut model','asterinas/ostd/src/mm/vm_space.rs:314; asterinas/ostd/src/mm/page_table/cursor/mod.rs:105','#[extern_spec(ostd::mm::vm_space)]\n#[refined_by(start:int, current:int, end:int, lo:int, hi:int)]\n#[invariant(0 <= start && start <= current && current <= end && end <= 140737488355328)]\n#[invariant(start % 4096 == 0 && current % 4096 == 0 && end % 4096 == 0)]\nstruct CursorMut<\'a>;',category='OSTD',condition='x86_64; 4096-byte pages; valid cursor invariants',note='start..end is the range the cursor locks; current is its position; lo..hi is a range that this cursor has unmapped and not mapped again. No other cursor can map into it: the cursor holds the page-table locks of its whole range.')
raw('#[extern_spec] impl VmSpace {')
method('VmSpace::cursor_mut','asterinas/ostd/src/mm/vm_space.rs:114; asterinas/ostd/src/mm/page_table/cursor/mod.rs:105',"fn cursor_mut<'a,G:AsAtomicModeGuard>(&'a self,guard:&'a G,va:&Range<usize>)->ostd::Result<CursorMut<'a>>;",'fn(&VmSpace, &G, &Range<usize>[@r])->Result<CursorMut{v: v.start == r.start && v.current == r.start && v.end == r.end && r.start < r.end && v.lo == v.hi},ostd::Error> requires r.end <= 140737488351232','OSTD','G::as_atomic_mode_guard panic-free; CPU-local and page-table state initialized',note='cursor/mod.rs:113-118 returns Err for an empty range, a range outside the page table and an unaligned range, so a cursor that exists has a valid one. The precondition is not about a panic of this function. The page table of a user space covers the last page below 2^47, and OSTD would map it. A program that runs to the end of that page makes the processor save the return address 2^47, which IRETQ rejects in kernel mode when OSTD returns from an interrupt without asking the kernel. So the kernel must never ask for a cursor that reaches into the last page (MAX_USERSPACE_VADDR = 2^47 - 4096).')
method('VmSpace::new','asterinas/ostd/src/mm/vm_space.rs:80; asterinas/ostd/src/mm/page_table/mod.rs:366','fn new()->VmSpace;',category='CTX',condition='kernel page table initialized with shared kernel nodes; frame allocation available and panic-free')
raw('}\n#[extern_spec] impl<\'a> CursorMut<\'a> {')
method('CursorMut::flusher','asterinas/ostd/src/mm/vm_space.rs:360',"fn flusher<'b>(&'b mut self)->&'b mut ostd::mm::tlb::TlbFlusher<'a,ostd::task::DisabledPreemptGuard>;", "fn(s: &mut CursorMut[@c])->&mut ostd::mm::tlb::TlbFlusher<ostd::task::DisabledPreemptGuard> ensures s: CursorMut[c.start,c.current,c.end,c.lo,c.hi]", note='Returns the disjoint flusher field; neither the borrow nor flusher operations mutate pt_cursor. Cursor bounds and position are preserved. Source review plus Flux preservation and out-of-range probes; runtime VM regression gate.')
method('CursorMut::virt_addr','asterinas/ostd/src/mm/vm_space.rs:355','fn virt_addr(&self)->usize;','fn(&CursorMut[@c])->usize[c.current]')
method('CursorMut::jump','asterinas/ostd/src/mm/vm_space.rs:349; asterinas/ostd/src/mm/page_table/cursor/mod.rs:268','fn jump(&mut self,va:usize)->ostd::Result<()>;','fn(s: &mut CursorMut[@c], va:usize{va % 4096 == 0})->Result<(),ostd::Error>[#ok] ensures s: CursorMut[c.start, if ok { va } else { c.current }, c.end, c.lo, c.hi], ok => (c.start <= va && va < c.end)','OSTD','page-aligned address (cursor/mod.rs:269 asserts it)',note='An address outside the cursor range returns Err before anything changes (line 270).')
method('CursorMut::unmap','asterinas/ostd/src/mm/vm_space.rs:475; asterinas/ostd/src/mm/page_table/cursor/mod.rs:195','fn unmap(&mut self,n:usize)->usize;','fn(s: &mut CursorMut[@c], n:usize{n % 4096 == 0 && c.current + n <= c.end})->usize ensures s: CursorMut{v: v.start == c.start && v.end == c.end && c.current+n <= v.current && v.current <= c.end && v.current % 4096 == 0 && v.lo == c.current && v.hi == c.current + n}','OSTD','page-aligned length <= remaining cursor range; TLB/RCU initialized; frame metadata destructors and cross-CPU callbacks panic-free',note='May skip past requested end over absent subtrees; do not promise exact advancement. Afterwards the n bytes from the old position are unmapped.')
method('CursorMut::map','asterinas/ostd/src/mm/vm_space.rs:373; asterinas/ostd/src/mm/page_table/cursor/mod.rs:429','fn map(&mut self,frame:ostd::mm::UFrame,prop:ostd::mm::PageProperty);','fn(s: &mut CursorMut[@c], ostd::mm::UFrame, ostd::mm::PageProperty) requires c.current + 4096 <= c.end && c.lo <= c.current && c.current + 4096 <= c.hi ensures s: CursorMut{v: v.start == c.start && v.current == c.current+4096 && v.end == c.end && v.lo == v.hi}','OSTD','page-table frame allocation available and panic-free',note='Both documented panics are preconditions now: the slot is inside the cursor range, and it lies in the range this cursor unmapped, so it is not mapped.')
# protect_next uses an anonymous impl FnMut parameter; avoid forging a callback effect.
raw('}')
for name,line in [('VmReader',309),('VmWriter',649)]:
 decl(name+' model',f'asterinas/ostd/src/mm/io/mod.rs:{line}',f'#[extern_spec(ostd::mm)]\n#[refined_by(remaining:int)]\n#[invariant(0 <= remaining && remaining <= 18446744073709551615)]\nstruct {name}<\'a,Fallibility>;')
 raw(f'#[extern_spec] impl<\'a,Fallibility> {name}<\'a,Fallibility> {{')
 remain='remain' if name=='VmReader' else 'avail';base=582 if name=='VmReader' else 899
 method(name+'::'+remain,f'asterinas/ostd/src/mm/io/mod.rs:{base}',f'fn {remain}(&self)->usize;',f'fn(&{name}<Fallibility>[@n])->usize[n]')
 method(name+'::skip',f'asterinas/ostd/src/mm/io/mod.rs:{613 if name=="VmReader" else 930}',f"fn skip<'b>(&'b mut self,n:usize)->&'b mut {name}<'a,Fallibility>;",f'fn(s: &mut {name}<Fallibility>[@old], n:usize{{n <= old}})->&mut {name}<Fallibility>[old-n] ensures s: {name}<Fallibility>[old-n]','OSTD','skip byte count <= remaining bytes')
 method(name+'::limit',f'asterinas/ostd/src/mm/io/mod.rs:{599 if name=="VmReader" else 916}',f"fn limit<'b>(&'b mut self,n:usize)->&'b mut {name}<'a,Fallibility>;",f'fn(s: &mut {name}<Fallibility>[@old], n:usize)->&mut {name}<Fallibility>[if n < old {{ n }} else {{ old }}] ensures s: {name}<Fallibility>[if n < old {{ n }} else {{ old }}]')
 raw('}')
 raw(f'#[extern_spec] impl<\'a> {name}<\'a,Infallible> {{')
 method(name+'::to_fallible',f'asterinas/ostd/src/mm/io/mod.rs:{480 if name=="VmReader" else 755}',f'fn to_fallible(self)->{name}<\'a,Fallible>;',f'fn({name}<Infallible>[@n])->{name}<Fallible>[n]')
 raw('}')
# From slice constructors enable small positive and negative host-independent probes.
raw('#[extern_spec(ostd::mm)] impl<\'a> From<&\'a [u8]> for VmReader<\'a,Infallible> {')
method('VmReader::from(slice)','asterinas/ostd/src/mm/io/mod.rs:622',"fn from(s:&'a [u8])->Self;",'fn(&[u8][@n])->VmReader<Infallible>[n]')
raw('}\n#[extern_spec(ostd::mm)] impl<\'a> From<&\'a mut [u8]> for VmWriter<\'a,Infallible> {')
method('VmWriter::from(slice)','asterinas/ostd/src/mm/io/mod.rs:961',"fn from(s:&'a mut [u8])->Self;",'fn(&mut [u8][@n])->VmWriter<Infallible>[n]')
raw('}\n#[extern_spec] impl FrameAllocOptions {')
method('FrameAllocOptions::new','asterinas/ostd/src/mm/frame/allocator.rs:32','fn new()->FrameAllocOptions;')
method('FrameAllocOptions::alloc_frame','asterinas/ostd/src/mm/frame/allocator.rs:49','fn alloc_frame(&self)->ostd::Result<Frame<()>>;',category='OSTD',condition='frame metadata initialized; allocator returns unused aligned tracked frames and does not panic',note='No success guarantee; allocation may return NoMemory. Layout is fixed at 4096 bytes.')
raw('}')
# Task option constructors do not invoke the entry closure.
raw('use ostd::task::TaskOptions;\n#[extern_spec] impl TaskOptions {')
method('TaskOptions::new','asterinas/ostd/src/task/mod.rs:151',"fn new<F:FnOnce()+Send+'static>(f:F)->TaskOptions;",category='MEM',condition='fixed allocation available and panic-free',note='Stores F; does not execute it. Future task execution must be checked separately.')
method('TaskOptions::data','asterinas/ostd/src/task/mod.rs:172','fn data<T:core::any::Any+Send+Sync>(self,data:T)->TaskOptions;',category='GEN',condition='previous data destructor panic-free; fixed allocation available')
method('TaskOptions::build','asterinas/ostd/src/task/mod.rs:190; asterinas/ostd/src/task/kernel_stack.rs:63; asterinas/ostd/src/mm/kspace/kvirt_area.rs:122','fn build(self)->ostd::Result<Task>;',category='OSTD',condition='kernel virtual-area allocator initialized with 132 free contiguous pages for default 128-page stack; frame metadata and kernel page table initialized; allocator and captured-data destructors panic-free',note='Task entry closure is stored, not executed. No Ok guarantee.')
method('TaskOptions::spawn','asterinas/ostd/src/task/mod.rs:261; asterinas/ostd/src/task/scheduler/mod.rs:500','fn spawn(self)->ostd::Result<Arc<Task>>;',category='OSTD',condition='TaskOptions::build conditions; allocation available; not in atomic mode, since the new task may run at once; scheduler initialized; '+SCH,note='Schedules entry closure; the entry body still requires independent verification.')
raw('}')
# Architectural state. The register values that a privileged instruction rejects are part of the
# model, because the resulting fault is taken in kernel mode and is as fatal as a panic.
X='asterinas/ostd/src/arch/x86/cpu/context/mod.rs'
raw('use ostd::arch::cpu::context::{UserContext,GeneralRegs,CpuException,FsBase,GsBase,FpuContext,XStateFeatures};')
decl('UserContext model',X+':61','#[extern_spec(ostd::arch::cpu::context)]\n#[refined_by(rip:int)]\n#[invariant(0 <= rip && rip <= 18446744073709551615)]\nstruct UserContext;',category='OSTD',condition='rip mirrors the saved user return address')
raw('#[extern_spec(ostd::arch::cpu::context)] impl Default for UserContext {')
method('UserContext::default',X+':66','fn default()->UserContext;','fn()->UserContext[0]')
raw('}\n#[extern_spec] impl UserContext {')
method('UserContext::general_regs_mut',X+':334','fn general_regs_mut(&mut self)->&mut GeneralRegs;','fn(s: &mut UserContext)->&mut GeneralRegs ensures s: UserContext',note='The borrow can change rip, so rip is forgotten.')
for name,line,rust,sig in [('take_exception',339,'fn take_exception(&mut self)->Option<CpuException>;','fn(&mut UserContext[@r])->Option<CpuException>'),('rflags',346,'fn rflags(&self)->usize;',None),('set_rflags',354,'fn set_rflags(&mut self,v:usize);','fn(&mut UserContext[@r],usize)')]:
 method('UserContext::'+name,f'{X}:{line}',rust,sig)
raw('}\n#[extern_spec] impl UserContext {')
for name in ['rax','rbx','rcx','rdx','rsi','rdi','rbp','rsp','r8','r9','r10','r11','r12','r13','r14','r15','rip']:
 method('UserContext::'+name,X+':543',f'fn {name}(&self)->usize;','fn(&UserContext[@r])->usize[r]' if name=='rip' else None)
for name in ['rsp','rip','rdi','rsi','rdx','rax']:
 method('UserContext::set_'+name,X+':549',f'fn set_{name}(&mut self,v:usize);','fn(s: &mut UserContext, v:usize) ensures s: UserContext[v]' if name=='rip' else 'fn(&mut UserContext[@r],usize)')
raw('}\n#[extern_spec(ostd::arch::cpu::context)] impl ostd::user::UserContextApi for UserContext {')
method('UserContext::set_instruction_pointer',X+':519','fn set_instruction_pointer(&mut self,ip:usize);','fn(s: &mut UserContext, v:usize) ensures s: UserContext[v]')
method('UserContext::set_stack_pointer',X+':519','fn set_stack_pointer(&mut self,sp:usize);','fn(&mut UserContext[@r],usize)')
raw('}')
raw('#[extern_spec(ostd::arch::cpu::context)] impl Clone for UserContext {')
method('UserContext::clone',X+':59','fn clone(&self)->UserContext;','fn(&UserContext[@r])->UserContext[r]')
raw('}')
CANON='(0 <= {0} && {0} < 140737488355328) || (18446603336221196288 <= {0} && {0} <= 18446744073709551615)'
for ty,line,cls in [('FsBase',112,'WRFSBASE'),('GsBase',140,'WRGSBASE')]:
 g=',&ostd::irq::DisabledLocalIrqGuard' if ty=='GsBase' else ''; ga=',_guard:&ostd::irq::DisabledLocalIrqGuard' if ty=='GsBase' else ''
 decl(ty+' model',f'{X}:{line-2}',f'#[extern_spec(ostd::arch::cpu::context)]\n#[refined_by(addr:int)]\n#[invariant({CANON.format("addr")})]\nstruct {ty};',category='OSTD',condition=f'{cls} faults in kernel mode on a non-canonical address; the invariant is that every value is canonical')
 raw(f'#[extern_spec] impl {ty} {{')
 method(ty+'::new',f'{X}:{line+2}',f'fn new(v:usize)->{ty};',f'fn(v:usize)->{ty}[v] requires {CANON.format("v")}','OSTD','the address is canonical')
 method(ty+'::addr',f'{X}:{line+7}','fn addr(&self)->usize;',f'fn(&{ty}[@a])->usize[a]')
 method(ty+'::save',f'{X}:{line+12}',f'fn save(&mut self{ga});',f'fn(&mut {ty}{g})','OSTD','the register holds a canonical address, which the processor guarantees')
 method(ty+'::load',f'{X}:{line+(18 if ty=="FsBase" else 24)}',f'fn load(&self{ga});',f'fn(&{ty}{g})','OSTD','the address is canonical, by the invariant of the type')
 raw('}')
 raw(f'#[extern_spec(ostd::arch::cpu::context)] impl Default for {ty} {{')
 method(ty+'::default',f'{X}:{line-3}',f'fn default()->{ty};',f'fn()->{ty}[0]')
 raw('}')
decl('FpuContext model',X+':581','#[extern_spec(ostd::arch::cpu::context)]\n#[refined_by(valid:bool)]\nstruct FpuContext;',category='OSTD',condition='valid means that XRSTOR or FXRSTOR accepts the image: only enabled state components, no reserved MXCSR bits, and a zero reserved header')
raw('#[extern_spec] impl FpuContext {')
for name,line,rust,sig,cond in [
 ('new',588,'fn new()->FpuContext;','fn()->FpuContext[true]','the initial image is valid'),
 ('save',601,'fn save(&mut self);','fn(&mut FpuContext[true])','XSAVE and FXSAVE write a valid image'),
 ('load',614,'fn load(&self);','fn(&FpuContext[true])','the image is valid; otherwise XRSTOR faults in kernel mode'),
 ('as_bytes',629,'fn as_bytes(&self)->&[u8];',None,'the area size found at boot is at most MAX_XSAVE_AREA_SIZE'),
 ('as_bytes_mut',634,'fn as_bytes_mut(&mut self)->&mut [u8];','fn(s: &mut FpuContext)->&mut [u8] ensures s: FpuContext','the area size found at boot is at most MAX_XSAVE_AREA_SIZE'),
 ('features',651,'fn features(&self)->Option<XStateFeatures>;',None,'none'),
 ('features_mut',661,'fn features_mut(&mut self)->Option<&mut XStateFeatures>;','fn(s: &mut FpuContext)->Option<&mut XStateFeatures> ensures s: FpuContext','none')]:
 method('FpuContext::'+name,f'{X}:{line}',rust,sig,'OSTD' if cond!='none' else 'LIB',cond,note='Mutable access can break the image, so validity is forgotten.' if 'mut' in name else '')
raw('}\n#[extern_spec(ostd::arch::cpu::context)] impl Clone for FpuContext {')
method('FpuContext::clone',X+':675','fn clone(&self)->FpuContext;','fn(&FpuContext[@v])->FpuContext[v]','OSTD','the area size found at boot is at most MAX_XSAVE_AREA_SIZE',note='The reserved header words of the copy are zero, so a valid image stays valid.')
raw('}')
decl('UserMode model','asterinas/ostd/src/user.rs:63','#[extern_spec(ostd::user)]\n#[refined_by(rip:int)]\n#[invariant(0 <= rip && rip <= 18446744073709551615)]\nstruct UserMode;',category='OSTD',condition='rip mirrors the saved user return address')
raw('#[extern_spec] impl ostd::user::UserMode {')
for name,line,rust,sig in [('new',75,'fn new(c:UserContext)->ostd::user::UserMode;','fn(UserContext[@r])->ostd::user::UserMode[r]'),('context',97,'fn context(&self)->&UserContext;','fn(&ostd::user::UserMode[@r])->&UserContext[r]'),('context_mut',102,'fn context_mut(&mut self)->&mut UserContext;','fn(s: &mut ostd::user::UserMode)->&mut UserContext ensures s: ostd::user::UserMode')]:
 method('UserMode::'+name,f'asterinas/ostd/src/user.rs:{line}',rust,sig)
method('UserMode::execute',f'asterinas/ostd/src/user.rs:90; {X}:361','fn execute<T:ostd::user::UserModeHooks>(&mut self,hooks:&T)->ostd::user::ReturnReason;','fn(s: &mut ostd::user::UserMode[@r],&T)->ostd::user::ReturnReason requires r < 140737488355328 ensures s: ostd::user::UserMode','CTX','the return address is canonical, or IRETQ faults in kernel mode; the caller may sleep; the hooks, which are checked with this crate, are panic-free; no machine check, NMI or reserved exception vector; the page below 2^47 is never mapped, so that OSTD can also return after an interrupt')
raw('}')
raw('#[extern_spec] impl ostd::sync::WaitQueue {') if False else None
V='asterinas/ostd/src/mm/vm_space.rs'; TL='asterinas/ostd/src/mm/tlb.rs'
IOM='asterinas/ostd/src/mm/io/mod.rs'

raw('#[extern_spec(ostd::irq)]')
method('irq::disable_local','asterinas/ostd/src/irq/guard.rs:31; asterinas/ostd/src/arch/x86/irq/ops.rs:40','fn disable_local()->ostd::irq::DisabledLocalIrqGuard;',category='CTX',condition='kernel privilege level; valid interrupt state',note='Creates atomic mode; callers must release guard before sleeping.')
raw('#[extern_spec(ostd::task)]')
method('task::disable_preempt','asterinas/ostd/src/task/preempt/guard.rs:44; asterinas/ostd/src/task/preempt/cpu_local.rs:46','fn disable_preempt()->ostd::task::DisabledPreemptGuard;',category='CTX',condition='CPU-local state initialized; live preemption guard count below 2^31-1',note='Creates atomic mode; release before sleeping.')
# VmIo is open. No unconditional trait method no-panic promise.
raw('use ostd::mm::{VmIo,frame::untyped::AnyUFrameMeta,io::util::HasVmReaderWriter};')
decl('HasVmReaderWriter effect model','asterinas/ostd/src/mm/io/util.rs:20','#[extern_spec(ostd::mm::io::util)]\n#[assoc(fn rw_no_panic()->bool { false })]\ntrait HasVmReaderWriter {}',category='OSTD',condition='only explicitly audited implementations enable rw_no_panic')
raw('#[extern_spec] #[assoc(fn rw_no_panic()->bool { true })] impl<UM:AnyUFrameMeta+?Sized> HasVmReaderWriter for Frame<UM> {')
for name,line,ty in [('reader',81,'VmReader'),('writer',90,'VmWriter')]:
 method('Frame::'+name,f'asterinas/ostd/src/mm/frame/untyped.rs:{line}; asterinas/ostd/src/mm/frame/mod.rs:242',f'fn {name}(&self)->{ty}<\'_,Infallible>;',f'fn(&Frame<UM>)->{ty}<Infallible>[4096]')
raw('}\n#[extern_spec(ostd::mm::io::util)] impl<S:HasVmReaderWriter+Send+Sync> VmIo for S {')
for name,line,rust,sig in [('read_bytes',93,'fn read_bytes(&self,offset:usize,buf:&mut [u8])->ostd::Result<()>;','fn(&S,usize,&mut [u8])->Result<(),ostd::Error>'),('write_bytes',136,'fn write_bytes(&self,offset:usize,buf:&[u8])->ostd::Result<()>;','fn(&S,usize,&[u8])->Result<(),ostd::Error>')]:
 method('VmIo blanket::'+name,f'asterinas/ostd/src/mm/io/util.rs:{line}',rust,sig,'OSTD','HasVmReaderWriter::rw_no_panic; offset+buffer length checked for overflow and within object, otherwise Err','no_panic_if(<S as HasVmReaderWriter>::rw_no_panic())',note='Does not assert panic-freedom of arbitrary overriding VmIo implementations; only the blanket implementation is specified.')
raw('}')

raw('#[extern_spec] impl<T,R:spin::RelaxStrategy> spin::once::Once<T,R> {')
method('spin::Once::get','registry/spin-0.9.9/src/once.rs:406; registry/spin-0.9.9/src/once.rs:100','fn get(&self)->Option<&T>;',note='No promise that initialization completed; does not invoke initializer or R.')
raw('}\n#[extern_spec] impl ostd::task::scheduler::info::AtomicCpuId {')
method('AtomicCpuId::set_to_none','asterinas/ostd/src/task/scheduler/info.rs:59','fn set_to_none(&self);')
raw('}\n#[extern_spec] impl ostd::cpu::CpuId {')
method('CpuId::bsp','asterinas/ostd/src/cpu/id.rs:33','fn bsp()->ostd::cpu::CpuId;')
raw('}\n#[extern_spec(ostd::cpu)]')
method('cpu::num_cpus','asterinas/ostd/src/cpu/id.rs:67','fn num_cpus()->usize;')
raw('#[extern_spec] impl ostd::mm::PageProperty {')
method('PageProperty::new_user','asterinas/ostd/src/mm/page_prop.rs:21','fn new_user(f:ostd::mm::PageFlags,c:ostd::mm::CachePolicy)->ostd::mm::PageProperty;')
raw('}')
# Global bootstrap/context contracts: none promises successful task or hardware work.
raw('#[extern_spec(ostd::boot)]')
method('boot::boot_info','asterinas/ostd/src/boot/mod.rs:48',"fn boot_info()->&'static ostd::boot::BootInfo;",category='CTX',condition='boot::init_after_heap has initialized INFO')
for name,line,rust,cat,cond in [
 ('tsc_freq',140,'fn tsc_freq()->u64;','LIB','none'),
 ('read_tsc',147,'fn read_tsc()->u64;','CTX','TSC instruction available and permitted in current CPU context'),
 ('read_random',157,'fn read_random()->Option<u64>;','CTX','GLOBAL_ISA_EXTENSIONS initialized and accurately describes current CPU')]:
 raw('#[extern_spec(ostd::arch)]')
 method('arch::'+name,f'asterinas/ostd/src/arch/x86/mod.rs:{line}; asterinas/ostd/src/arch/x86/cpu/extension.rs:39',rust,category=cat,condition=cond,note='No nonzero frequency or successful random-result guarantee.')
for name,line in [('inject_pre_schedule_handler',41),('inject_post_schedule_handler',48)]:
 raw('#[extern_spec(ostd::task)]')
 method('task::'+name,f'asterinas/ostd/src/task/mod.rs:{line}; registry/spin-0.9.9/src/once.rs:173',f'fn {name}(f:fn(&ostd::irq::DisabledLocalIrqGuard));',note='Stores a function pointer in a private Once; initializer cannot panic. Does not invoke handler; later scheduling must verify it.')
raw('#[extern_spec(ostd::task::scheduler)]')
method('scheduler::inject_scheduler','asterinas/ostd/src/task/scheduler/mod.rs:92','fn inject_scheduler(s:&\'static dyn ostd::task::scheduler::Scheduler<Task>);',category='CTX',condition='SCHEDULER not initialized, including by the lazy FIFO fallback',note='Stores scheduler; later scheduler calls must be checked separately.')
raw('#[extern_spec(ostd::task)]')
method('task::halt_cpu','asterinas/ostd/src/task/preempt/mod.rs:22; asterinas/ostd/src/sync/rcu/mod.rs:534; asterinas/ostd/src/task/scheduler/mod.rs:427','fn halt_cpu();',category='CTX',condition='may sleep',note='RCU and CPU-local state initialized; RCU, scheduler, and pre/post-schedule callbacks and destructors panic-free.')
