;; Tag 0: NoPanic(DefId(1:3380 ~ core[c3cc]::ptr::const_ptr::{impl#0}::sub), MightPanic(Transitive)) at 104:13: 104:88
;; Tag 1: Call at 104:13: 104:88 (ESpan { span: /root/Workspace/asterinas-no-panic/no-panic/prototypes/complete-ipc/specs/flux-core/src/ptr/mod.rs:93:30: 93:115 (#0), base: None })

(datatype (Adt0 0) ((mkadt0$0 ((fld0$0 int) (fld0$1 int) (fld0$2 int)))))
(datatype (Tuple3 3) ((mktuple3 ((tuple3$0 @(0)) (tuple3$1 @(1)) (tuple3$2 @(2))))))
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
(constant c0 int)  ;; rust const: core::num::<impl usize>::MAX
(constant gt (func 1 (@(0) @(0) ) bool))
(constant ge (func 1 (@(0) @(0) ) bool))
(constant lt (func 1 (@(0) @(0) ) bool))
(constant le (func 1 (@(0) @(0) ) bool))
(define_fun f$dereferenceable$2 ((a2 (Tuple3 int int int)) (a3 int)) bool ((and (and (>= (tuple3$1 a2) (tuple3$0 a2)) (<= a3 (tuple3$2 a2))) (>= (tuple3$2 a2) 0))))  ;; flux def: FluxId { parent: DefId(5:80 ~ flux_core[a62f]::ptr), name: "dereferenceable" }
(define_fun f$in_bounds$1 ((a1 (Tuple3 int int int))) bool ((f$dereferenceable$2 a1 0)))  ;; flux def: FluxId { parent: DefId(5:80 ~ flux_core[a62f]::ptr), name: "in_bounds" }

(constraint
 (forall ((_$ int) ((= c0 18446744073709551615)))
  (forall ((a0 (Adt0)) ((true)))
   (forall ((_$ int) (and((>= (fld0$0 a0) 0)) ((> (fld0$1 a0) 0)) ((<= (fld0$1 a0) c0)) ((<= (+ (fld0$1 a0) (fld0$2 a0)) c0))))
    (forall ((_$ int) (true))
     (forall ((_$ int) ((>= (fld0$1 a0) 0)))
      (forall ((_$ int) ((<= (fld0$1 a0) 18446744073709551615)))
       (forall ((_$ int) ((<= (+ (fld0$1 a0) (fld0$2 a0)) 18446744073709551615)))
        (and
         (tag (false) "0")
         (tag ((or (= (* 48 1) 0) (and (f$in_bounds$1 (mktuple3 (fld0$0 a0) (fld0$1 a0) (fld0$2 a0))) (<= (* 48 1) (- (fld0$1 a0) (fld0$0 a0)))))) "1"))))))))))

