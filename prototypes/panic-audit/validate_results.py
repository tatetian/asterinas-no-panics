#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Cross-check persisted audit results against readobj, fresh objdump, and ELF bytes."""
import gzip
import hashlib
import json
from pathlib import Path
import re
import struct
import subprocess

from panic_audit import HERE, write_report


def main():
    results = HERE / "results"
    summary = json.loads((results / "summary.json").read_text())
    elf_path = Path(summary["elf"])
    data = elf_path.read_bytes()
    assert hashlib.sha256(data).hexdigest() == summary["sha256"]
    assert hashlib.sha256((HERE / "panic_audit.py").read_bytes()).hexdigest() == summary["audit_script_sha256"]
    image = json.loads(subprocess.check_output([
        "rust-readobj", "--elf-output-style=JSON", "--symbols", "--sections", str(elf_path)
    ], text=True))[0]
    sections = [item["Section"] for item in image["Sections"]]
    symbols = [item["Symbol"] for item in image["Symbols"]]
    function_symbols = [s for s in symbols if s["Type"]["Name"] == "Function" and s["Section"]["Value"] < len(sections)
                        and sections[s["Section"]["Value"]]["Flags"]["Value"] & 4]
    assert len(function_symbols) == summary["function_symbol_aliases"]
    assert len({s["Value"] for s in function_symbols}) == summary["total_functions"]
    assert next(s["Size"] for s in sections if s["Name"]["Name"] == ".text") == summary["text_bytes"]
    path = results / summary["sites_file"]
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt") as source:
        sites = [json.loads(line) for line in source]
    assert len(sites) == summary["panic_call_sites"]
    site_ids = {int(s["address"], 16) for s in sites}
    assert len(site_ids) == len(sites)
    # Independent decoding of the direct relative-transfer encodings in this ELF.
    for site in sites:
        pc = int(site["address"], 16)
        section = next(s for s in sections if s["Address"] <= pc < s["Address"] + s["Size"])
        offset = section["Offset"] + pc - section["Address"]
        opcode = data[offset]
        if opcode in (0xe8, 0xe9):
            size, displacement = 5, struct.unpack_from("<i", data, offset + 1)[0]
        elif opcode == 0xeb:
            size, displacement = 2, struct.unpack_from("<b", data, offset + 1)[0]
        else:
            raise AssertionError(f"Unexpected transfer encoding at {pc:#x}: {opcode:#x}")
        assert size == site["instruction_bytes"]
        assert (pc + size + displacement) % (1 << 64) == int(site["target_address"], 16)
    sink_ids = {int(s["address"], 16) for s in summary["sink_inventory"]}
    census, indirect_calls, indirect_jumps = set(), set(), set()
    transfer = re.compile(r"^\s*([0-9a-f]+):\s+(?:(?:bnd|notrack)\s+)?(call[lq]?|jmp[lq]?)\s+(.*)$")
    proc = subprocess.Popen(["rust-objdump", "-d", "--no-show-raw-insn", str(elf_path)], stdout=subprocess.PIPE, text=True)
    for line in proc.stdout:
        match = transfer.match(line)
        if not match:
            continue
        pc, mnemonic, operand = int(match[1], 16), match[2], match[3]
        if operand.startswith("*"):
            (indirect_calls if mnemonic.startswith("call") else indirect_jumps).add(pc)
        elif operand.startswith("0x"):
            target = int(operand.split()[0], 16)
            if target in sink_ids:
                census.add(pc)
    assert proc.wait() == 0
    assert census == site_ids, (len(census - site_ids), len(site_ids - census))
    assert len(indirect_calls) == summary["indirect_call_sites"]
    assert len(indirect_jumps) == summary["indirect_jump_sites"]
    with gzip.open(results / "functions.jsonl.gz", "rt") as source:
        functions = [json.loads(line) for line in source]
    nodes = {f["address"] for f in functions}
    assert all(set(f["edges"]) <= nodes for f in functions)
    # Recompute the fixed point from persisted forward edges, independently of
    # the audit's reverse adjacency BFS.
    for exclude in (False, True):
        blocked = {f["address"] for f in functions if exclude and f["sink_kind"] == "alloc"}
        reachable = {f["address"] for f in functions if f["sink_kind"] and f["address"] not in blocked}
        previous = None
        while previous != reachable:
            previous = reachable.copy()
            reachable.update(f["address"] for f in functions if f["address"] not in blocked and set(f["edges"]) & reachable)
        key = "reaches_nonalloc_sink" if exclude else "reaches_sink"
        assert reachable == {f["address"] for f in functions if f[key]}
    by_address = {f["address"]: f for f in functions}
    for exclude in (False, True):
        key = "strict_closed_direct_graph_clean_noalloc" if exclude else "strict_closed_direct_graph_clean"
        for f in functions:
            if not f[key]:
                continue
            assert not (f["indirect_calls"] or f["indirect_jumps"] or f["unresolved"] or f["trap_addresses"] or f["sink_kind"])
            assert f["cfg_complete"]
            assert all(by_address[target][key] or (exclude and by_address[target]["sink_kind"] == "alloc") for target in f["edges"])
    for mode in ("including_alloc", "excluding_alloc"):
        for stats in summary[mode].values():
            assert sum(stats[key]["count"] for key in ("can_reach_sink", "local_no_path_no_indirect", "no_direct_path_with_local_indirect")) == stats["functions"]
    assert sum(sum(row.values()) for row in summary["sites_by_kind_source_group"].values()) == len(sites)
    assert len(summary["sample"]) == 15
    for sample in summary["sample"]:
        assert "Pending" not in sample["construct"]
        source = Path(summary["source_root"]) / sample["file"]
        lines = source.read_text().splitlines()
        assert all(lines[row["line"] - 1] == row["text"] for row in sample["source_context"])
    tests = subprocess.run(["python3", "-B", str(HERE / "test_panic_audit.py")], capture_output=True, text=True, check=True)
    assert "Ran 13 tests" in tests.stderr
    validation = dict(elf_sha256=summary["sha256"], audit_script_sha256=summary["audit_script_sha256"],
                      validation_script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                      checks={
                          "readobj function aliases / distinct entries": f"{len(function_symbols)} / {summary['total_functions']} matched",
                          "readobj .text bytes": f"{summary['text_bytes']} matched",
                          "Direct-transfer targets decoded from ELF bytes": f"All {len(sites)} matched",
                          "Independent fresh objdump site census": f"All {len(census)} matched; no missing/extra entries",
                          "Independent indirect call / jump census": f"{len(indirect_calls)} / {len(indirect_jumps)} matched",
                          "Forward-edge reachability fixed points": "Both allocation modes matched reverse-BFS results",
                          "Strict clean sets": "Closed under direct edges; no local indirect/unknown/trap hazards",
                          "Metrics and table partitions": "Consistent",
                          "Source sample": "15 reviewed excerpts match current files",
                          "Regression tests": "13 passed",
                      })
    (results / "validation.json").write_text(json.dumps(validation, indent=2) + "\n")
    write_report(summary, results / "REPORT.md")
    print(json.dumps(validation["checks"], indent=2))


if __name__ == "__main__":
    main()
