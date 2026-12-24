;; Tag 0: NoPanic(DefId(61:1106 ~ aster_util[41d3]::ranged_integer::{impl#60}::get), MightPanic(NoMIRAvailable)) at 115:12: 115:20
;; Tag 1: NoPanic(DefId(61:1106 ~ aster_util[41d3]::ranged_integer::{impl#60}::get), MightPanic(NoMIRAvailable)) at 115:23: 115:40
;; Tag 2: NoPanic(DefId(9:6193 ~ ostd[0e74]::sync::rwmutex::{impl#1}::write), MightPanic(NoMIRAvailable)) at 119:27: 119:47
;; Tag 3: NoPanic(DefId(9:6306 ~ ostd[0e74]::sync::spin::{impl#2}::lock), MightPanic(NoMIRAvailable)) at 121:12: 123:20
;; Tag 4: Call at 121:12: 123:20
;; Tag 5: NoPanic(DefId(9:6334 ~ ostd[0e74]::sync::spin::{impl#8}::deref_mut), MightPanic(NoMIRAvailable)) at 121:12: 124:47
;; Tag 6: NoPanic(DefId(61:1106 ~ aster_util[41d3]::ranged_integer::{impl#60}::get), MightPanic(NoMIRAvailable)) at 124:29: 124:37
;; Tag 7: NoPanic(DefId(43:13 ~ id_alloc[8257]::{impl#0}::alloc_specific), MightPanic(NoMIRAvailable)) at 121:12: 124:47
;; Tag 8: Call at 121:12: 124:47 (ESpan { span: /root/Workspace/asterinas-no-panic/no-panic/prototypes/complete-ipc/specs/stoic-ostd-specs/src/lib.rs:220:43: 220:58 (#0), base: None })
;; Tag 9: NoPanic(DefId(1:11881 ~ core[c3cc]::option::{impl#0}::is_none), WillNotPanic) at 121:12: 125:23
;; Tag 10: NoPanic(DefId(1:4810 ~ core[c3cc]::ops::function::FnOnce::call_once), MightPanic(NotInCallGraph)) at 130:28: 130:45
;; Tag 11: NoPanic(DefId(9:6245 ~ ostd[0e74]::sync::rwmutex::{impl#16}::deref_mut), MightPanic(NoMIRAvailable)) at 137:9: 137:35
;; Tag 12: NoPanic(DefId(3:3532 ~ alloc[95af]::collections::btree::map::{impl#20}::insert), MightPanic(Transitive)) at 137:9: 137:35
;; Tag 13: NoPanic(DefId(9:6306 ~ ostd[0e74]::sync::spin::{impl#2}::lock), MightPanic(NoMIRAvailable)) at 133:17: 133:41
;; Tag 14: Call at 133:17: 133:41
;; Tag 15: NoPanic(DefId(9:6334 ~ ostd[0e74]::sync::spin::{impl#8}::deref_mut), MightPanic(NoMIRAvailable)) at 133:17: 133:65
;; Tag 16: NoPanic(DefId(61:1106 ~ aster_util[41d3]::ranged_integer::{impl#60}::get), MightPanic(NoMIRAvailable)) at 133:47: 133:55
;; Tag 17: NoPanic(DefId(43:12 ~ id_alloc[8257]::{impl#0}::free), MightPanic(NoMIRAvailable)) at 133:17: 133:65
;; Tag 18: Call at 133:17: 133:65 (ESpan { span: /root/Workspace/asterinas-no-panic/no-panic/prototypes/complete-ipc/specs/stoic-ostd-specs/src/lib.rs:223:81: 223:89 (#0), base: None })
;; Tag 19: Call at 133:17: 133:65 (ESpan { span: /root/Workspace/asterinas-no-panic/no-panic/prototypes/complete-ipc/specs/stoic-ostd-specs/src/lib.rs:223:39: 223:51 (#0), base: None })
;; Tag 20: Call at 133:17: 133:65 (ESpan { span: /root/Workspace/asterinas-no-panic/no-panic/prototypes/complete-ipc/specs/stoic-ostd-specs/src/lib.rs:223:55: 223:69 (#0), base: None })
;; Tag 21: NoPanic(DefId(0:1974 ~ aster_core[9fb1]::error::{impl#0}::new), MightPanic(Transitive)) at 203:9: 203:64
;; Tag 22: NoPanic(DefId(0:1974 ~ aster_core[9fb1]::error::{impl#0}::new), MightPanic(Transitive)) at 203:9: 203:64

(datatype (Adt0 0) ((mkadt0$0 ((fld0$0 int)))))
(datatype (Adt1 0) ((mkadt1$0 ((fld1$0 int)))))
(datatype (Adt2 0) ((mkadt2$0 ((fld2$0 int) (fld2$1 int) (fld2$2 bool)))))
(datatype (Adt3 0) ((mkadt3$0 ((fld3$0 bool)))))
(datatype (Adt4 0) ((mkadt4$0 ((fld4$0 bool)))))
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
(constant c1 bool)  ;; alias reft: <({b0. F[b0] | $k18(b0) }) as FnOnce<({b1. RangedU32<Leaf(1), Leaf(2147483647)>[b1] | $k19(b1.0) },)>>::no_panic
(constant gt (func 1 (@(0) @(0) ) bool))
(constant ge (func 1 (@(0) @(0) ) bool))
(constant lt (func 1 (@(0) @(0) ) bool))
(constant le (func 1 (@(0) @(0) ) bool))
(var $k14 (int int int) :self 0)
(var $k15 (int int bool int int int) :self 3)
(var $k16 (int int bool int int int) :self 3)
(var $k23 (int int int int int bool bool bool int) :self 0)
(var $k28 (int int bool int int int int int bool bool bool) :self 3)
(var $k29 (int int bool int int int int int bool bool bool) :self 3)
(var $k4 (int int int int int bool bool) :self 0)
(var $k5 (int int bool int int int int int bool bool) :self 3)

(constraint
 (forall ((a0 (Adt1)) ((true)))
  (forall ((a1 (Adt0)) ((true)))
   (forall ((_$ int) (and((<= 1 (fld0$0 a1))) ((<= (fld0$0 a1) 2147483647))))
    (forall ((a2 int) ((true)))
     (and
      (tag ((=> (c0 ) true)) "0")
      (forall ((_$ int) ((>= (fld0$0 a1) 0)))
       (forall ((_$ int) ((<= (fld0$0 a1) 4294967295)))
        (forall ((_$ int) (and((<= 1 (fld1$0 a0))) ((<= (fld1$0 a0) 2147483647))))
         (and
          (tag ((=> (c0 ) true)) "1")
          (forall ((_$ int) ((>= (fld1$0 a0) 0)))
           (forall ((_$ int) ((<= (fld1$0 a0) 4294967295)))
            (and
             (forall ((_$ int) ((not (> (fld0$0 a1) (fld1$0 a0)))))
              (and
               (tag ((=> (c0 ) true)) "2")
               ($k14 (fld1$0 a0) (fld0$0 a1) a2)
               (tag ((=> (c0 ) true)) "3")
               (forall ((a3 (Adt2)) ((true)))
                (forall ((_$ int) ((= a3 (mkadt2$0 (+ (fld1$0 a0) 1) 1 false))))
                 ($k15 (fld2$0 a3) (fld2$1 a3) (fld2$2 a3) (fld1$0 a0) (fld0$0 a1) a2)))
               (forall ((a4 (Adt2)) ((true)))
                (forall ((_$ int) ($k15 (fld2$0 a4) (fld2$1 a4) (fld2$2 a4) (fld1$0 a0) (fld0$0 a1) a2))
                 (tag ((= a4 (mkadt2$0 (+ (fld1$0 a0) 1) 1 false))) "4")))
               (tag ((=> (c0 ) true)) "5")
               (forall ((a5 (Adt2)) ((true)))
                (forall ((_$ int) ($k15 (fld2$0 a5) (fld2$1 a5) (fld2$2 a5) (fld1$0 a0) (fld0$0 a1) a2))
                 ($k16 (fld2$0 a5) (fld2$1 a5) (fld2$2 a5) (fld1$0 a0) (fld0$0 a1) a2)))
               (forall ((a6 (Adt2)) ((true)))
                (forall ((_$ int) ($k16 (fld2$0 a6) (fld2$1 a6) (fld2$2 a6) (fld1$0 a0) (fld0$0 a1) a2))
                 ($k15 (fld2$0 a6) (fld2$1 a6) (fld2$2 a6) (fld1$0 a0) (fld0$0 a1) a2)))
               (tag ((=> (c0 ) true)) "6")
               (forall ((_$ int) (true))
                (forall ((_$ int) (true))
                 (forall ((a7 (Adt2)) ((true)))
                  (forall ((_$ int) ($k16 (fld2$0 a7) (fld2$1 a7) (fld2$2 a7) (fld1$0 a0) (fld0$0 a1) a2))
                   (and
                    (tag ((=> (c0 ) true)) "7")
                    (tag ((< (fld0$0 a1) (fld2$0 a7))) "8")
                    (forall ((_$ int) (and((<= 0 (if (and (fld2$2 a7) (= (fld0$0 a1) 0)) 1 (fld2$1 a7)))) ((<= (if (and (fld2$2 a7) (= (fld0$0 a1) 0)) 1 (fld2$1 a7)) (fld2$0 a7))) ((<= (fld2$0 a7) 2147483648))))
                     (and
                      ($k16 (fld2$0 a7) (if (and (fld2$2 a7) (= (fld0$0 a1) 0)) 1 (fld2$1 a7)) false (fld1$0 a0) (fld0$0 a1) a2)
                      (forall ((a8 (Adt3)) ((true)))
                       (forall ((_$ int) ((=> (fld2$2 a7) (fld3$0 a8))))
                        (and
                         (tag ((=> (c0 ) true)) "9")
                         (forall ((_$ int) ((fld3$0 a8)))
                          (and
                           (tag ((=> (c0 ) (or (c1 ) false))) "10")
                           (forall ((a9 (Adt4)) ((true)))
                            (and
                             (forall ((_$ int) ((= a9 (mkadt4$0 true))))
                              (forall ((a10 int) ((true)))
                               (and
                                (tag ((=> (c0 ) true)) "11")
                                (forall ((_$ int) ($k14 (fld1$0 a0) (fld0$0 a1) a2))
                                 ($k23 (fld1$0 a0) (fld0$0 a1) a2 (fld2$0 a7) (fld2$1 a7) (fld2$2 a7) true (fld4$0 a9) a10))
                                (forall ((_$ int) ($k23 (fld1$0 a0) (fld0$0 a1) a2 (fld2$0 a7) (fld2$1 a7) (fld2$2 a7) true (fld4$0 a9) a10))
                                 ($k14 (fld1$0 a0) (fld0$0 a1) a2))
                                (forall ((_$ int) ($k23 (fld1$0 a0) (fld0$0 a1) a2 (fld2$0 a7) (fld2$1 a7) (fld2$2 a7) true (fld4$0 a9) a10))
                                 (tag ((=> (c0 ) true)) "12")))))
                             (forall ((_$ int) ((= a9 (mkadt4$0 false))))
                              (and
                               (tag ((=> (c0 ) true)) "13")
                               (forall ((a11 (Adt2)) ((true)))
                                (forall ((_$ int) ((= a11 (mkadt2$0 (+ (fld1$0 a0) 1) 1 false))))
                                 ($k28 (fld2$0 a11) (fld2$1 a11) (fld2$2 a11) (fld1$0 a0) (fld0$0 a1) a2 (fld2$0 a7) (fld2$1 a7) (fld2$2 a7) true (fld4$0 a9))))
                               (forall ((a12 (Adt2)) ((true)))
                                (forall ((_$ int) ($k28 (fld2$0 a12) (fld2$1 a12) (fld2$2 a12) (fld1$0 a0) (fld0$0 a1) a2 (fld2$0 a7) (fld2$1 a7) (fld2$2 a7) true (fld4$0 a9)))
                                 (tag ((= a12 (mkadt2$0 (+ (fld1$0 a0) 1) 1 false))) "14")))
                               (tag ((=> (c0 ) true)) "15")
                               (forall ((a13 (Adt2)) ((true)))
                                (forall ((_$ int) ($k28 (fld2$0 a13) (fld2$1 a13) (fld2$2 a13) (fld1$0 a0) (fld0$0 a1) a2 (fld2$0 a7) (fld2$1 a7) (fld2$2 a7) true (fld4$0 a9)))
                                 ($k29 (fld2$0 a13) (fld2$1 a13) (fld2$2 a13) (fld1$0 a0) (fld0$0 a1) a2 (fld2$0 a7) (fld2$1 a7) (fld2$2 a7) true (fld4$0 a9))))
                               (forall ((a14 (Adt2)) ((true)))
                                (forall ((_$ int) ($k29 (fld2$0 a14) (fld2$1 a14) (fld2$2 a14) (fld1$0 a0) (fld0$0 a1) a2 (fld2$0 a7) (fld2$1 a7) (fld2$2 a7) true (fld4$0 a9)))
                                 ($k28 (fld2$0 a14) (fld2$1 a14) (fld2$2 a14) (fld1$0 a0) (fld0$0 a1) a2 (fld2$0 a7) (fld2$1 a7) (fld2$2 a7) true (fld4$0 a9))))
                               (tag ((=> (c0 ) true)) "16")
                               (forall ((_$ int) (true))
                                (forall ((_$ int) (true))
                                 (forall ((a15 (Adt2)) ((true)))
                                  (forall ((_$ int) ($k29 (fld2$0 a15) (fld2$1 a15) (fld2$2 a15) (fld1$0 a0) (fld0$0 a1) a2 (fld2$0 a7) (fld2$1 a7) (fld2$2 a7) true (fld4$0 a9)))
                                   (and
                                    (tag ((=> (c0 ) true)) "17")
                                    (tag ((not (fld2$2 a15))) "18")
                                    (and
                                     (tag ((<= (fld2$1 a15) (fld0$0 a1))) "19")
                                     (tag ((< (fld0$0 a1) (fld2$0 a15))) "20"))
                                    (forall ((_$ int) ($k14 (fld1$0 a0) (fld0$0 a1) a2))
                                     ($k4 (fld1$0 a0) (fld0$0 a1) a2 (fld2$0 a7) (fld2$1 a7) (fld2$2 a7) true))
                                    (forall ((_$ int) ($k4 (fld1$0 a0) (fld0$0 a1) a2 (fld2$0 a7) (fld2$1 a7) (fld2$2 a7) true))
                                     ($k14 (fld1$0 a0) (fld0$0 a1) a2))
                                    (forall ((a16 (Adt2)) ((true)))
                                     (forall ((_$ int) ($k16 (fld2$0 a16) (fld2$1 a16) (fld2$2 a16) (fld1$0 a0) (fld0$0 a1) a2))
                                      ($k5 (fld2$0 a16) (fld2$1 a16) (fld2$2 a16) (fld1$0 a0) (fld0$0 a1) a2 (fld2$0 a7) (fld2$1 a7) (fld2$2 a7) true)))
                                    (forall ((a17 (Adt2)) ((true)))
                                     (forall ((_$ int) ($k5 (fld2$0 a17) (fld2$1 a17) (fld2$2 a17) (fld1$0 a0) (fld0$0 a1) a2 (fld2$0 a7) (fld2$1 a7) (fld2$2 a7) true))
                                      ($k16 (fld2$0 a17) (fld2$1 a17) (fld2$2 a17) (fld1$0 a0) (fld0$0 a1) a2))))))))))))))
                         (forall ((_$ int) ((not (fld3$0 a8))))
                          (and
                           (tag ((=> (c0 ) true)) "21")
                           (forall ((_$ int) ($k14 (fld1$0 a0) (fld0$0 a1) a2))
                            ($k4 (fld1$0 a0) (fld0$0 a1) a2 (fld2$0 a7) (fld2$1 a7) (fld2$2 a7) (fld3$0 a8)))
                           (forall ((_$ int) ($k4 (fld1$0 a0) (fld0$0 a1) a2 (fld2$0 a7) (fld2$1 a7) (fld2$2 a7) (fld3$0 a8)))
                            ($k14 (fld1$0 a0) (fld0$0 a1) a2))
                           (forall ((a18 (Adt2)) ((true)))
                            (forall ((_$ int) ($k16 (fld2$0 a18) (fld2$1 a18) (fld2$2 a18) (fld1$0 a0) (fld0$0 a1) a2))
                             ($k5 (fld2$0 a18) (fld2$1 a18) (fld2$2 a18) (fld1$0 a0) (fld0$0 a1) a2 (fld2$0 a7) (fld2$1 a7) (fld2$2 a7) (fld3$0 a8))))
                           (forall ((a19 (Adt2)) ((true)))
                            (forall ((_$ int) ($k5 (fld2$0 a19) (fld2$1 a19) (fld2$2 a19) (fld1$0 a0) (fld0$0 a1) a2 (fld2$0 a7) (fld2$1 a7) (fld2$2 a7) (fld3$0 a8)))
                             ($k16 (fld2$0 a19) (fld2$1 a19) (fld2$2 a19) (fld1$0 a0) (fld0$0 a1) a2)))))))))))))))))
             (forall ((_$ int) ((> (fld0$0 a1) (fld1$0 a0))))
              (tag ((=> (c0 ) true)) "22")))))))))))))))

