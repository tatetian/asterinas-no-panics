#!/usr/bin/env python3
"""Regenerates the data-driven snippets under src/appendix/generated/ from prototype results.

Run from the `no-panic/` directory:  python3 tools/gen_includes.py
"""
import collections
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "src" / "appendix" / "generated"
OUT.mkdir(parents=True, exist_ok=True)


def crate_group(name: str) -> str:
    c = name.lstrip("<").split("::")[0]
    if c in ("core", "alloc", "ostd"):
        return f"`{c}`"
    return "other kernel crates" if c.startswith("aster") else "third-party crates"


def baseline(d):
    """The run without dependency MIR: the out-of-the-box starting point."""
    return next(r for r in d["runs"] if r["stage"].startswith("baseline"))


def flux_mir(d):
    mir = [r for r in d["runs"] if r["stage"].startswith("mir")]
    if not mir:
        return
    b, m = baseline(d), mir[-1]
    kinds = [("callee-total", "Callee that never panics, but not inferred"),
             ("callee-unknown", "Callee not yet classified"),
             ("callee-conditional", "Callee with a real precondition"),
             ("dyn/indirect", "Indirect call"),
             ("direct-panic", "Direct call to a panic entry point"),
             ("assert", "Assertion"),
             ("flux-internal", "Language feature the tool does not support")]
    s = "| | Without dependency MIR | With dependency MIR |\n|---|---:|---:|\n"
    s += f"| Diagnostics | {b['error_count']:,} | {m['error_count']:,} |\n"
    bc, mc = b["counts"], m["counts"]
    s += (f"| Bodies with zero diagnostics | {bc['zero_error_bodies']:,} ({100 * bc['zero_error_bodies'] / bc['bodies_checked']:.0f}%) "
          f"| {mc['zero_error_bodies']:,} ({100 * mc['zero_error_bodies'] / mc['bodies_checked']:.0f}%) |\n")
    for k, label in kinds:
        s += f"| {label} | {b['histogram'].get(k, 0):,} | {m['histogram'].get(k, 0):,} |\n"
    br, mr = b["panic_effect_reasons"], m["panic_effect_reasons"]
    s += f"| Effect reason `NoMIRAvailable` | {br.get('NoMIRAvailable', 0):,} | {mr.get('NoMIRAvailable', 0):,} |\n"
    s += f"| Effect reason `Transitive` (a callee's body was inspected and may panic) | {br.get('Transitive', 0):,} | {mr.get('Transitive', 0):,} |\n"
    s += f"| Wall-clock time | {b['wall']['wall_seconds']:.0f} s | {m['wall']['wall_seconds']:.0f} s |\n"
    (OUT / "flux-mir-table.md").write_text(s)


