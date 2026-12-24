#!/usr/bin/env python3
"""Stratum-weighted population estimates for the justification taxonomy.

The sample is stratified by syntactic kind with unequal sampling fractions (rare kinds
are over-sampled), so raw proportions among sampled sites describe the *sample*, not the
population. This script reweights each classified real site by N_k / n_k for its kind k.
"""
import collections, json, math, pathlib

H = pathlib.Path(__file__).parent
sites = [json.loads(l) for l in open(H / "sites.jsonl")]
cls = []
for i in range(3):
    cls += [json.loads(l) for l in open(H / f"classified-{i}.jsonl")]
N = collections.Counter(s["kind"] for s in sites)
n = collections.Counter(c["kind"] for c in cls)
w = {k: N[k] / n[k] for k in n}

real = [c for c in cls if c["is_panic_site"]]
est_total = sum(w[c["kind"]] for c in real)
by = collections.defaultdict(float)
raw = collections.Counter()
for c in real:
    j = c["class"].split("-")[0]
    by[j] += w[c["kind"]]
    raw[j] += 1

def var_prop(j, member=None):
    # stratified estimator of a domain proportion: linearised variance, per stratum.
    # `member` generalises the indicator (default: class == j), e.g. to a union of classes.
    v = 0.0
    if member is None:
        member = lambda c: c["class"].split("-")[0] == j
        p = by[j] / est_total
    else:
        p = sum(w[c["kind"]] for c in real if member(c)) / est_total
    for k in n:
        zs = [((1 if member(c) else 0) - p) if c["is_panic_site"] else 0.0
              for c in cls if c["kind"] == k]
        if len(zs) < 2:
            continue
        m = sum(zs) / len(zs)
        s2 = sum((z - m) ** 2 for z in zs) / (len(zs) - 1)
        fpc = 1 - n[k] / N[k]
        v += (N[k] ** 2) * fpc * s2 / n[k]
    return v / est_total ** 2

out = {"estimated_real_sites": round(est_total, 1), "candidates": len(sites),
       "sampled": len(cls), "sampled_real": len(real), "classes": {}}
print(f"candidates {len(sites)}, sampled {len(cls)}, real in sample {len(real)}, "
      f"estimated real sites {est_total:.0f}")
print("| Class | Sample share | Weighted estimate | ±95% |\n|---|---:|---:|---:|")
for j in sorted(by):
    p = by[j] / est_total
    se = math.sqrt(var_prop(j))
    out["classes"][j] = {"sample_count": raw[j], "sample_share": raw[j] / len(real),
                         "weighted_share": p, "ci95_halfwidth": 1.96 * se}
    print(f"| {j} | {raw[j]} ({100 * raw[j] / len(real):.0f}%) | {100 * p:.1f}% | ±{100 * 1.96 * se:.1f} |")
cp = collections.defaultdict(float)
for c in real:
    cp[c["can_panic"]] += w[c["kind"]]
out["can_panic"] = {k: v / est_total for k, v in cp.items()}
print({k: f"{100 * v / est_total:.1f}%" for k, v in cp.items()})

# --- additions after review 3 ---------------------------------------------------------
def var_total(ind):
    """Variance of a stratified estimate of a population total sum_k N_k * mean_k(ind)."""
    v = 0.0
    for k in n:
        zs = [1.0 if ind(c) else 0.0 for c in cls if c["kind"] == k]
        if len(zs) < 2:
            continue
        m = sum(zs) / len(zs)
        s2 = sum((z - m) ** 2 for z in zs) / (len(zs) - 1)
        v += (N[k] ** 2) * (1 - n[k] / N[k]) * s2 / n[k]
    return v

def union(names):
    return lambda c: c["class"].split("-")[0] in names

