// SPDX-License-Identifier: MPL-2.0
#![feature(rustc_private)]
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

use rustc_driver::{Callbacks, Compilation};
use rustc_hir::{
    def::DefKind,
    def_id::{DefId, LOCAL_CRATE},
};
use rustc_interface::interface;
use rustc_middle::{
    mir::{self, visit::Visitor, *},
    ty::{self, Instance, InstanceKind, Ty, TyCtxt, TypingEnv},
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
fn callback_types(tcx: TyCtxt<'_>, t: Ty<'_>, out: &mut Names, depth: usize) {
    if depth > 6 {
        return;
    }
    match t.kind() {
        ty::FnDef(d, _) | ty::Closure(d, _) => {
            out.insert(name(tcx, *d));
        }
        ty::Ref(_, t, _) | ty::RawPtr(t, _) => callback_types(tcx, *t, out, depth + 1),
        ty::Adt(_, args) => {
            for t in args.types() {
                callback_types(tcx, t, out, depth + 1);
            }
        }
        ty::Tuple(ts) => {
            for t in ts.iter() {
                callback_types(tcx, t, out, depth + 1);
            }
        }
        _ => {}
    }
}
fn drop_targets<'tcx>(
    tcx: TyCtxt<'tcx>,
    t: Ty<'tcx>,
    out: &mut Names,
    seen: &mut HashSet<Ty<'tcx>>,
    depth: usize,
) {
    if depth > 16 || !seen.insert(t) {
        return;
    }
    match t.kind() {
        ty::Adt(d, a) => {
            if let Some(drop) = d.destructor(tcx) {
                out.insert(name(tcx, drop.did));
            }
            for field in d.all_fields() {
                drop_targets(tcx, field.ty(tcx, *a).skip_norm_wip(), out, seen, depth + 1);
            }
        }
        ty::Tuple(ts) => {
            for t in ts.iter() {
                drop_targets(tcx, t, out, seen, depth + 1);
            }
        }
        ty::Array(t, _) => drop_targets(tcx, *t, out, seen, depth + 1),
        ty::Closure(_, a) => {
            for t in a.as_closure().upvar_tys().iter() {
                drop_targets(tcx, t, out, seen, depth + 1);
            }
        }
        _ => {}
    }
}
fn analyze_fn(tcx: TyCtxt<'_>, d: DefId) -> Value {
    let body = tcx.optimized_mir(d);
    let env = TypingEnv::non_body_analysis(tcx, d);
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
        .map(|l| guard_type(tcx, l.ty, &mut HashSet::new(), 0))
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
            at_calls[bb.as_usize()] = st.clone();
            if let TerminatorKind::Call { args, .. } = &b.terminator().kind {
                for a in args {
                    if let Operand::Move(p) = &a.node {
                        if p.projection.is_empty() {
                            st[p.local.as_usize()] = false;
                        }
                    }
                }
            }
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
                let ft = tcx.erase_and_anonymize_regions(func.ty(&body.local_decls, tcx));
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
                            callee = Some(name(tcx, inst.def_id()));
                            kind = if matches!(tcx.def_kind(inst.def_id()), DefKind::Closure) {
                                "closure"
                            } else {
                                "direct"
                            };
                        }
                    }
                }
                let mut callbacks = Names::new();
                let arg_facts:Vec<_>=args.iter().enumerate().map(|(i,a)|{
                    callback_types(tcx,a.node.ty(&body.local_decls,tcx),&mut callbacks,0);
                    for v in op_names(tcx,env,&a.node,&prov) {if let Some(id)=v.strip_prefix("fn@") {callbacks.insert(id.to_string());}}
                    json!({"index":i,"local":a.node.place().map(|p|p.local.as_usize()),"statics":op_names(tcx,env,&a.node,&prov),"type":a.node.ty(&body.local_decls,tcx).to_string()})
                }).collect();
                calls.push(json!({"bb":bi,"span":span(tcx,term.source_info.span),"source":snippet(tcx,term.source_info.span),"kind":kind,"callee":callee,"callee_name":callee_name,"pointer_targets":op_names(tcx,env,func,&prov).iter().filter_map(|s|s.strip_prefix("fn@")).collect::<Vec<_>>(),"original":original,"trait_method":trait_method,"args":arg_facts,"callbacks":callbacks,"destination":destination.local.as_usize(),"target":target.map(|x|x.as_usize()),"guards":live}));
            }
            TerminatorKind::Drop { place, .. } => {
                let mut dt = Names::new();
                drop_targets(
                    tcx,
                    place.ty(&body.local_decls, tcx).ty,
                    &mut dt,
                    &mut HashSet::new(),
                    0,
                );
                calls.push(json!({"bb":bi,"span":span(tcx,term.source_info.span),"kind":"drop","dropped_type":place.ty(&body.local_decls,tcx).ty.to_string(),"drop_targets":dt,"guards":live}));
            }
            _ => {}
        }
    }
    let trait_method = tcx
        .opt_associated_item(d)
        .and_then(|x| x.trait_item_def_id())
        .map(|x| name(tcx, x));
    let locals:Vec<_>=body.local_decls.iter_enumerated().filter(|(l,_)|guards[l.as_usize()]).map(|(l,v)|json!({"local":l.as_usize(),"type":v.ty.to_string(),"parameter":l.as_usize()>0&&l.as_usize()<=body.arg_count})).collect();
    json!({"id":name(tcx,d),"display":tcx.def_path_str(d),"span":span(tcx,tcx.def_span(d)),"crate":tcx.crate_name(LOCAL_CRATE).to_string(),"arg_count":body.arg_count,"closure":matches!(tcx.def_kind(d),DefKind::Closure),"trait_method":trait_method,"generic":tcx.generics_of(d).count()>0,"calls":calls,"guard_locals":locals,"blocks":blocks})
}
struct Extract;
impl Callbacks for Extract {
    fn after_analysis<'tcx>(&mut self, _: &interface::Compiler, tcx: TyCtxt<'tcx>) -> Compilation {
        let mut funcs = vec![];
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
                funcs.push(analyze_fn(tcx, id));
            }
        }
        let crate_name = tcx.crate_name(LOCAL_CRATE).to_string();
        let out = env::var("STOIC_CTX_OUT").expect("STOIC_CTX_OUT");
        fs::create_dir_all(&out).unwrap();
        let path = Path::new(&out).join(format!("{crate_name}.json"));
        fs::write(
            path,
            serde_json::to_vec(
                &json!({"schema":1,"crate":crate_name,"functions":funcs,"statics":statics}),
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