def flux_census():
    d = json.load(open(ROOT / "prototypes/flux-census/results/census.json"))
    r = baseline(d)
    counts, hist, wall, timing = r["counts"], r["histogram"], r["wall"], r["timing"]
    n_excl = len(d["exclusions"])
    total = r["error_count"]

    def pct(x, y):
        return f"{100 * x / y:.0f}%"

    rows = [
        ("Bodies checked (functions and static initialisers, source-written and generated; closures are checked with their owner)", f"{counts['bodies_checked']:,}"),
        ("Accepted with zero diagnostics — no annotations, no contracts",
         f"**{counts['zero_error_bodies']:,} ({pct(counts['zero_error_bodies'], counts['bodies_checked'])})**"),
        ("Exclusion records (the tool crashed or timed out on the item)", f"{n_excl:,}"),
        ("Diagnostics", f"{total:,}"),
        ("Wall-clock time (8 cores)", f"**{wall['wall_seconds'] / 60:.1f} min**"),
        ("Peak memory", f"{wall['max_rss_kib'] / 1048576:.1f} GiB"),
    ]
    s = "| Measure | Value |\n|---|---:|\n" + "".join(f"| {a} | {b} |\n" for a, b in rows)
    kinds = [
        ("callee-unknown", "Call to a function the verifier knows nothing about (no MIR, no contract)"),
        ("callee-total", "Call to a function that, on inspection, never panics — only a contract is missing"),
        ("callee-conditional", "Call to a function that panics under a condition (`unwrap`, indexing methods, …)"),
        ("dyn/indirect", "Call through a trait object, generic, or closure without an effect contract"),
        ("flux-internal", "Language feature the tool does not support"),
        ("direct-panic", "Explicit panic (`panic!`, `unreachable!`, failed `assert!`, …)"),
        ("assert", "Compiler-inserted check (bounds, division) not proved"),
        ("refinement", "Other refinement error"),
    ]
    s += "\nThe diagnostics break down as follows.\n\n| Kind of diagnostic | Count | Share |\n|---|---:|---:|\n"
    for k, desc in kinds:
        s += f"| {desc} | {hist.get(k, 0):,} | {pct(hist.get(k, 0), total)} |\n"
    real = hist["assert"] + hist["direct-panic"] + hist["callee-conditional"]
    s += (f"\nThe third, sixth, and seventh rows — **{real:,} diagnostics, {pct(real, total)}** — are "
          "places where the code itself states a condition under which it panics. "
          "The other rows are calls whose panic behaviour is unknown to the verifier: obligations too, "
          "in the ledger's sense, but ones that are closed by contracts, effect bounds on traits, "
          "and tool fixes rather than by reasoning about the kernel. "
          "(Unit: one diagnostic. A source expression can produce several, and one diagnostic can "
          "stand for many machine-code sites after inlining.)\n")
    (OUT / "flux-trial-summary.md").write_text(s)
    (OUT / "exclusion-count.md").write_text(f"{n_excl:,}")

    t = timing
    s = ("| Measure (Flux, whole-crate no-panic mode, `aster-core`, `x86_64-unknown-none`) | Value |\n|---|---:|\n"
         f"| Bodies checked | {counts['bodies_checked']:,} |\n"
         f"| Wall-clock time, 8 cores | {wall['wall_seconds'] / 60:.1f} min |\n"
         f"| Peak memory | {wall['max_rss_kib'] / 1048576:.1f} GiB |\n"
         f"| Time per body: median / 90th / 99th percentile | < 1 ms / {t['p90_ms']} ms / {t['p99_ms']} ms |\n"
         f"| Slowest body (`{t['slowest_20'][0]['def_path']}`) | {t['slowest_20'][0]['time_ms'] / 1000:.0f} s |\n")
    s += ("\nThis is a run *without* contracts or annotations, in which most bodies fail early; "
          "a fully annotated kernel generates more constraints per function. "
          "The per-function distribution is the meaningful figure: cost is dominated by a handful of "
          "very large functions, and everything else is interactive.\n")
    (OUT / "flux-perf.md").write_text(s)

    cs = r["callees"]
    cc = json.load(open(ROOT / "prototypes/flux-census/results/callee-contracts.json"))
    fns = collections.defaultdict(collections.Counter)
    sites = collections.defaultdict(collections.Counter)
    for name, n in cs.items():
        cl = cc.get(name, {}).get("class", "unaudited")
        g = crate_group(name)
        fns[g][cl] += 1
        sites[g][cl] += n
    order = ["`core`", "`alloc`", "`ostd`", "third-party crates", "other kernel crates"]
    cols = [("callee-total", "never panics"), ("callee-conditional", "conditional"),
            ("callee-unknown", "needs study"), ("dyn/indirect", "indirect"), ("unaudited", "not yet audited")]
    s = ("| Callee crate | Distinct callees | Call sites | " + " | ".join(c[1] for c in cols) + " |\n"
         "|---|---:|---:|" + "---:|" * len(cols) + "\n")
    tf = ts = 0
    for g in order:
        nf, ns = sum(fns[g].values()), sum(sites[g].values())
        tf += nf
        ts += ns
        s += f"| {g} | {nf} | {ns:,} | " + " | ".join(str(fns[g].get(c[0], 0) + (fns[g].get('direct-panic', 0) if c[0] == 'callee-conditional' else 0)) for c in cols) + " |\n"
    s += f"| **Total** | **{tf:,}** | **{ts:,}** | " + " | ".join(
        f"**{sum(fns[g].get(c[0], 0) + (fns[g].get('direct-panic', 0) if c[0] == 'callee-conditional' else 0) for g in order)}**" for c in cols) + " |\n"
    top = sorted(cs.items(), key=lambda kv: -kv[1])
    cover150 = sum(n for _, n in top[:150])
    cover50 = sum(n for _, n in top[:50])
    s += (f"\nThe five right-hand columns count distinct callees by the classification of a source audit "
          f"of the most frequent ones. Demand is highly concentrated: the 50 most frequent callees account for "
          f"{pct(cover50, ts)} of the call sites and the 150 most frequent for {pct(cover150, ts)}.\n")
    (OUT / "contract-demand.md").write_text(s)


