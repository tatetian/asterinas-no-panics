#!/usr/bin/env python3
"""Regenerate summary.md from bugs.json. Groups are reported separately, never summed."""
import json, pathlib
HERE = pathlib.Path(__file__).parent
bugs = json.load(open(HERE / "bugs.json"))
METHODS = ["random", "review-1", "review-2", "proof"]
GROUPS = ["demonstrated", "argued", "boot-input", "hardening", "out-of-scope"]

def tick(b, m): return "yes" if m in b.get("found_by", []) else ""

lines = ["# Phase 2 and 3: panics found and fixed", "",
         "Generated from `bugs.json` by `summarize.py`. Do not edit by hand.", ""]
for g in GROUPS:
    rows = [b for b in bugs if b["group"] == g]
    if not rows: continue
    lines += [f"## Group: `{g}` ({len(rows)})", ""]
    lines += ["| id | bug | " + " | ".join(METHODS) + " |",
              "|---|---|" + "|".join(["---"] * len(METHODS)) + "|"]
    for b in rows:
        lines.append("| `%s` | %s | %s |" % (
            b["id"], b["title"], " | ".join(tick(b, m) for m in METHODS)))
    lines.append("")
    for b in rows:
        lines += [f"**{b['id']}** — {b['cause']}", "",
                  f"*Fix:* {b['fix']}", ""]
        if b.get("note"): lines += [f"*Note:* {b['note']}", ""]
        if b.get("repro"): lines += [f"*Repro:* `repro/{b['repro']}`", ""]
# overlap, within the user-triggerable groups only
triggerable = [b for b in bugs if b["group"] in ("demonstrated", "argued", "boot-input")]
by = {m: sum(1 for b in triggerable if m in b["found_by"]) for m in METHODS}
lines += ["## Finding methods", "",
          "Counts over the %d bugs (groups demonstrated, argued, boot-input):" % len(triggerable), ""]
lines += ["| method | bugs found |", "|---|---|"]
for m in METHODS:
    lines.append(f"| `{m}` | {by[m]} |")
lines.append("")
both = sum(1 for b in triggerable if "review-1" in b["found_by"] and "review-2" in b["found_by"])
lines.append(f"{both} bugs were found by both reviews; the random tester found {by['random']}.")
(HERE / "summary.md").write_text("\n".join(lines) + "\n")
print("summary.md written:", len(triggerable), "bugs")
