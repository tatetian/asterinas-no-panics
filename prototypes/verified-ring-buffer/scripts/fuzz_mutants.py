#!/usr/bin/env python3
"""Runs each code mutant on the host against the model of OSTD and compares what
happens with the verifier's verdict.

Usage: fuzz_mutants.py <mutants.json> <lib.rs> <host-model dir> <out.json>

For every mutant of kind `code` the mutated `lib.rs` is put into the harness and the
random tests are run in release mode:

  PANICS      a `nopanic_*` test fails when built with `--cfg panics_only`: the crate
              or the model of OSTD panicked. In this mode the tests make no assertion
              of their own about the values the crate returns.
  NO-PANIC    all `nopanic_*` tests pass in that mode
  BUILD-FAIL  the mutant does not compile

and, separately, whether the same tests fail when they also check what the signatures
promise (`signatures`), and whether the `model_*` test (queue behaviour) notices the
mutant (`queue_test`). `where` is the source location of the panic.
"""
import json, os, pathlib, re, subprocess, sys

mutants = json.load(open(sys.argv[1]))
orig = pathlib.Path(sys.argv[2]).read_text()
host = pathlib.Path(sys.argv[3])
dst = host / "harness/src/lib.rs"
base_env = dict(os.environ,
                CARGO_TARGET_DIR=os.environ.get("CARGO_TARGET_DIR", "/root/no-panic-tools/target-host9"))
lines = orig.split("\n")

def run(filter_, panics_only=False):
    env = dict(base_env, RUSTFLAGS="--cfg ktest" + (" --cfg panics_only" if panics_only else ""))
    r = subprocess.run(["cargo", "+nightly-2026-11-23", "test", "--release", "--offline", "--lib", "--", filter_],
                       cwd=host / "harness", env=env, capture_output=True, text=True, timeout=900)
    out = r.stdout + r.stderr
    if "could not compile" in out or re.search(r"^error(\[E\d+\])?:", out, re.M) and "test result" not in out:
        return "BUILD-FAIL", ""
    m = re.search(r"panicked at ([^\n]*):\n([^\n]*)", out)
    return ("FAIL" if r.returncode else "PASS"), ((m.group(1) + " | " + m.group(2))[:160] if m else "")

results = []
try:
    for m in mutants:
        if m["kind"] != "code" or m["new_line"] is None:
            continue
        ls = list(lines)
        assert ls[m["line"] - 1].strip() == m["original"], (m["id"], ls[m["line"] - 1])
        ls[m["line"] - 1] = m["new_line"]
        dst.write_text("\n".join(ls))
        nopanic, msg = run("nopanic", panics_only=True)
        sigs, _ = ("", "") if nopanic == "BUILD-FAIL" else run("nopanic")
        model, _ = ("", "") if nopanic == "BUILD-FAIL" else run("model")
        fuzz = {"FAIL": "PANICS", "PASS": "NO-PANIC", "BUILD-FAIL": "BUILD-FAIL"}[nopanic]
        results.append({"id": m["id"], "line": m["line"], "original": m["original"], "mutation": m["mutation"],
                        "flux": m["status"], "fuzz": fuzz, "panic": msg,
                        "signatures": {"FAIL": "violated", "PASS": "hold", "": ""}[sigs],
                        "queue_test": {"FAIL": "notices", "PASS": "does not notice", "": ""}[model]})
        print(m["id"], m["line"], m["status"], fuzz, results[-1]["queue_test"], "|", msg[:70], flush=True)
finally:
    dst.write_text(orig)
json.dump(results, open(sys.argv[4], "w"), indent=1)
import collections
print(collections.Counter((r["flux"], r["fuzz"]) for r in results))
