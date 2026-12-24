;; Tag 0: NoPanic(DefId(9:6191 ~ ostd[0e74]::sync::rwmutex::{impl#1}::read), MightPanic(NoMIRAvailable)) at 46:23: 46:42
;; Tag 1: NoPanic(DefId(9:6227 ~ ostd[0e74]::sync::rwmutex::{impl#11}::deref), MightPanic(NoMIRAvailable)) at 48:28: 48:44
;; Tag 2: NoPanic(DefId(3:3516 ~ alloc[95af]::collections::btree::map::{impl#20}::get), MightPanic(Transitive)) at 48:28: 48:44
;; Tag 3: NoPanic(DefId(1:4810 ~ core[c3cc]::ops::function::FnOnce::call_once), MightPanic(NotInCallGraph)) at 52:12: 52:22

(datatype (Adt0 0) ((mkadt0$0 ((fld0$0 int)))))
(datatype (Adt1 0) ((mkadt1$0 ((fld1$0 int)))))
(datatype (Adt2 0) ((mkadt2$0 ((fld2$0 bool)))))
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
(constant c0 bool)  ;; alias reft: <(F) as FnOnce<(&'_ T,)>>::no_panic
(constant gt (func 1 (@(0) @(0) ) bool))
(constant ge (func 1 (@(0) @(0) ) bool))
(constant lt (func 1 (@(0) @(0) ) bool))
(constant le (func 1 (@(0) @(0) ) bool))
(var $k3 (int int int) :self 0)
(var $k1 (int int int int) :self 1)
(var $k7 (int int int) :self 0)
(var $k5 (int int int int) :self 1)
(var $k9 (int int int int) :self 1)

(constraint
 (forall ((a0 (Adt1)) ((true)))
  (forall ((a1 (Adt0)) ((true)))
   (forall ((_$ int) (and((<= 1 (fld0$0 a1))) ((<= (fld0$0 a1) 2147483647))))
    (forall ((a2 int) ((true)))
     (forall ((_$ int) (and((<= 1 (fld1$0 a0))) ((<= (fld1$0 a0) 2147483647))))
      (and
       (tag ((=> (c0 ) true)) "0")
       ($k3 (fld1$0 a0) (fld0$0 a1) a2)
       (forall ((a3 int) ((true)))
        ($k1 a3 (fld1$0 a0) (fld0$0 a1) a2))
       (tag ((=> (c0 ) true)) "1")
       (forall ((_$ int) ($k3 (fld1$0 a0) (fld0$0 a1) a2))
        (and
         ($k7 (fld1$0 a0) (fld0$0 a1) a2)
         (forall ((a4 int) ((true)))
          (forall ((_$ int) ($k1 a4 (fld1$0 a0) (fld0$0 a1) a2))
           ($k5 a4 (fld1$0 a0) (fld0$0 a1) a2)))))
       (forall ((_$ int) ($k7 (fld1$0 a0) (fld0$0 a1) a2))
        (and
         ($k3 (fld1$0 a0) (fld0$0 a1) a2)
         (forall ((a5 int) ((true)))
          (forall ((_$ int) ($k5 a5 (fld1$0 a0) (fld0$0 a1) a2))
           ($k1 a5 (fld1$0 a0) (fld0$0 a1) a2)))))
       (forall ((_$ int) ($k7 (fld1$0 a0) (fld0$0 a1) a2))
        (and
         (tag ((=> (c0 ) true)) "2")
         (forall ((a6 int) ((true)))
          (forall ((_$ int) ($k5 a6 (fld1$0 a0) (fld0$0 a1) a2))
           ($k9 a6 (fld1$0 a0) (fld0$0 a1) a2)))
         (forall ((a7 (Adt2)) ((true)))
          (forall ((_$ int) ((= a7 (mkadt2$0 true))))
           (forall ((a8 int) ((true)))
            (forall ((_$ int) ($k9 a8 (fld1$0 a0) (fld0$0 a1) a2))
             (tag ((=> (c0 ) (or (c0 ) false))) "3"))))))))))))))

