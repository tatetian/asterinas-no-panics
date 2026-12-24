// SPDX-License-Identifier: MPL-2.0

use core::sync::atomic::AtomicU8;

use int_to_c_enum::TryFromInt;
use ostd::sync::{LocalIrqDisabled, SpinLock, SpinLockGuard};

pub(crate) use super::real_time::{RealTimePolicy, RealTimePriority};
use crate::sched::nice::Nice;

/// The User-chosen scheduling policy.
///
/// The scheduling policies are specified by the user, usually through its priority.
#[derive(Clone, Copy, Eq, Ord, PartialOrd)]
pub(crate) enum SchedPolicy {
    #[expect(dead_code)]
    Stop,
    RealTime {
        rt_prio: RealTimePriority,
        rt_policy: RealTimePolicy,
    },
    Fair(Nice),
    Idle,
}

impl Default for SchedPolicy {
    fn default() -> Self {
        Self::Fair(Nice::default())
    }
}

/// The Linux scheduling policy code.
///
/// Reference: <https://elixir.bootlin.com/linux/v6.17.7/source/include/uapi/linux/sched.h#L112>.
#[repr(u32)]
#[derive(Clone, Copy, Eq, Ord, PartialEq, PartialOrd, TryFromInt)]
pub(crate) enum LinuxSchedPolicy {
    Normal = 0,
    Fifo = 1,
    RoundRobin = 2,
    Batch = 3, // Not supported.
    Iso = 4,   // Reserved but not implemented yet on Linux.
    Idle = 5,
    Deadline = 6, // Not supported.
    Ext = 7,      // Not supported.
}

/// Projects internal scheduling policies onto Linux's user-visible policy codes.
///
/// This projection is many-to-one: `Stop` is reported as `Fifo`, and the
/// kernel-only `Idle` policy is reported as `Normal`.
impl From<SchedPolicy> for LinuxSchedPolicy {
    fn from(policy: SchedPolicy) -> Self {
        match policy {
            SchedPolicy::Stop => LinuxSchedPolicy::Fifo,
            SchedPolicy::RealTime {
                rt_policy: RealTimePolicy::Fifo,
                ..
            } => LinuxSchedPolicy::Fifo,
            SchedPolicy::RealTime {
                rt_policy: RealTimePolicy::RoundRobin { .. },
                ..
            } => LinuxSchedPolicy::RoundRobin,
            SchedPolicy::Fair(_) | SchedPolicy::Idle => LinuxSchedPolicy::Normal,
        }
    }
}

#[repr(u8)]
#[derive(Clone, Copy, Eq, Ord, PartialEq, PartialOrd, TryFromInt)]
pub(super) enum SchedPolicyKind {
    Stop = 0,
    RealTime = 1,
    Fair = 2,
    Idle = 3,
}

impl SchedPolicy {
    pub(super) fn kind(&self) -> SchedPolicyKind {
        match self {
            SchedPolicy::Stop => SchedPolicyKind::Stop,
            SchedPolicy::RealTime { .. } => SchedPolicyKind::RealTime,
            SchedPolicy::Fair(_) => SchedPolicyKind::Fair,
            SchedPolicy::Idle => SchedPolicyKind::Idle,
        }
    }
}

// Keep this internal wrapper limited to the operations used by its callers.

pub(crate) struct AtomicSchedPolicyKind(
    #[cfg_attr(flux, flux::field(AtomicU8[|v| 0 <= v && v <= 3]))] AtomicU8,
);

impl AtomicSchedPolicyKind {
    pub(crate) fn new(value: SchedPolicyKind) -> Self {
        Self(AtomicU8::new(value as u8))
    }

    pub(crate) fn load(&self) -> SchedPolicyKind {
        match self.0.load(core::sync::atomic::Ordering::Relaxed) {
            0 => SchedPolicyKind::Stop,
            1 => SchedPolicyKind::RealTime,
            2 => SchedPolicyKind::Fair,
            3 => SchedPolicyKind::Idle,
            _ => unreachable!(),
        }
    }

    pub(crate) fn store(&self, value: SchedPolicyKind) {
        self.0
            .store(value as u8, core::sync::atomic::Ordering::Relaxed);
    }
}

impl From<SchedPolicyKind> for u8 {
    fn from(value: SchedPolicyKind) -> Self {
        value as _
    }
}

