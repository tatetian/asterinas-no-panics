;; Tag 0: NoPanic(DefId(9:6193 ~ ostd[0e74]::sync::rwmutex::{impl#1}::write), MightPanic(NoMIRAvailable)) at 88:27: 88:47
;; Tag 1: NoPanic(DefId(9:6306 ~ ostd[0e74]::sync::spin::{impl#2}::lock), MightPanic(NoMIRAvailable)) at 90:28: 90:52
;; Tag 2: Call at 90:28: 90:52
;; Tag 3: NoPanic(DefId(9:6334 ~ ostd[0e74]::sync::spin::{impl#8}::deref_mut), MightPanic(NoMIRAvailable)) at 90:28: 90:60
;; Tag 4: NoPanic(DefId(43:9 ~ id_alloc[8257]::{impl#0}::alloc), MightPanic(NoMIRAvailable)) at 90:28: 90:60
;; Tag 5: Call at 90:28: 90:60 (ESpan { span: /root/Workspace/asterinas-no-panic/no-panic/prototypes/complete-ipc/specs/stoic-ostd-specs/src/lib.rs:217:91: 217:99 (#0), base: None })
;; Tag 6: NoPanic(DefId(61:1104 ~ aster_util[41d3]::ranged_integer::{impl#60}::new), MightPanic(NoMIRAvailable)) at 94:18: 94:43
;; Tag 7: Call at 94:18: 94:43 (ESpan { span: /root/Workspace/asterinas-no-panic/no-panic/prototypes/complete-ipc/specs/stoic-ostd-specs/src/lib.rs:124:62: 124:70 (#0), base: None })
;; Tag 8: Call at 94:18: 94:43 (ESpan { span: /root/Workspace/asterinas-no-panic/no-panic/prototypes/complete-ipc/specs/stoic-ostd-specs/src/lib.rs:124:74: 124:82 (#0), base: None })
;; Tag 9: NoPanic(DefId(1:4810 ~ core[c3cc]::ops::function::FnOnce::call_once), MightPanic(NotInCallGraph)) at 96:28: 96:45
;; Tag 10: NoPanic(DefId(9:6245 ~ ostd[0e74]::sync::rwmutex::{impl#16}::deref_mut), MightPanic(NoMIRAvailable)) at 103:9: 103:35
;; Tag 11: NoPanic(DefId(3:3532 ~ alloc[95af]::collections::btree::map::{impl#20}::insert), MightPanic(Transitive)) at 103:9: 103:35
;; Tag 12: NoPanic(DefId(9:6306 ~ ostd[0e74]::sync::spin::{impl#2}::lock), MightPanic(NoMIRAvailable)) at 99:17: 99:41
;; Tag 13: Call at 99:17: 99:41
;; Tag 14: NoPanic(DefId(9:6334 ~ ostd[0e74]::sync::spin::{impl#8}::deref_mut), MightPanic(NoMIRAvailable)) at 99:17: 99:65
;; Tag 15: NoPanic(DefId(61:1106 ~ aster_util[41d3]::ranged_integer::{impl#60}::get), MightPanic(NoMIRAvailable)) at 99:47: 99:55
;; Tag 16: NoPanic(DefId(43:12 ~ id_alloc[8257]::{impl#0}::free), MightPanic(NoMIRAvailable)) at 99:17: 99:65
;; Tag 17: Call at 99:17: 99:65 (ESpan { span: /root/Workspace/asterinas-no-panic/no-panic/prototypes/complete-ipc/specs/stoic-ostd-specs/src/lib.rs:223:81: 223:89 (#0), base: None })
;; Tag 18: Call at 99:17: 99:65 (ESpan { span: /root/Workspace/asterinas-no-panic/no-panic/prototypes/complete-ipc/specs/stoic-ostd-specs/src/lib.rs:223:39: 223:51 (#0), base: None })
;; Tag 19: Call at 99:17: 99:65 (ESpan { span: /root/Workspace/asterinas-no-panic/no-panic/prototypes/complete-ipc/specs/stoic-ostd-specs/src/lib.rs:223:55: 223:69 (#0), base: None })
;; Tag 20: NoPanic(DefId(0:1974 ~ aster_core[9fb1]::error::{impl#0}::new), MightPanic(Transitive)) at 203:9: 203:64

(datatype (Adt0 0) ((mkadt0$0 ((fld0$0 int)))))
(datatype (Adt1 0) ((mkadt1$0 ((fld1$0 int) (fld1$1 int) (fld1$2 bool)))))
(datatype (Adt2 0) ((mkadt2$0 ((fld2$0 bool)))))
(datatype (Adt3 0) ((mkadt3$0 ((fld3$0 bool)))))
(qualif EqTrue ((a0 bool)) (a0))
(qualif EqFalse ((a0 bool)) ((not a0)))
(qualif EqZero ((a0 int)) ((= a0 0)))
(qualif GtZero ((a0 int)) ((> a0 0)))
(qualif GeZero ((a0 int)) ((>= a0 0)))
(qualif LtZero ((a0 int)) ((< a0 0)))
(qualif LeZero ((a0 int)) ((<= a0 0)))
(qualif Eq ((a0 int) (a1 int)) ((= a0 a1)))
(qualif Gt ((a0 int) (a1 int)) ((> a0 a1)))
(qualif Ge ((a0 int) (a1 int)) ((>= a0 a1)))
(qualif Lt ((a0 int) (a1 int)) ((< a0 a1)))
(qualif Le ((a0 int) (a1 int)) ((<= a0 a1)))
(qualif Le1 ((a0 int) (a1 int)) ((<= a0 (- a1 1))))
(constant c0 bool)  ;; alias reft: <(F) as FnOnce<(RangedU32<Leaf(1), AliasConst(anon {constant#1}[...])>,)>>::no_panic
(constant c1 bool)  ;; alias reft: <({b0. F[b0] | $k15(b0) }) as FnOnce<({b1. RangedU32<Leaf(1), Leaf(2147483647)>[b1] | $k16(b1.0) },)>>::no_panic
(constant gt (func 1 (@(0) @(0) ) bool))
(constant ge (func 1 (@(0) @(0) ) bool))
(constant lt (func 1 (@(0) @(0) ) bool))
(constant le (func 1 (@(0) @(0) ) bool))
(var $k12 (int int) :self 0)
(var $k13 (int int bool int int) :self 3)
(var $k14 (int int bool int int) :self 3)
(var $k20 (int int int int bool bool int int bool int) :self 0)
(var $k26 (int int bool int int int int bool bool int int bool) :self 3)
(var $k27 (int int bool int int int int bool bool int int bool) :self 3)
(var $k4 (bool int int int int bool bool) :self 0)
(var $k6 (int int bool bool int int int int bool bool) :self 3)

(constraint
 (forall ((a0 (Adt0)) ((true)))
  (forall ((a1 int) ((true)))
   (forall ((_$ int) (and((<= 1 (fld0$0 a0))) ((<= (fld0$0 a0) 2147483647))))
    (and
     (tag ((=> (c0 ) true)) "0")
     ($k12 (fld0$0 a0) a1)
     (tag ((=> (c0 ) true)) "1")
     (forall ((a2 (Adt1)) ((true)))
      (forall ((_$ int) ((= a2 (mkadt1$0 (+ (fld0$0 a0) 1) 1 false))))
       ($k13 (fld1$0 a2) (fld1$1 a2) (fld1$2 a2) (fld0$0 a0) a1)))
     (forall ((a3 (Adt1)) ((true)))
      (forall ((_$ int) ($k13 (fld1$0 a3) (fld1$1 a3) (fld1$2 a3) (fld0$0 a0) a1))
       (tag ((= a3 (mkadt1$0 (+ (fld0$0 a0) 1) 1 false))) "2")))
     (tag ((=> (c0 ) true)) "3")
     (forall ((a4 (Adt1)) ((true)))
      (forall ((_$ int) ($k13 (fld1$0 a4) (fld1$1 a4) (fld1$2 a4) (fld0$0 a0) a1))
       ($k14 (fld1$0 a4) (fld1$1 a4) (fld1$2 a4) (fld0$0 a0) a1)))
     (forall ((a5 (Adt1)) ((true)))
      (forall ((_$ int) ($k14 (fld1$0 a5) (fld1$1 a5) (fld1$2 a5) (fld0$0 a0) a1))
       ($k13 (fld1$0 a5) (fld1$1 a5) (fld1$2 a5) (fld0$0 a0) a1)))
     (forall ((a6 (Adt1)) ((true)))
      (forall ((_$ int) ($k14 (fld1$0 a6) (fld1$1 a6) (fld1$2 a6) (fld0$0 a0) a1))
       (and
        (tag ((=> (c0 ) true)) "4")
        (tag ((not (fld1$2 a6))) "5")
        (forall ((a7 (Adt2)) ((true)))
         (and
          (forall ((_$ int) ((= a7 (mkadt2$0 true))))
           (forall ((a8 int) ((true)))
            (forall ((_$ int) (and((<= (fld1$1 a6) a8)) ((< a8 (fld1$0 a6)))))
             (forall ((_$ int) ((>= a8 0)))
              (forall ((_$ int) ((<= a8 18446744073709551615)))
               (forall ((a9 int) ((true)))
                (forall ((_$ int) ((>= a9 0)))
                 (forall ((_$ int) ((<= a9 4294967295)))
                  (forall ((_$ int) ((=> (<= a8 4294967295) (= a9 a8))))
                   (and
                    (tag ((=> (c0 ) true)) "6")
                    (and
                     (tag ((<= 1 a9)) "7")
                     (tag ((<= a9 2147483647)) "8"))
                    (forall ((_$ int) (and((<= 1 a9)) ((<= a9 2147483647))))
                     (and
                      (tag ((=> (c0 ) (or (c1 ) false))) "9")
                      (forall ((a10 (Adt3)) ((true)))
                       (and
                        (forall ((_$ int) ((= a10 (mkadt3$0 true))))
                         (forall ((a11 int) ((true)))
                          (and
                           (tag ((=> (c0 ) true)) "10")
                           (forall ((_$ int) ($k12 (fld0$0 a0) a1))
                            ($k20 (fld0$0 a0) a1 (fld1$0 a6) (fld1$1 a6) (fld1$2 a6) (fld2$0 a7) a8 a9 (fld3$0 a10) a11))
                           (forall ((_$ int) ($k20 (fld0$0 a0) a1 (fld1$0 a6) (fld1$1 a6) (fld1$2 a6) (fld2$0 a7) a8 a9 (fld3$0 a10) a11))
                            ($k12 (fld0$0 a0) a1))
                           (forall ((_$ int) ($k20 (fld0$0 a0) a1 (fld1$0 a6) (fld1$1 a6) (fld1$2 a6) (fld2$0 a7) a8 a9 (fld3$0 a10) a11))
                            (tag ((=> (c0 ) true)) "11")))))
                        (forall ((_$ int) ((= a10 (mkadt3$0 false))))
                         (and
                          (tag ((=> (c0 ) true)) "12")
                          (forall ((a12 (Adt1)) ((true)))
                           (forall ((_$ int) ((= a12 (mkadt1$0 (+ (fld0$0 a0) 1) 1 false))))
                            ($k26 (fld1$0 a12) (fld1$1 a12) (fld1$2 a12) (fld0$0 a0) a1 (fld1$0 a6) (fld1$1 a6) (fld1$2 a6) (fld2$0 a7) a8 a9 (fld3$0 a10))))
                          (forall ((a13 (Adt1)) ((true)))
                           (forall ((_$ int) ($k26 (fld1$0 a13) (fld1$1 a13) (fld1$2 a13) (fld0$0 a0) a1 (fld1$0 a6) (fld1$1 a6) (fld1$2 a6) (fld2$0 a7) a8 a9 (fld3$0 a10)))
                            (tag ((= a13 (mkadt1$0 (+ (fld0$0 a0) 1) 1 false))) "13")))
                          (tag ((=> (c0 ) true)) "14")
                          (forall ((a14 (Adt1)) ((true)))
                           (forall ((_$ int) ($k26 (fld1$0 a14) (fld1$1 a14) (fld1$2 a14) (fld0$0 a0) a1 (fld1$0 a6) (fld1$1 a6) (fld1$2 a6) (fld2$0 a7) a8 a9 (fld3$0 a10)))
                            ($k27 (fld1$0 a14) (fld1$1 a14) (fld1$2 a14) (fld0$0 a0) a1 (fld1$0 a6) (fld1$1 a6) (fld1$2 a6) (fld2$0 a7) a8 a9 (fld3$0 a10))))
                          (forall ((a15 (Adt1)) ((true)))
                           (forall ((_$ int) ($k27 (fld1$0 a15) (fld1$1 a15) (fld1$2 a15) (fld0$0 a0) a1 (fld1$0 a6) (fld1$1 a6) (fld1$2 a6) (fld2$0 a7) a8 a9 (fld3$0 a10)))
                            ($k26 (fld1$0 a15) (fld1$1 a15) (fld1$2 a15) (fld0$0 a0) a1 (fld1$0 a6) (fld1$1 a6) (fld1$2 a6) (fld2$0 a7) a8 a9 (fld3$0 a10))))
                          (tag ((=> (c0 ) true)) "15")
                          (forall ((_$ int) (true))
                           (forall ((_$ int) (true))
                            (forall ((a16 (Adt1)) ((true)))
                             (forall ((_$ int) ($k27 (fld1$0 a16) (fld1$1 a16) (fld1$2 a16) (fld0$0 a0) a1 (fld1$0 a6) (fld1$1 a6) (fld1$2 a6) (fld2$0 a7) a8 a9 (fld3$0 a10)))
                              (and
                               (tag ((=> (c0 ) true)) "16")
                               (tag ((not (fld1$2 a16))) "17")
                               (and
                                (tag ((<= (fld1$1 a16) a9)) "18")
                                (tag ((< a9 (fld1$0 a16))) "19"))
                               (forall ((_$ int) ($k12 (fld0$0 a0) a1))
                                ($k4 true (fld0$0 a0) a1 (fld1$0 a6) (fld1$1 a6) (fld1$2 a6) (fld2$0 a7)))
                               (forall ((_$ int) ($k4 true (fld0$0 a0) a1 (fld1$0 a6) (fld1$1 a6) (fld1$2 a6) (fld2$0 a7)))
                                ($k12 (fld0$0 a0) a1))
                               (forall ((a17 (Adt1)) ((true)))
                                (forall ((_$ int) ($k14 (fld1$0 a17) (fld1$1 a17) (fld1$2 a17) (fld0$0 a0) a1))
                                 ($k6 (fld1$0 a17) (fld1$1 a17) (fld1$2 a17) true (fld0$0 a0) a1 (fld1$0 a6) (fld1$1 a6) (fld1$2 a6) (fld2$0 a7))))
                               (forall ((a18 (Adt1)) ((true)))
                                (forall ((_$ int) ($k6 (fld1$0 a18) (fld1$1 a18) (fld1$2 a18) true (fld0$0 a0) a1 (fld1$0 a6) (fld1$1 a6) (fld1$2 a6) (fld2$0 a7)))
                                 ($k14 (fld1$0 a18) (fld1$1 a18) (fld1$2 a18) (fld0$0 a0) a1))))))))))))))))))))))))
          (forall ((_$ int) ((= a7 (mkadt2$0 false))))
           (and
            (tag ((=> (c0 ) true)) "20")
            (forall ((_$ int) ($k12 (fld0$0 a0) a1))
             ($k4 false (fld0$0 a0) a1 (fld1$0 a6) (fld1$1 a6) (fld1$2 a6) (fld2$0 a7)))
            (forall ((_$ int) ($k4 false (fld0$0 a0) a1 (fld1$0 a6) (fld1$1 a6) (fld1$2 a6) (fld2$0 a7)))
             ($k12 (fld0$0 a0) a1))
            (forall ((a19 (Adt1)) ((true)))
             (forall ((_$ int) ($k14 (fld1$0 a19) (fld1$1 a19) (fld1$2 a19) (fld0$0 a0) a1))
              ($k6 (fld1$0 a19) (fld1$1 a19) (fld1$2 a19) false (fld0$0 a0) a1 (fld1$0 a6) (fld1$1 a6) (fld1$2 a6) (fld2$0 a7))))
            (forall ((a20 (Adt1)) ((true)))
             (forall ((_$ int) ($k6 (fld1$0 a20) (fld1$1 a20) (fld1$2 a20) false (fld0$0 a0) a1 (fld1$0 a6) (fld1$1 a6) (fld1$2 a6) (fld2$0 a7)))
              ($k14 (fld1$0 a20) (fld1$1 a20) (fld1$2 a20) (fld0$0 a0) a1)))))))))))))))

