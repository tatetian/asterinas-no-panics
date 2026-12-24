#!/usr/bin/env python3
"""Apply the source-reviewed judgements for this revision; fail on unreviewed rows."""
from pathlib import Path
import collections as co
from legacy import read_json,write_json
HERE=Path(__file__).resolve().parent
OUT=HERE/'results'

def main():
    rows=read_json(OUT/'declared-sleep.json.gz');join=read_json(OUT/'join-sleep.json.gz')
    join_by={(r['definition'],r['bb']):r for r in join}
    counts=co.Counter((r['definition'],r['bb']) for r in rows)
    seen=set();reviewed=[]
    for r in rows:
        key=(r['definition'],r['bb'])
        if key in seen:continue
        if len(reviewed)==60:break
        seen.add(key)
        target=r['chain'][-1].removeprefix('@bound:');src=r['span'];f=r['definition']
        category='needs a trait-bound decision'
        if 'inotify.rs' in src and (src.startswith('kernel/core/src/fs/vfs/notify/inotify.rs:187:9: 187:19') or src.startswith('kernel/core/src/fs/vfs/notify/inotify.rs:219:13: 219:23') or src.startswith('kernel/core/src/fs/vfs/notify/inotify.rs:394:32: 394:42') or src.startswith('kernel/core/src/fs/vfs/notify/inotify.rs:394:32: 394:47') or src.startswith('kernel/core/src/fs/vfs/notify/inotify.rs:399:25: 399:36')):
            category='real hazard'
            evidence='The watch_map SpinLock remains held (inotify.rs:140,201,386). A watched inode may belong to exFAT: its fs()/ino() read the sleeping inner RwMutex (exfat/inode.rs:1473,1599). FileSystem::sb may be ext2, whose super_block() reads a RwMutex (ext2/impl_for_vfs/fs.rs:44; ext2/fs.rs:237). These are the five iteration-1 sites, not five new families.'
        elif 'devpts' in f:
            category='analysis imprecision'
            evidence='Receiver sets are per trait method, not per object. DevPts::create_master_slave_pair inserts PtySlaveInode into this private slaves map (devpts/mod.rs:75-90); the join witness selects an exFAT inode from an unrelated object. The declared Inode default also lacks a narrowed receiver contract.'
        elif target.endswith('InputDevice::name'):
            evidence='pass_events holds the client SpinLock while naming a device in a warning (evdev/mod.rs:165). InputDevice::name returns &str (input/src/input_dev.rs:244); the interface has no non-sleeping effect contract. No concrete sleeping path for this name call was established.'
        elif target.endswith('FileLike::dump_proc_fdinfo'):
            evidence='The file-table read guard surrounds dump_proc_fdinfo (fd.rs:315-319). Inotify returns a Box<dyn Display> here (inotify.rs:367-414); formatting occurs later at fd.rs:325, after the table guard. The join witness chooses a socket inode then an unrelated exFAT implementation. Other FileLike implementations still need an interface decision.'
        elif target.endswith('FileLike::common'):
            evidence='read_link obtains file.path() while the file table is read-locked (fd.rs:258). That accessor reaches FileLike::common. The warning is the broad FileLike default, not a demonstrated sleeping accessor.'
        elif target.endswith('FileSystem::fs_event_subscriber_stats'):
            evidence='This is the second call in inode.fs().fs_event_subscriber_stats(). The preceding fs() is a real hazard and is separately listed; the stats accessor itself returns the filesystem field (e.g. ext2/fs.rs:246). A non-sleeping accessor bound needs separate checking.'
        elif 'FsEventSubscriber::' in target:
            evidence='FsEventPublisher invokes the subscriber under its read/write spin RwLock (notify/mod.rs:69,85,96,128). Current inotify callbacks update events and wake waiters. The interface must decide whether all subscriber callbacks are non-sleeping; the default alone is not source evidence of a sleep.'
        elif target.endswith('Inode::extension'):
            evidence='The inotify watch-map guard covers retrieval of the inode extension (inotify.rs:160,174,214; fs_apis/inode_ext.rs). This is a separate accessor obligation from the confirmed fs()/ino()/sb() calls. No concrete extension-to-might_sleep path was recovered.'
        elif 'AnyNetworkDevice::' in target:
            evidence='new_virtio acquires the network device SpinLock for mac_addr or for the DeviceAccess::with callback (net/iface/init.rs:111,118-123). The callback reads capabilities. These device metadata methods need a non-sleeping bound; no concrete sleeping implementation was established.'
        elif 'SocketOption::as_any' in target:
            evidence='The socket option lock remains held during generated option downcasting. The reviewed macro implementations return self as &dyn Any / &mut dyn Any (net/socket/options/macros.rs:27-34); the call sites are at :56/:76 or in the listed option helper. This is an overly broad interface default, not evidence that these casts sleep.'
        elif target.endswith('SetIpLevelOption::set_hdrincl'):
            evidence='The datagram/stream option lock covers options.ip.set_option (ip/datagram/mod.rs:286; ip/stream/mod.rs:748). It may call the SetIpLevelOption setter (ip/options.rs:133-134). The general interface has no effect promise; the warning needs a setter-bound decision.'
        elif target.endswith('MultiWrite::sum_lens'):
            evidence='The state lock is live while evaluating writer.sum_lens (vsock/transport/connection/recv.rs:44-47 or ip/stream/mod.rs:356). The reviewed VmWriter implementations only total avail lengths (util/iovec.rs:323,348), and copy-to-userspace occurs after release. sum_lens needs a separate bound from the possibly faulting write operation.'
        elif target.endswith('Clock::read_time'):
            evidence='TimerGuard or the expired-timer queue SpinLock is live at this clock read (time/core/timer.rs:114,158,238; procfs stat.rs:203). Current clock implementations use counters/time reads and spin guards (time/clocks/system_wide.rs:143-181). Their initialization and non-sleeping contract must be checked; default may-sleep is not a concrete witness.'
        elif target.endswith('LsmCapabilityHook::on_capable'):
            evidence='set_raw_rlimit holds its SpinLock while calling the LSM hook (process/rlimit.rs:156-163). The current capability module checks credentials (security/lsm/modules/capability.rs:28). The extensible hook interface needs an atomic-safe bound or a caller locking change; no new concrete sleep was established.'
        else:
            raise RuntimeError('Unreviewed top-60 row: '+str((src,target)))
        concrete=join_by.get(key,{}).get('chain',[])
        if category=='real hazard':assert concrete and concrete[-1].split('@@')[0].endswith('atomic_mode::might_sleep')
        reviewed.append(dict(r,rank=len(reviewed)+1,category=category,evidence=evidence,covered_instance_sites=counts[key],join_chain=concrete,join_chain_feasible=category=='real hazard',chain_note='The declared chain ends at an interface bound. A join chain, if present, is not a feasible trace unless separately confirmed.'))
    write_json(OUT/'triage.json',dict(revision='b995536e38d08dd850ff82ef6146aa8e63cbba47',selection='First 60 distinct (definition, MIR block) in analyzer order; all instances of each selected site are covered by the same source review.',reviewed_source_sites=len(reviewed),covered_instance_sites=sum(r['covered_instance_sites'] for r in reviewed),counts=dict(co.Counter(r['category'] for r in reviewed)),rows=reviewed))

    inventory={s['id']:s for s in read_json(HERE.parent/'ctx-effects/results/once-inventory.json.gz')}
    results={}
    for variant in ('join','declared'):
        residual=[]
        for r in read_json(OUT/f'{variant}-readers.json.gz'):
            if r['discharged']:continue
            g=r['global_'];s=inventory[g]
            if 'CpuLocal' in s['type'] or 'CPU_LOCAL_STORAGES' in g:
                cause='per-CPU';note='Facts lack CPU identity and the all-CPU initialization loop / no-AP predicate. See system_wide.rs:202-226 and ostd/cpu/local/mod.rs:204-256.'
            elif any(x in g for x in ('::iommu::','::acpi::','::unaccepted::','::APIC_TYPE')):
                cause='hardware predicates';note='Read/initialization ordering depends on hardware detection, successful register setup, APIC selection or confidential-VM predicates; those predicates are absent from the abstraction.'
            elif g in ('aster_console::COMPONENT','aster_input::COMPONENT','aster_network::COMPONENT'):
                cause='Result-path';note='Component init propagates helper Results with ? before publishing COMPONENT. The implementation currently returns Ok on the reviewed helper path, but successful discriminants are not proved; component::match_and_call logs Err and continues.'
            elif any(x in g for x in ('IRQ_CHIP','IPI_IRQ','IPI_SENDER','GLOBAL_IDT','USER_PAGE_FAULT_HANDLER','RCU_MONITOR','IO_PORT_ALLOCATOR','GLOBAL_ISA_EXTENSIONS','KERNEL_PAGE_TABLE')):
                cause='early IRQ/abort paths';note='Recovered early lifecycle/abort paths or zero-init library contracts reach this reader before a global guarantee. IPI and fault paths have availability/target predicates (ostd/mm/tlb.rs:47,103; power.rs:116) not represented here. This is not a confirmed early-use bug.'
            elif r['unreachable']:
                cause='still-imprecise dispatch';note='No complete recovered entry-to-reader path, or no instantiated representation of the original site; treated as uncovered, never vacuously discharged.'
            elif any(x in g for x in ('VT_MANAGER','KEYMAPS','KERNEL_SYS_NODE_ROOT','TASKLESS','JIFFIES_TIMER_MANAGER','VDSO','ENTROPY_DEVICE_TABLE','aster_virtio::device::socket::COMPONENT','EXTENDED_DEVICE_ID_ALLOCATOR','INIT_PROC_ARGS')):
                cause='lazy/conditional init';note='Initialization is lazy, conditional on device/subsystem setup, or mediated by inventory/parameters. Existence of an initializer is not a must fact for every recovered entry.'
            else:
                cause='still-imprecise dispatch';note='Per-method receiver joins, lifecycle/registration reachability, or method-bound entry facts lose the required happens-before relationship; no global first-use bug was established.'
            residual.append(dict(r,cause=cause,review=note,initializer_spans=[x['span'] for x in s['initializers']]))
        results[variant]=dict(counts=dict(co.Counter(r['cause'] for r in residual)),rows=residual)
    write_json(OUT/'init-residuals.json',dict(classification='One primary investigation cause per residual original reader; source-reviewed families, not proofs of infeasibility. Multiple causes can coexist.',variants=results))
    print('reviewed',len(reviewed),'source sites; init residuals', {v:sum(x['counts'].values()) for v,x in results.items()})
if __name__=='__main__':main()
