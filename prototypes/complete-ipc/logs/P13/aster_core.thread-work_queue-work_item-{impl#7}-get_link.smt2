;; Tag 0: NoPanic(DefId(1:3377 ~ core[c3cc]::ptr::const_ptr::{impl#0}::add), MightPanic(Transitive)) at 216:27: 216:87
;; Tag 1: Call at 216:27: 216:87 (ESpan { span: /root/Workspace/asterinas-no-panic/no-panic/prototypes/complete-ipc/specs/flux-core/src/ptr/mod.rs:86:30: 86:106 (#0), base: None })
;; Tag 2: NoPanic(DefId(1:3218 ~ core[c3cc]::ptr::non_null::{impl#3}::new_unchecked), MightPanic(Transitive)) at 217:17: 217:65
;; Tag 3: Call at 217:17: 217:65 (ESpan { span: /root/Workspace/asterinas-no-panic/no-panic/prototypes/complete-ipc/specs/flux-core/src/ptr/non_null.rs:45:74: 45:85 (#0), base: None })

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
(constant gt (func 1 (@(0) @(0) ) bool))
(constant ge (func 1 (@(0) @(0) ) bool))
(constant lt (func 1 (@(0) @(0) ) bool))
(constant le (func 1 (@(0) @(0) ) bool))
(define_fun f$dereferenceable$2 ((a4 (Tuple3 int int int)) (a5 int)) bool ((and (and (>= (tuple3$1 a4) (tuple3$0 a4)) (<= a5 (tuple3$2 a4))) (>= (tuple3$2 a4) 0))))  ;; flux def: FluxId { parent: DefId(5:80 ~ flux_core[a62f]::ptr), name: "dereferenceable" }
(define_fun f$addr_aligned$1 ((a2 int) (a3 int)) bool ((= (mod a2 a3) 0)))  ;; flux def: FluxId { parent: DefId(5:80 ~ flux_core[a62f]::ptr), name: "addr_aligned" }
(define_fun f$in_bounds$0 ((a1 (Tuple3 int int int))) bool ((f$dereferenceable$2 a1 0)))  ;; flux def: FluxId { parent: DefId(5:80 ~ flux_core[a62f]::ptr), name: "in_bounds" }

(constraint
 (forall ((a0 (Tuple3 int int int)) ((true)))
  (forall ((_$ int) ((>= (tuple3$0 a0) 0)))
   (forall ((_$ int) ((>= (tuple3$1 a0) 0)))
    (forall ((_$ int) ((<= (tuple3$1 a0) 18446744073709551615)))
     (forall ((_$ int) ((<= (+ (tuple3$1 a0) (tuple3$2 a0)) 18446744073709551615)))
      (and
       (tag (false) "0")
       (tag ((or (= (* 48 1) 0) (and (f$in_bounds$0 a0) (<= (* 48 1) (tuple3$2 a0))))) "1")
       (forall ((_$ int) ((=> (f$addr_aligned$1 (tuple3$1 a0) 1) (f$addr_aligned$1 (+ (tuple3$1 a0) (* 48 1)) 1))))
        (forall ((_$ int) (true))
         (forall ((_$ int) ((>= (+ (tuple3$1 a0) (* 48 1)) 0)))
          (forall ((_$ int) ((<= (+ (tuple3$1 a0) (* 48 1)) 18446744073709551615)))
           (forall ((_$ int) ((<= (+ (+ (tuple3$1 a0) (* 48 1)) (- (tuple3$2 a0) (* 48 1))) 18446744073709551615)))
            (and
             (tag (false) "2")
             (tag ((!= (+ (tuple3$1 a0) (* 48 1)) 0)) "3"))))))))))))))

