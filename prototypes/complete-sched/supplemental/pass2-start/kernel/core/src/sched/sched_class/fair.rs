// SPDX-License-Identifier: MPL-2.0

use alloc::collections::BinaryHeap;
use core::{
    cmp::{self, Reverse},
    sync::atomic::{AtomicU64, Ordering},
};

use ostd::{
    cpu::{CpuId, num_cpus},
    sync::SpinLock,
    task::scheduler::{EnqueueFlags, UpdateFlags},
};

use super::{
    CurrentRuntime, SchedAttr, SchedClassRq,
    time::{base_slice_clocks, min_period_clocks},
};
use crate::sched::nice::Nice;

const WEIGHT_0: u64 = 1024;

const HAS_PENDING: u64 = 1 << (u64::BITS - 1);

#[cfg_attr(flux, flux::sig(fn(Nice) -> u64{w: 0 < w && w < 9223372036854775808}))]
pub(crate) const fn nice_to_weight(nice: Nice) -> u64 {
    // Calculated by the formula below:
    //
    //     weight = 1024 * 1.25^(-nice)
    //
    // We propose that every increment of the nice value results
    // in 12.5% change of the CPU load weight.
    let nice_to_weight: [u64; 40] = [
        88817, 71054, 56843, 45474, 36379, 29103, 23283, 18626, 14901, 11920, 9536, 7629, 6103,
        4882, 3906, 3125, 2500, 2000, 1600, 1280, 1024, 819, 655, 524, 419, 335, 268, 214, 171,
        137, 109, 87, 70, 56, 45, 36, 28, 23, 18, 14,
    ];

    nice_to_weight[(nice.value().get() + 20) as usize]
}

/// The scheduling entity for the FAIR scheduling class.
///
/// The structure contains a significant indicator: `vruntime`.
///
/// # `vruntime`
///
/// The vruntime (virtual runtime) is calculated by the formula:
///
///     vruntime += runtime_delta * WEIGHT_0 / weight
///
/// and a thread with a lower vruntime gains a greater privilege to be
/// scheduled, making the whole run queue balanced on vruntime (thus FAIR).
///
/// # Scheduling periods
///
/// Scheduling periods are designed to calculate the time slice for each threads.
///
/// The time slice for each threads is calculated by the formula:
///
///     time_slice = period * weight / total_weight
///
/// where `total_weight` is the sum of all weights in the run queue including
/// the current thread and [`period`](FairClassRq::period) is calculated
/// regarding the number of running threads.
///
/// When a thread meets the condition below, it will be preempted to the
/// run queue. See [`FairClassRq::update_current`] for more details.
///
///     period_delta > time_slice
///         || vruntime > rq_min_vruntime + normalized_time_slice
///
/// # The weight update process
///
/// The weight of a thread can be updated by the `sched_setattr` syscall series in
/// any thread. This makes it difficult to re-evaluate the data of its run queue
/// instantly after the update without a direct backward reference (which is
/// impossible to be represented in safe Rust).
///
/// To handle this problem, we use a `pending_weight` field to store the new weight.
/// When the thread is scheduled within the run queue, we will check if the weight
/// needs to be updated since both the old and new weights are needed for re-evaluation.
///
/// To indicate whether the weight needs to be updated, we pack the `weight` field
/// with a bit flag `HAS_PENDING`. When accessing the `weight` field:
///
/// - If the weight does not need to be updated (i.e., `weight & HAS_PENDING == 0`),
///   we simply return the weight.
/// - If the weight needs to be updated (i.e., `weight & HAS_PENDING != 0`), we try to
///   store the new weight into the `weight` field, which shouldn't take too much time
///   since the update frequency is usually relatively low.
/// - After a successful update, we re-evaluate the data of the run queue.
///
/// Most of the time, this mechanism allows the access to the weight lock-free and
/// ensures that only one load is needed.

pub(crate) struct FairAttr {
    // Updates to the `weight` field must be serialized with the `pending_weight` lock.
    #[cfg_attr(flux, flux::field(AtomicU64[|v| (0 < v && v < 9223372036854775808) || v > 9223372036854775808]))]
    weight: AtomicU64,
    pending_weight: SpinLock<FairWeight>,
    #[cfg_attr(flux, flux::field(AtomicU64[|v| true]))]
    vruntime: AtomicU64,
}

