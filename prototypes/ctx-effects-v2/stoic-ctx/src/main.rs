// SPDX-License-Identifier: MPL-2.0
#![feature(rustc_private)]
extern crate rustc_data_structures;
extern crate rustc_driver;
extern crate rustc_hir;
extern crate rustc_interface;
extern crate rustc_middle;
extern crate rustc_span;

use std::{
    collections::{BTreeSet, HashSet},
    env, fs,
    path::Path,
    process::Command,
};

use rustc_data_structures::stable_hash::{StableHash, StableHasher};
use rustc_driver::{Callbacks, Compilation};
use rustc_hir::{
    def::DefKind,
    def_id::{DefId, LOCAL_CRATE},
};
use rustc_interface::interface;
use rustc_middle::{
    mir::{self, visit::Visitor, *},
    ty::{self, EarlyBinder, Instance, InstanceKind, Ty, TyCtxt, TypeVisitableExt, TypingEnv},
};
use rustc_span::Span;
use serde_json::{Value, json};

type Names = BTreeSet<String>;
fn name(tcx: TyCtxt<'_>, id: DefId) -> String {
    format!(
        "{}::{}",
        tcx.crate_name(id.krate),
        tcx.def_path(id)
            .to_string_no_crate_verbose()
            .trim_start_matches("::")
    )
}
fn span(tcx: TyCtxt<'_>, s: Span) -> String {
    tcx.sess.source_map().span_to_diagnostic_string(s)
}
fn snippet(tcx: TyCtxt<'_>, s: Span) -> String {
    tcx.sess
        .source_map()
        .span_to_snippet(s)
        .unwrap_or_default()
        .chars()
        .take(350)
        .collect()
}
fn guard_type<'tcx>(
    tcx: TyCtxt<'tcx>,
    t: Ty<'tcx>,
    seen: &mut HashSet<Ty<'tcx>>,
    depth: usize,
) -> bool {
    if depth > 16 || !seen.insert(t) {
        return false;
    }
    match t.kind() {
        ty::Ref(_, t, _) => guard_type(tcx, *t, seen, depth + 1),
        ty::Tuple(ts) => ts.iter().any(|t| guard_type(tcx, t, seen, depth + 1)),
        ty::Array(t, _) => guard_type(tcx, *t, seen, depth + 1),
        ty::Closure(_, a) => a
            .as_closure()
            .upvar_tys()
            .iter()
            .any(|t| guard_type(tcx, t, seen, depth + 1)),
        ty::Dynamic(pred, _) => pred
            .iter()
            .any(|p| format!("{p:?}").contains("InAtomicMode")),
        ty::Adt(d, a) => {
            let n = name(tcx, d.did());
            if [
                "DisabledPreemptGuard",
                "DisabledLocalIrqGuard",
                "SpinLockGuard",
                "RwLockReadGuard",
                "RwLockWriteGuard",
                "RwLockUpgradeableGuard",
                "RcuReadGuard",
                "RcuOptionReadGuard",
                "RcuReadGuardInner",
            ]
            .iter()
            .any(|x| n.starts_with("ostd::") && n.ends_with(x))
            {
                return true;
            }
            if n.contains("PhantomData") || n.contains("MaybeUninit") {
                return false;
            }
            d.all_fields()
                .any(|f| guard_type(tcx, f.ty(tcx, *a).skip_norm_wip(), seen, depth + 1))
        }
        _ => false,
    }
}
fn once_type(t: Ty<'_>) -> bool {
    let s = t.to_string();
    ["Once<", "OnceLock<", "OnceCell<", "Lazy<", "LazyLock<"]
        .iter()
        .any(|x| s.contains(x))
}
fn const_names<'tcx>(tcx: TyCtxt<'tcx>, env: TypingEnv<'tcx>, op: &Operand<'tcx>) -> Names {
    let mut out = Names::new();
    if let Operand::Constant(c) = op {
        if let ty::FnDef(d, _) = c.const_.ty().kind() {
            out.insert(format!("fn@{}", name(tcx, *d)));
        }
        if let Some(mir::interpret::Scalar::Ptr(p, _)) = c.const_.try_eval_scalar(tcx, env) {
            if let mir::interpret::GlobalAlloc::Static(d) =
                tcx.global_alloc(p.provenance.alloc_id())
            {
                out.insert(name(tcx, d));
            }
        }
    }
    out
}
struct Uses<'a, 'tcx> {
    tcx: TyCtxt<'tcx>,
    env: TypingEnv<'tcx>,
    locals: &'a [Names],
    names: Names,
    moves: Vec<Local>,
}
impl<'tcx> Visitor<'tcx> for Uses<'_, 'tcx> {
    fn visit_operand(&mut self, op: &Operand<'tcx>, loc: Location) {
        self.names.extend(const_names(self.tcx, self.env, op));
        if let Operand::Move(p) = op {
            if p.projection.is_empty() {
                self.moves.push(p.local);
            }
        }
        self.super_operand(op, loc);
    }
    fn visit_place(&mut self, p: &Place<'tcx>, _: mir::visit::PlaceContext, _: Location) {
        self.names
            .extend(self.locals[p.local.as_usize()].iter().cloned());
    }
}
fn op_names<'tcx>(
    tcx: TyCtxt<'tcx>,
    env: TypingEnv<'tcx>,
    op: &Operand<'tcx>,
    locals: &[Names],
) -> Names {
    match op {
        Operand::Copy(p) | Operand::Move(p) => locals[p.local.as_usize()].clone(),
        _ => const_names(tcx, env, op),
    }
}
fn inst_name<'tcx>(tcx: TyCtxt<'tcx>, i: Instance<'tcx>) -> String {
    if i.args.is_empty() && matches!(i.def, InstanceKind::Item(_)) {
        return name(tcx, i.def_id());
    }
    let i = tcx.erase_and_anonymize_regions(i);
    let mut hasher = StableHasher::new();
    tcx.with_stable_hashing_context(|mut hcx| i.stable_hash(&mut hcx, &mut hasher));
    let fingerprint: rustc_data_structures::fingerprint::Fingerprint = hasher.finish();
    format!("{}@@{}", name(tcx, i.def_id()), fingerprint.to_hex())
}
fn mono_ty<'tcx>(tcx: TyCtxt<'tcx>, i: Instance<'tcx>, t: Ty<'tcx>) -> Ty<'tcx> {
    i.instantiate_mir_and_normalize_erasing_regions(
        tcx,
        TypingEnv::fully_monomorphized(),
        EarlyBinder::bind(tcx, tcx.erase_and_anonymize_regions(t)),
    )
}
fn callback_instances<'tcx>(
    tcx: TyCtxt<'tcx>,
    t: Ty<'tcx>,
    out: &mut Names,
    todo: &mut Vec<Instance<'tcx>>,
    depth: usize,
) {
    if depth > 8 {
        return;
    }
    match t.kind() {
        ty::FnDef(d, a) => {
            let i = Instance::new_raw(*d, a.no_bound_vars().unwrap());
            out.insert(inst_name(tcx, i));
            todo.push(i);
        }
        ty::Closure(d, a) => {
            let i = Instance::new_raw(*d, *a);
            out.insert(inst_name(tcx, i));
            todo.push(i);
        }
        ty::Ref(_, t, _) | ty::RawPtr(t, _) => callback_instances(tcx, *t, out, todo, depth + 1),
        ty::Adt(_, a) => {
            for t in a.types() {
                callback_instances(tcx, t, out, todo, depth + 1);
            }
        }
        ty::Tuple(ts) => {
            for t in ts.iter() {
                callback_instances(tcx, t, out, todo, depth + 1);
            }
        }
        _ => {}
    }
}
// Peel the differing generic argument of pointer wrappers (Box/Arc/Weak/etc.).
// Unsupported custom coercions are recorded, never interpreted as empty vtables.
fn unsize_pair<'tcx>(s: Ty<'tcx>, t: Ty<'tcx>, depth: usize) -> Option<(Ty<'tcx>, Ty<'tcx>)> {
    if depth > 12 {
        return None;
    }
    match (s.kind(), t.kind()) {
        (_, ty::Dynamic(..)) if !matches!(s.kind(), ty::Dynamic(..)) => Some((s, t)),
        (ty::Ref(_, s, _) | ty::RawPtr(s, _), ty::Ref(_, t, _) | ty::RawPtr(t, _)) => {
            unsize_pair(*s, *t, depth + 1)
        }
        (ty::Adt(sd, sa), ty::Adt(td, ta)) if sd == td => {
            sa.types().zip(ta.types()).find_map(|(s, t)| {
                if s != t {
                    unsize_pair(s, t, depth + 1)
                } else {
                    None
                }
            })
        }
        _ => None,
    }
}
fn analyze_fn<'tcx>(
    tcx: TyCtxt<'tcx>,
    instance: Instance<'tcx>,
    todo: &mut Vec<Instance<'tcx>>,
    vtables: &mut Vec<Value>,
) -> Value {
    let d = instance.def_id();
    let body = tcx.instance_mir(instance.def);
    let env = TypingEnv::fully_monomorphized();
    let mt = |t| mono_ty(tcx, instance, t);
    let mut escapes = vec![];
    let mut assembly = vec![];
    for (bb, b) in body.basic_blocks.iter_enumerated() {
        for statement in &b.statements {
            if let StatementKind::Assign(a) = &statement.kind {
                // Also root closures constructed in this instance, even if the
                // body stores or returns them without passing them to a call.
                if let Rvalue::Aggregate(kind, _) = &a.1 {
                    if let AggregateKind::Closure(id, args) = &**kind {
                        let ty = mt(Ty::new_closure(tcx, *id, *args));
                        callback_instances(tcx, ty, &mut Names::new(), todo, 0);
                    }
                }
                if let Rvalue::Cast(
                    CastKind::PointerCoercion(ty::adjustment::PointerCoercion::Unsize, _),
                    op,
                    t,
                ) = &a.1
                {
                    let source = mt(op.ty(&body.local_decls, tcx));
                    let target = mt(*t);
                    let mut methods = vec![];
                    let mut trait_name = None;
                    if let Some((source, target)) = unsize_pair(source, target, 0) {
                        if let ty::Dynamic(pred, _) = target.kind() {
                            if let Some(principal) = pred.principal() {
                                trait_name = Some(name(tcx, principal.skip_binder().def_id));
                                let tr = tcx.instantiate_bound_regions_with_erased(
                                    principal.with_self_ty(tcx, source),
                                );
                                for entry in tcx.vtable_entries(tr) {
                                    if let ty::VtblEntry::Method(i) = entry {
                                        methods.push(inst_name(tcx, *i));
                                        todo.push(*i);
                                    }
                                }
                                todo.push(Instance::resolve_drop_glue(tcx, source));
                            }
                        }
                    }
                    vtables.push(json!({"function":inst_name(tcx,instance),"bb":bb.as_usize(),"span":span(tcx,statement.source_info.span),"source_type":source.to_string(),"target_type":target.to_string(),"trait":trait_name,"methods":methods}));
                }
                if !a.0.projection.is_empty()
                    && guard_type(
                        tcx,
                        mt(a.1.ty(&body.local_decls, tcx)),
                        &mut HashSet::new(),
                        0,
                    )
                {
                    escapes.push(json!({"kind":"projected-store","bb":bb.as_usize(),"span":span(tcx,statement.source_info.span),"destination":format!("{:?}",a.0)}));
                }
            }
        }
        if matches!(b.terminator().kind, TerminatorKind::InlineAsm { .. }) {
            assembly.push(span(tcx, b.terminator().source_info.span));
        }
    }
    let n = body.local_decls.len();
    let empty = vec![Names::new(); n];
    // Flow-insensitive may-provenance, deliberately never used as a must-alias assertion
    // unless a single static survives. Call returns only preserve reference/Option provenance.
    let mut prov = empty.clone();
    for i in 1..=body.arg_count {
        prov[i].insert(format!("param@{i}"));
    }
    loop {
        let old = prov.clone();
        for (bb, b) in body.basic_blocks.iter_enumerated() {
            for (i, s) in b.statements.iter().enumerate() {
                if let StatementKind::Assign(a) = &s.kind {
                    let mut u = Uses {
                        tcx,
                        env,
                        locals: &prov,
                        names: Names::new(),
                        moves: vec![],
                    };
                    u.visit_rvalue(
                        &a.1,
                        Location {
                            block: bb,
                            statement_index: i,
                        },
                    );
                    let mut vals = u.names;
                    if let Rvalue::Aggregate(k, _) = &a.1 {
                        if let AggregateKind::Closure(d, _) = &**k {
                            vals.insert(format!("fn@{}", name(tcx, *d)));
                        }
                    }
                    prov[a.0.local.as_usize()].extend(vals);
                }
            }
            if let TerminatorKind::Call {
                func,
                args,
                destination,
                ..
            } = &b.terminator().kind
            {
                let ft = func.ty(&body.local_decls, tcx).to_string();
                // Avoid tainting arbitrary returned objects with every static passed to a call.
                let pass = ft.contains("::get")
                    || ft.contains("::deref")
                    || ft.contains("::unwrap")
                    || ft.contains("::expect")
                    || ft.contains("::as_ref")
                    || ft.contains("::borrow");
                if pass {
                    for a in args {
                        let vals = op_names(tcx, env, &a.node, &prov);
                        prov[destination.local.as_usize()].extend(vals);
                    }
                }
            }
        }
        if old == prov {
            break;
        }
    }
    let guards: Vec<bool> = body
        .local_decls
        .iter()
        .map(|l| guard_type(tcx, mt(l.ty), &mut HashSet::new(), 0))
        .collect();
    let mut states = vec![vec![false; n]; body.basic_blocks.len()];
    for i in 1..=body.arg_count {
        states[0][i] = guards[i];
    }
    let mut reachable = vec![false; body.basic_blocks.len()];
    reachable[0] = true;
    let mut at_calls = states.clone();
    loop {
        let mut change = false;
        for (bb, b) in body.basic_blocks.iter_enumerated() {
            if !reachable[bb.as_usize()] {
                continue;
            }
            let mut st = states[bb.as_usize()].clone();
            for (i, s) in b.statements.iter().enumerate() {
                match &s.kind {
                    StatementKind::Assign(a) => {
                        let mut u = Uses {
                            tcx,
                            env,
                            locals: &empty,
                            names: Names::new(),
                            moves: vec![],
                        };
                        u.visit_rvalue(
                            &a.1,
                            Location {
                                block: bb,
                                statement_index: i,
                            },
                        );
                        for l in u.moves {
                            st[l.as_usize()] = false;
                        }
                        if guards[a.0.local.as_usize()] {
                            st[a.0.local.as_usize()] = true;
                        }
                    }
                    StatementKind::StorageDead(l) | StatementKind::StorageLive(l) => {
                        st[l.as_usize()] = false
                    }
                    _ => {}
                }
            }
            if let TerminatorKind::Call { args, .. } = &b.terminator().kind {
                for a in args {
                    if let Operand::Move(p) = &a.node {
                        if p.projection.is_empty() {
                            st[p.local.as_usize()] = false;
                        }
                    }
                }
            }
            at_calls[bb.as_usize()] = st.clone();
            if let TerminatorKind::Drop { place, .. } = &b.terminator().kind {
                if place.projection.is_empty() {
                    st[place.local.as_usize()] = false;
                }
            }
            for succ in b.terminator().successors() {
                let mut out = st.clone();
                if let TerminatorKind::Call {
                    destination,
                    target,
                    ..
                } = &b.terminator().kind
                {
                    if *target == Some(succ) && guards[destination.local.as_usize()] {
                        out[destination.local.as_usize()] = true;
                    }
                }
                let si = succ.as_usize();
                if !reachable[si] {
                    reachable[si] = true;
                    change = true;
                }
                for i in 0..n {
                    if out[i] && !states[si][i] {
                        states[si][i] = true;
                        change = true;
                    }
                }
            }
        }
        if !change {
            break;
        }
    }
    let mut calls = vec![];
    let mut blocks = vec![];
    for (bb, b) in body.basic_blocks.iter_enumerated() {
        let term = b.terminator();
        let bi = bb.as_usize();
        blocks.push(json!({"bb":bi,"succ":term.successors().map(|x|x.as_usize()).collect::<Vec<_>>(),"return":matches!(term.kind,TerminatorKind::Return),"cleanup":b.is_cleanup}));
        let live: Vec<_> = (0..n).filter(|&i| at_calls[bi][i]).collect();
        match &term.kind {
            TerminatorKind::Call {
                func,
                args,
                destination,
                target,
                ..
            } => {
                let raw_ft = func.ty(&body.local_decls, tcx);
                let ft = mt(raw_ft);
                let mut kind = "fn-pointer";
                let mut callee = None;
                let mut original = None;
                let mut trait_method = None;
                let mut callee_name = None;
                if let ty::FnDef(id, a) = ft.kind() {
                    callee_name = Some(tcx.def_path_str(*id));
                    original = Some(name(tcx, *id));
                    callee = original.clone();
                    kind = "direct";
                    let trait_call = tcx.trait_of_assoc(*id).is_some();
                    if trait_call {
                        trait_method = original.clone();
                        kind = "trait-generic";
                    }
                    if let Ok(Some(inst)) =
                        Instance::try_resolve(tcx, env, *id, a.no_bound_vars().unwrap())
                    {
                        if matches!(inst.def, InstanceKind::Virtual(..)) {
                            kind = "dyn";
                        } else {
                            callee = Some(inst_name(tcx, inst));
                            todo.push(inst);
                            kind = if matches!(tcx.def_kind(inst.def_id()), DefKind::Closure) {
                                "closure"
                            } else {
                                "direct"
                            };
                        }
                    }
                }
                let mut callbacks = Names::new();
                let mut callback_drops = Names::new();
                let arg_facts:Vec<_>=args.iter().enumerate().map(|(i,a)|{
                    let at=mt(a.node.ty(&body.local_decls,tcx));
                    callback_instances(tcx,at,&mut callbacks,todo,0);
                    if i==1 && callee_name.as_ref().is_some_and(|n|n.contains("Once::<") && n.ends_with("::call_once")) {
                        let drop=Instance::resolve_drop_glue(tcx,at);todo.push(drop);callback_drops.insert(inst_name(tcx,drop));
                    }
                    for v in op_names(tcx,env,&a.node,&prov) {if let Some(id)=v.strip_prefix("fn@") {callbacks.insert(id.to_string());}}
                    json!({"index":i,"local":a.node.place().map(|p|p.local.as_usize()),"statics":op_names(tcx,env,&a.node,&prov),"type":mt(a.node.ty(&body.local_decls,tcx)).to_string(),"moved":matches!(a.node,Operand::Move(_))})
                }).collect();
                calls.push(json!({"bb":bi,"span":span(tcx,term.source_info.span),"source":snippet(tcx,term.source_info.span),"was_generic":raw_ft.has_non_region_param(),"kind":kind,"callee":callee,"callee_name":callee_name,"pointer_targets":op_names(tcx,env,func,&prov).iter().filter_map(|s|s.strip_prefix("fn@")).collect::<Vec<_>>(),"original":original,"trait_method":trait_method,"args":arg_facts,"callback_drop_targets":if callback_drops.is_empty(){None}else{Some(callback_drops)},"callbacks":callbacks,"destination":destination.local.as_usize(),"target":target.map(|x|x.as_usize()),"guards":live}));
            }
            TerminatorKind::Drop { place, .. } => {
                let ty = mt(place.ty(&body.local_decls, tcx).ty);
                let drop = Instance::resolve_drop_glue(tcx, ty);
                todo.push(drop);
                calls.push(json!({"bb":bi,"span":span(tcx,term.source_info.span),"kind":"drop","dropped_type":ty.to_string(),"drop_targets":[inst_name(tcx,drop)],"guards":live}));
            }
            _ => {}
        }
    }
    let trait_method = tcx
        .opt_associated_item(d)
        .and_then(|x| {
            x.trait_item_def_id()
                .or_else(|| tcx.trait_of_assoc(d).map(|_| d))
        })
        .map(|x| name(tcx, x));
    let locals:Vec<_>=body.local_decls.iter_enumerated().filter(|(l,_)|guards[l.as_usize()]).map(|(l,v)|json!({"local":l.as_usize(),"type":mt(v.ty).to_string(),"parameter":l.as_usize()>0&&l.as_usize()<=body.arg_count})).collect();
    json!({"id":inst_name(tcx,instance),"definition":name(tcx,d),"instance":instance.to_string(),"escapes":escapes,"assembly":assembly,"display":tcx.def_path_str(d),"span":span(tcx,tcx.def_span(d)),"crate":tcx.crate_name(d.krate).to_string(),"arg_count":body.arg_count,"closure":matches!(tcx.def_kind(d),DefKind::Closure),"trait_method":trait_method,"generic":tcx.generics_of(d).count()>0,"calls":calls,"guard_locals":locals,"blocks":blocks})
}
struct Extract;
impl Callbacks for Extract {
    fn after_analysis<'tcx>(&mut self, _: &interface::Compiler, tcx: TyCtxt<'tcx>) -> Compilation {
        let mut funcs = vec![];
        let mut todo = vec![];
        let mut seen = HashSet::new();
        let mut vtables = vec![];
        let mut boundaries = vec![];
        let mut statics = vec![];
        for d in tcx.iter_local_def_id() {
            let id = d.to_def_id();
            if matches!(tcx.def_kind(d), DefKind::Static { .. }) {
                let t = tcx.type_of(d).instantiate_identity().skip_norm_wip();
                if once_type(t) {
                    statics.push(json!({"id":name(tcx,id),"type":t.to_string(),"span":span(tcx,tcx.def_span(d))}));
                }
            }
            if tcx.def_kind(d).is_fn_like() && tcx.is_mir_available(id) {
                let args = ty::GenericArgs::identity_for_item(tcx, id);
                if !args.has_non_region_param() {
                    todo.push(Instance::new_raw(id, tcx.erase_and_anonymize_regions(args)));
                }
            }
        }
        while let Some(i) = todo.pop() {
            if !seen.insert(i) {
                continue;
            }
            // Non-generic workspace bodies have canonical definition keys and are
            // extracted by their owning crate; external library bodies are walked.
            let n = tcx.crate_name(i.def_id().krate).to_string();
            let workspace =
                n == "ostd" || n == "asterinas" || n == "mini_asterinas" || n.starts_with("aster_");
            let reason = if matches!(
                i.def,
                InstanceKind::Intrinsic(_) | InstanceKind::LlvmIntrinsic(_)
            ) {
                Some("intrinsic")
            } else if matches!(i.def, InstanceKind::Virtual(..)) {
                Some("virtual")
            } else if i.args.has_non_region_param() {
                Some("not-monomorphic")
            } else if matches!(i.def, InstanceKind::Item(_)) && !tcx.is_mir_available(i.def_id()) {
                Some("no-mir")
            } else if !i.def_id().is_local() && i.args.is_empty() && workspace {
                Some("other-crate")
            } else {
                None
            };
            if let Some(reason) = reason {
                boundaries.push(json!({"id":inst_name(tcx,i),"reason":reason}));
                continue;
            }
            if seen.len() > 250_000 {
                panic!("instance budget exceeded; refusing partial success");
            }
            funcs.push(analyze_fn(tcx, i, &mut todo, &mut vtables));
        }
        let crate_name = tcx.crate_name(LOCAL_CRATE).to_string();
        let out = env::var("STOIC_CTX_OUT").expect("STOIC_CTX_OUT");
        fs::create_dir_all(&out).unwrap();
        let path = Path::new(&out).join(format!("{crate_name}.json"));
        fs::write(
            path,
            serde_json::to_vec(
                &json!({"schema":2,"crate":crate_name,"functions":funcs,"statics":statics,"vtables":vtables,"boundaries":boundaries}),
            )
            .unwrap(),
        )
        .unwrap();
        eprintln!("stoic-ctx: extracted {crate_name}");
        Compilation::Continue
    }
}
fn main() {
    let mut args: Vec<String> = env::args().skip(1).collect();
    let rustc = args.remove(0);
    let target = args
        .windows(2)
        .any(|a| a[0] == "--target" && a[1] == "x86_64-unknown-none");
    let source = args.iter().find(|a| a.ends_with(".rs"));
    let root =
        env::var("STOIC_CTX_ROOT").unwrap_or_else(|_| "/root/no-panic-tools/aster-exp3".into());
    let local = source
        .and_then(|s| fs::canonicalize(s).ok())
        .is_some_and(|p| p.starts_with(&root));
    if !local || !target || !env::var_os("STOIC_CTX_OUT").is_some() {
        let status = Command::new(rustc).args(args).status().unwrap();
        std::process::exit(status.code().unwrap_or(1));
    }
    args.insert(0, rustc);
    rustc_driver::compiler_entrypoint(&args, &mut Extract);
}