def flux_tables():
    d = json.load(open(ROOT / "prototypes/flux-census/results/census.json"))
    r = baseline(d)
    flux_mir(d)
    # per-module table
    s = "| Module | Bodies checked | Zero diagnostics | Share | Diagnostics |\n|---|---:|---:|---:|---:|\n"
    tb = tz = to = 0
    for m, v in sorted(r["modules"].items(), key=lambda kv: -kv[1]["bodies_checked"]):
        b, z, o = v["bodies_checked"], v["zero_errors"], v["obligations"]
        tb += b; tz += z; to += o
        s += f"| `{m}` | {b:,} | {z:,} | {100 * z / b:.0f}% | {o:,} |\n"
    s += f"| **Total** | **{tb:,}** | **{tz:,}** | **{100 * tz / tb:.0f}%** | **{to:,}** |\n"
    (OUT / "flux-modules.md").write_text(s)
    # exclusions by cause
    c = collections.Counter((e.get("feature") or e.get("reason") or "unknown") for e in d["exclusions"])
    label = {
        "unsizing coercion (check_unsize_cast)": "Unsizing coercion to a trait object (`Arc<T>` → `Arc<dyn Trait>`)",
        "macro-generated mutable access through associated type": "`bitflags`-generated forwarding methods (associated-type mismatch)",
        "existential predicate / trait-object subtyping": "Subtyping between trait-object types with existential predicates",
        "macro-generated trait-object coercion": "Macro-generated trait-object coercions",
        "associated-type projection normalization": "Associated-type projection normalisation",
        "higher-ranked dyn FnMut predicate subtyping before body check": "Higher-ranked `dyn FnMut` predicate subtyping",
        "solver timeout": "Solver timeout (20 s)",
        "return-position impl Trait / opaque type": "Return-position `impl Trait`",
    }
    s = "| Cause | Excluded items |\n|---|---:|\n"
    other = 0
    for k, n in c.most_common():
        if k in label:
            s += f"| {label[k]} | {n} |\n"
        else:
            other += n
    s += f"| Other (type inference failures, derives on trait-object fields, static initialisers, …) | {other} |\n"
    s += f"| **Total** | **{len(d['exclusions'])}** |\n"
    (OUT / "flux-exclusions.md").write_text(s)
    # top callees
    cc = json.load(open(ROOT / "prototypes/flux-census/results/callee-contracts.json"))
    names = {"callee-total": "never panics", "callee-conditional": "conditional", "callee-unknown": "needs study",
             "dyn/indirect": "indirect", "direct-panic": "panic entry point", "unaudited": "not audited"}
    s = "| Callee | Call sites | Audit |\n|---|---:|---|\n"
    for name, n in sorted(r["callees"].items(), key=lambda kv: -kv[1])[:25]:
        s += f"| `{name}` | {n:,} | {names[cc.get(name, {}).get('class', 'unaudited')]} |\n"
    (OUT / "flux-top-callees.md").write_text(s)