impl FairAttr {
    pub(crate) fn new(nice: Nice) -> Self {
        let weight = nice_to_weight(nice);
        FairAttr {
            weight: AtomicU64::from(weight),
            pending_weight: SpinLock::new(FairWeight(weight)),
            vruntime: AtomicU64::new(0),
        }
    }

    pub(crate) fn update(&self, nice: Nice) {
        let mut pending_weight = self.pending_weight.lock();
        *pending_weight = FairWeight(nice_to_weight(nice));
        let weight = self.weight.load(Ordering::Relaxed);
        let flagged = if weight < HAS_PENDING {
            weight + HAS_PENDING
        } else {
            weight
        };
        self.weight.store(flagged, Ordering::Relaxed);
    }

    #[cfg_attr(flux, flux::sig(fn(&Self, u64, u64{w: w > 0}) -> u64))]
    fn update_vruntime(&self, delta: u64, weight: u64) -> u64 {
        let delta = delta * WEIGHT_0 / weight;
        self.vruntime.fetch_add(delta, Ordering::Relaxed) + delta
    }

    #[cfg_attr(flux, flux::sig(fn(&Self) -> (u64{w: 0 < w && w < 9223372036854775808}, u64{w: 0 < w && w < 9223372036854775808})))]
    fn fetch_weight(&self) -> (u64, u64) {
        // Synchronization is done via the `pending_weight` lock. Therefore, no additional ordering
        // is required to access the atomic variable.
        let weight = self.weight.load(Ordering::Relaxed);
        if weight < HAS_PENDING {
            return (weight, weight);
        }

        let new_weight = {
            // `pending_weight` always stores the latest weight.
            let pending_weight = self.pending_weight.lock();
            self.weight.store(pending_weight.0, Ordering::Relaxed);
            pending_weight.0
        };
        let old_weight = weight - HAS_PENDING;

        // The `vruntime` field is an accumulated value, and we don't update
        // it here.

        (old_weight, new_weight)
    }
}

/// The wrapper for threads in the FAIR run queue.
///
/// This structure is used to provide the capability for keying in the
/// run queue implemented by `BTreeSet` in the `FairClassRq`.
struct FairQueueItem(super::SchedEntity, u64);

impl core::fmt::Debug for FairQueueItem {
    fn fmt(&self, f: &mut core::fmt::Formatter<'_>) -> core::fmt::Result {
        write!(f, "{:?}", self.key())
    }
}

impl FairQueueItem {
    fn key(&self) -> u64 {
        self.1
    }
}

impl PartialEq for FairQueueItem {
    fn eq(&self, other: &Self) -> bool {
        self.key().eq(&other.key())
    }
}

impl Eq for FairQueueItem {}

impl PartialOrd for FairQueueItem {
    fn partial_cmp(&self, other: &Self) -> Option<cmp::Ordering> {
        Some(self.cmp(other))
    }
}

impl Ord for FairQueueItem {
    fn cmp(&self, other: &Self) -> cmp::Ordering {
        self.key().cmp(&other.key())
    }
}

/// The per-cpu run queue for the FAIR scheduling class.
///
/// See [`FairAttr`] for the explanation of vruntimes and scheduling periods.
///
/// The structure contains a `BTreeSet` to store the threads in the run queue to
/// ensure the efficiency for finding next-to-run threads.

pub(super) struct FairClassRq {
    cpu: CpuId,
    /// The ready-to-run threads.
    entities: BinaryHeap<Reverse<FairQueueItem>>,
    /// The minimum of vruntime in the run queue. Serves as the initial
    /// value of newly-enqueued threads.
    min_vruntime: u64,
    total_weight: u64,
}

impl FairClassRq {
    pub(crate) fn new(cpu: CpuId) -> Self {
        Self {
            cpu,
            entities: BinaryHeap::new(),
            min_vruntime: 0,
            total_weight: 0,
        }
    }

    /// The scheduling period is calculated as the maximum of the following two values:
    ///
    /// 1. The minimum period value, defined by [`min_period_clocks`].
    /// 2. `period = min_granularity * n` where
    ///    `min_granularity = log2(1 + num_cpus) * base_slice_clocks`, and `n` is the number of
    ///    runnable threads (including the current running thread).
    ///
    /// The formula is chosen by 3 principles:
    ///
    /// 1. The scheduling period should reflect the running threads and CPUs;
    /// 2. The scheduling period should not be too low to limit the overhead of context switching;
    /// 3. The scheduling period should not be too high to ensure the scheduling latency
    ///    & responsiveness.
    fn period(&self) -> u64 {
        let base_slice_clks = base_slice_clocks();
        let min_period_clks = min_period_clocks();

        // `+ 1` means including the current running thread.
        let period_single_cpu =
            (base_slice_clks * (self.entities.len() + 1) as u64).max(min_period_clks);
        period_single_cpu * u64::from((1 + num_cpus()).ilog2())
    }