# 1. Context-or-structure as one class: the J6/J7 boundary is a matter of proof strategy.
p67 = (by["J6"] + by["J7"]) / est_total
hw67 = 1.96 * math.sqrt(var_prop(None, union({"J6", "J7"})))
p15 = sum(by[j] for j in ("J1", "J2", "J3", "J4", "J5")) / est_total
hw15 = 1.96 * math.sqrt(var_prop(None, union({"J1", "J2", "J3", "J4", "J5"})))
# 2. Interval on the population size (number of real sites).
hwN = 1.96 * math.sqrt(var_total(lambda c: c["is_panic_site"]))
# 3. Sites judged able to fire ("yes" or "maybe"): total and interval.
fire = lambda c: c["is_panic_site"] and c["can_panic"] in ("yes", "maybe")
n_fire = sum(1 for c in cls if fire(c))
t_fire = sum(w[c["kind"]] for c in cls if fire(c))
hw_fire = 1.96 * math.sqrt(var_total(fire))
# 4. Wilson interval on an effective sample size, for classes too small for the normal
#    approximation (design effect taken from the class's own variance).
def wilson(p, neff, z=1.96):
    d = 1 + z * z / neff
    c = (p + z * z / (2 * neff)) / d
    h = z * math.sqrt(p * (1 - p) / neff + z * z / (4 * neff * neff)) / d
    return max(0.0, c - h), min(1.0, c + h)
for j in out["classes"]:
    p = out["classes"][j]["weighted_share"]
    se = out["classes"][j]["ci95_halfwidth"] / 1.96
    neff = p * (1 - p) / se ** 2 if se > 0 else len(real)
    lo, hi = wilson(p, neff)
    out["classes"][j]["wilson95"] = [lo, hi]
out["combined"] = {"J6_or_J7": {"share": p67, "ci95_halfwidth": hw67},
                   "J1_to_J5": {"share": p15, "ci95_halfwidth": hw15}}
out["population_ci95_halfwidth"] = hwN
out["can_fire"] = {"sampled_sites": n_fire, "estimated_sites": t_fire, "ci95_halfwidth": hw_fire}
print(f"J6 or J7: {100*p67:.1f}% ± {100*hw67:.1f};  J1..J5: {100*p15:.1f}% ± {100*hw15:.1f}")
print(f"population: {est_total:.0f} ± {hwN:.0f};  can fire (yes/maybe): {n_fire} sampled, "
      f"{t_fire:.0f} ± {hw_fire:.0f} estimated")
print({j: [round(100 * x, 1) for x in out["classes"][j]["wilson95"]] for j in out["classes"]})
# 5. Second axis: the logical form of the fact (form.jsonl, an independent classification).
fp = H / "form.jsonl"
if fp.exists():
    form = {r["id"]: r for r in map(json.loads, open(fp))}
    in_form = lambda pred: (lambda c: c["is_panic_site"] and c["id"] in form and pred(form[c["id"]]))
    def share(pred):
        m = in_form(pred)
        p = sum(w[c["kind"]] for c in real if m(c)) / est_total
        return {"sample_count": sum(1 for c in real if m(c)), "share": p,
                "ci95_halfwidth": 1.96 * math.sqrt(var_prop(None, m))}
    forms = sorted({r["form"] for r in form.values()})
    out["form"] = {
        "forms": {f: share(lambda r, f=f: r["form"] == f) for f in forms},
        "qf_local": share(lambda r: r["qf_local"]),
        "class_agreement": {"agree": sum(1 for r in form.values() if r["agree_class"]),
                            "of": len(form)},
        "cross": {j: {f: sum(1 for c in real if c["class"].split("-")[0] == j
                             and form[c["id"]]["form"] == f) for f in forms}
                  for j in sorted(by)},
        "qf_by_class": {j: [sum(1 for c in real if c["class"].split("-")[0] == j
                                and form[c["id"]]["qf_local"]), raw[j]] for j in sorted(by)},
    }
    print("form:", {f: f"{100*v['share']:.1f}±{100*v['ci95_halfwidth']:.1f}"
                    for f, v in out["form"]["forms"].items()},
          "qf_local:", f"{100*out['form']['qf_local']['share']:.1f}"
          f"±{100*out['form']['qf_local']['ci95_halfwidth']:.1f}")
json.dump(out, open(H / "weighted.json", "w"), indent=1)