def census():
    """Tables of Appendix A from prototypes/taxonomy/weighted.json (written by weighted.py)."""
    d = json.load(open(ROOT / "prototypes/taxonomy/weighted.json"))
    pct = lambda x: f"{round(100 * x)}%"
    rng = lambda lo, hi: f"{round(100 * max(lo, 0))}–{round(100 * hi)}%"
    names = {"J1": "J1 Local", "J2": "J2 Caller", "J3": "J3 Callee", "J4": "J4 Type",
             "J5": "J5 Shared", "J6": "J6 Context", "J7": "J7 Structure",
             "J8": "J8 Environment", "J9": "J9 None"}
    cl = d["classes"]
    rows = ["| Class | Sites in sample | Share of sample | Estimated share of all sites | 95% interval (sampling only) |",
            "|---|---:|---:|---:|---:|"]
    for j, v in cl.items():
        rows.append(f"| **{names[j]}** | {v['sample_count']} | {pct(v['sample_share'])} | "
                    f"**{pct(v['weighted_share'])}** | {rng(*v['wilson95'])} |")
    n = d["sampled_real"]
    for label, key, js in (("J1–J5 together (values)", "J1_to_J5", ("J1", "J2", "J3", "J4", "J5")),
                           ("J6 or J7 (context or structure)", "J6_or_J7", ("J6", "J7"))):
        c = d["combined"][key]; k = sum(cl[j]["sample_count"] for j in js)
        rows.append(f"| *{label}* | {k} | {pct(k / n)} | **{pct(c['share'])}** | "
                    f"{rng(c['share'] - c['ci95_halfwidth'], c['share'] + c['ci95_halfwidth'])} |")
    (OUT / "census-weighted.md").write_text("\n".join(rows) + "\n")

    f = d.get("form")
    if not f:
        return
    fn = {"F1-unary": "a predicate on one value", "F2-intra": "a relation within one object",
          "F3-cross": "a relation across objects or collections",
          "F4-quantified": "a statement about all contents of a collection",
          "F5-temporal": "a statement about order, phase, or protocol state",
          "F0-none": "no fact (the site can fire, or depends on unvalidated input)"}
    order = ["F1-unary", "F2-intra", "F3-cross", "F4-quantified", "F5-temporal", "F0-none"]
    s = "| Form of the fact | Sites in sample | Estimated share of all sites | 95% interval (sampling only) |\n|---|---:|---:|---:|\n"
    for k in order:
        v = f["forms"][k]
        s += (f"| **{k.split('-')[0]}**: {fn[k]} | {v['sample_count']} | **{pct(v['share'])}** | "
              f"{rng(v['share'] - v['ci95_halfwidth'], v['share'] + v['ci95_halfwidth'])} |\n")
    s += "\nWhere the fact lives against the form it takes (sites in the sample):\n\n"
    s += "| Class | " + " | ".join(k.split("-")[0] for k in order) + " | Total | Stated by a local quantifier-free refinement |\n"
    s += "|---|" + "---:|" * (len(order) + 2) + "\n"
    tot = {k: 0 for k in order}; tq = 0
    for j, row in f["cross"].items():
        q, m = f["qf_by_class"][j]; tq += q
        for k in order: tot[k] += row[k]
        s += f"| {names[j]} | " + " | ".join(str(row[k]) if row[k] else "·" for k in order) + f" | {m} | {q} |\n"
    s += "| **Total** | " + " | ".join(f"**{tot[k]}**" for k in order) + f" | **{n}** | **{tq}** |\n"
    (OUT / "census-form.md").write_text(s)
    q = f["qf_local"]; a = f["class_agreement"]
    (OUT / "census-form-numbers.md").write_text(
        f"{q['sample_count']} of {n} sites in the sample, an estimated {pct(q['share'])} of all sites "
        f"({rng(q['share'] - q['ci95_halfwidth'], q['share'] + q['ci95_halfwidth'])})")
    (OUT / "census-agreement.md").write_text(f"{a['agree']} of {a['of']}")


def unwind_recovery():
    """The getppid table of the unwinding experiment, as its own script produced it."""
    src = ROOT / "prototypes" / "unwind-recovery" / "bench" / "results.md"
    if src.exists():
        (OUT / "unwind-getppid.md").write_text(src.read_text())
    src = ROOT / "prototypes" / "unwind-recovery" / "bench" / "results-same-directory.md"
    if src.exists():
        (OUT / "unwind-getppid-same-directory.md").write_text(src.read_text())


if __name__ == "__main__":
    flux_census()
    flux_tables()
    census()
    unwind_recovery()
    print("generated:", ", ".join(sorted(p.name for p in OUT.glob("*.md"))))