pub(super) struct SchedPolicyState {
    kind: AtomicSchedPolicyKind,
    policy: SpinLock<SchedPolicy>,
}

impl SchedPolicyState {
    pub(crate) fn new(policy: SchedPolicy) -> Self {
        Self {
            kind: AtomicSchedPolicyKind::new(policy.kind()),
            policy: SpinLock::new(policy),
        }
    }

    pub(crate) fn kind(&self) -> SchedPolicyKind {
        self.kind.load()
    }

    pub(crate) fn get(&self) -> SchedPolicy {
        *self.policy.disable_irq().lock()
    }

    #[cfg_attr(flux, flux::sig(fn(&Self, SchedPolicy, F)))]
    #[cfg_attr(flux, flux::no_panic_if(F::no_panic()))]
    pub(crate) fn set<F: FnOnce(SchedPolicy)>(&self, mut policy: SchedPolicy, update: F) {
        let mut this = self.policy.disable_irq().lock();

        // Keep the old base slice factor if the new policy doesn't specify one.
        if let (
            SchedPolicy::RealTime {
                rt_policy:
                    RealTimePolicy::RoundRobin {
                        base_slice_factor: slot,
                    },
                ..
            },
            SchedPolicy::RealTime {
                rt_prio,
                rt_policy: RealTimePolicy::RoundRobin { base_slice_factor },
            },
        ) = (*this, policy)
        {
            policy = SchedPolicy::RealTime {
                rt_prio,
                rt_policy: RealTimePolicy::RoundRobin {
                    base_slice_factor: slot.or(base_slice_factor),
                },
            };
        }

        update(policy);
        self.kind.store(policy.kind());
        *this = policy;
    }

    pub(super) fn lock_policy(&self) -> SpinLockGuard<'_, SchedPolicy, LocalIrqDisabled> {
        self.policy.disable_irq().lock()
    }
}

impl core::fmt::Debug for AtomicSchedPolicyKind {
    fn fmt(&self, f: &mut core::fmt::Formatter<'_>) -> core::fmt::Result {
        f.debug_tuple("AtomicSchedPolicyKind")
            .field(&self.0)
            .finish()
    }
}

impl core::fmt::Debug for SchedPolicyState {
    fn fmt(&self, f: &mut core::fmt::Formatter<'_>) -> core::fmt::Result {
        f.debug_struct("SchedPolicyState")
            .field("kind", &self.kind)
            .field("policy", &self.policy)
            .finish()
    }
}

impl core::fmt::Debug for SchedPolicy {
    fn fmt(&self, f: &mut core::fmt::Formatter<'_>) -> core::fmt::Result {
        match self {
            Self::Stop => f.write_str("Stop"),
            Self::RealTime { rt_prio, rt_policy } => f
                .debug_struct("RealTime")
                .field("rt_prio", rt_prio)
                .field("rt_policy", rt_policy)
                .finish(),
            Self::Fair(nice) => f.debug_tuple("Fair").field(nice).finish(),
            Self::Idle => f.write_str("Idle"),
        }
    }
}

impl core::fmt::Debug for LinuxSchedPolicy {
    fn fmt(&self, f: &mut core::fmt::Formatter<'_>) -> core::fmt::Result {
        f.write_str(match self {
            Self::Normal => "Normal",
            Self::Fifo => "Fifo",
            Self::RoundRobin => "RoundRobin",
            Self::Batch => "Batch",
            Self::Iso => "Iso",
            Self::Idle => "Idle",
            Self::Deadline => "Deadline",
            Self::Ext => "Ext",
        })
    }
}

impl core::fmt::Debug for SchedPolicyKind {
    fn fmt(&self, f: &mut core::fmt::Formatter<'_>) -> core::fmt::Result {
        f.write_str(match self {
            Self::Stop => "Stop",
            Self::RealTime => "RealTime",
            Self::Fair => "Fair",
            Self::Idle => "Idle",
        })
    }
}

impl PartialEq for SchedPolicy {
    fn eq(&self, other: &Self) -> bool {
        match (*self, *other) {
            (Self::Stop, Self::Stop) | (Self::Idle, Self::Idle) => true,
            (
                Self::RealTime {
                    rt_prio: a,
                    rt_policy: b,
                },
                Self::RealTime {
                    rt_prio: c,
                    rt_policy: d,
                },
            ) => a == c && b == d,
            (Self::Fair(a), Self::Fair(b)) => a == b,
            _ => false,
        }
    }
}