    /// The virtual time slice for each thread in the run queue, measured in vruntime clocks.
    fn vtime_slice(&self) -> u64 {
        self.period() / (self.entities.len() + 1) as u64
    }

    /// The time slice for each thread in the run queue, measured in sched clocks.
    #[cfg_attr(flux, flux::sig(fn(&Self, u64{w: w > 0}) -> u64))]
    fn time_slice(&self, cur_weight: u64) -> u64 {
        (u128::from(self.period()) * u128::from(cur_weight)
            / (u128::from(self.total_weight) + u128::from(cur_weight))) as u64
    }
}

impl SchedClassRq for FairClassRq {
    fn enqueue(&mut self, entity: super::SchedEntity, flags: Option<EnqueueFlags>) {
        let fair_attr = &entity.1.sched_attr().fair;
        let vruntime = match flags {
            Some(EnqueueFlags::Spawn) => self.min_vruntime + self.vtime_slice(),
            _ => self.min_vruntime,
        };
        let (_old_weight, weight) = fair_attr.fetch_weight();

        let vruntime = fair_attr
            .vruntime
            .fetch_max(vruntime, Ordering::Relaxed)
            .max(vruntime);

        self.total_weight += weight;
        self.entities.push(Reverse(FairQueueItem(entity, vruntime)));
    }

    fn len(&self) -> usize {
        self.entities.len()
    }

    fn is_empty(&self) -> bool {
        self.entities.is_empty()
    }

    fn pick_next(&mut self) -> Option<super::SchedEntity> {
        let Reverse(FairQueueItem(entity, _)) = self.entities.pop()?;

        let sched_attr = entity.1.sched_attr();
        let (old_weight, _weight) = sched_attr.fair.fetch_weight();
        // Equals to:
        //
        // self.total_weight = self.total_weight + weight - old_weight;
        // self.total_weight -= weight;
        self.total_weight -= old_weight;

        Some(entity)
    }

    fn update_current(
        &mut self,
        rt: &CurrentRuntime,
        attr: &SchedAttr,
        flags: UpdateFlags,
    ) -> bool {
        match flags {
            UpdateFlags::Tick | UpdateFlags::Yield | UpdateFlags::Wait => {
                let (_old_weight, weight) = attr.fair.fetch_weight();
                let vruntime = attr.fair.update_vruntime(rt.delta, weight);
                let leftmost = self.entities.peek();
                self.min_vruntime = match leftmost {
                    Some(Reverse(leftmost)) => vruntime.min(leftmost.key()),
                    None => vruntime,
                };
                if leftmost.is_none() {
                    return false;
                }

                matches!(flags, UpdateFlags::Wait)
                    || rt.period_delta > self.time_slice(weight)
                    || vruntime > self.min_vruntime + self.vtime_slice()
            }
            UpdateFlags::Exit => !self.is_empty(),
        }
    }
}

impl core::fmt::Debug for FairAttr {
    fn fmt(&self, f: &mut core::fmt::Formatter<'_>) -> core::fmt::Result {
        f.debug_struct("FairAttr")
            .field("weight", &self.weight)
            .field("pending_weight", &self.pending_weight)
            .field("vruntime", &self.vruntime)
            .finish()
    }
}

impl core::fmt::Debug for FairClassRq {
    fn fmt(&self, f: &mut core::fmt::Formatter<'_>) -> core::fmt::Result {
        f.debug_struct("FairClassRq")
            .field("cpu", &self.cpu)
            .field("entities", &self.entities)
            .field("min_vruntime", &self.min_vruntime)
            .field("total_weight", &self.total_weight)
            .finish()
    }
}

struct FairWeight(#[cfg_attr(flux, flux::field(u64{w: 0 < w && w < 9223372036854775808}))] u64);
impl core::fmt::Debug for FairWeight {
    fn fmt(&self, f: &mut core::fmt::Formatter<'_>) -> core::fmt::Result {
        write!(f, "{:?}", self.0)
    }
}
