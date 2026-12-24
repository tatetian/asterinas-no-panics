#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Audit direct panic paths in an x86-64 ELF, using only Python and binutils/LLVM."""

import argparse
import bisect
from collections import Counter, defaultdict, deque
from dataclasses import dataclass, field
import gzip
import hashlib
import json
import os
from pathlib import Path
import random
import re
import shutil
import struct
import subprocess
import sys
import time
import tomllib

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
DEFAULT_ELF = ROOT / "target/x86_64-unknown-none/release/asterinas-osdk-bin"
KINDS = ["explicit", "assert", "unwrap_option", "expect_option", "unwrap_result",
         "bounds", "slice_index", "arith", "refcell", "alloc", "other"]
GROUPS = ["aster-core", "other kernel", "ostd", "core", "alloc", "third-party", "other/unknown"]
INSN = re.compile(r"^\s*([0-9a-f]+):\s+((?:[0-9a-f]{2}\s+)+)\s*(\S+)(?:\s+(.*))?$")
TARGET = re.compile(r"^0x([0-9a-f]+)(?:\s|$)")


def run(args, **kwargs):
    return subprocess.run([str(a) for a in args], check=True, text=True, **kwargs)


def log(message):
    print(message, file=sys.stderr, flush=True)


class Elf:
    """The small ELF64 little-endian subset required for sections and symbols."""

    def __init__(self, path):
        self.data = path.read_bytes()
        if self.data[:6] != b"\x7fELF\x02\x01":
            raise ValueError("Expected little-endian ELF64")
        header = struct.unpack_from("<HHIQQQIHHHHHH", self.data, 16)
        if header[1] != 62:
            raise ValueError("Only x86-64 is supported")
        self.entry = header[3]
        shoff, entsize, count, names_index = header[5], header[10], header[11], header[12]
        if count == 0 or names_index == 0xffff:
            raise ValueError("Extended ELF section numbering is unsupported")
        raw = [struct.unpack_from("<IIQQQQIIQQ", self.data, shoff + i * entsize) for i in range(count)]
        names = self.data[raw[names_index][4]:raw[names_index][4] + raw[names_index][5]]
        self.sections = []
        for i, s in enumerate(raw):
            self.sections.append(dict(index=i, name=self.string(names, s[0]), type=s[1],
                                      flags=s[2], address=s[3], offset=s[4], size=s[5],
                                      link=s[6], entsize=s[9]))
        self.symbols = []
        for s in self.sections:
            if s["type"] != 2:
                continue
            strings = self.section_data(self.sections[s["link"]])
            for off in range(s["offset"], s["offset"] + s["size"], s["entsize"]):
                name, info, other, section, address, size = struct.unpack_from("<IBBHQQ", self.data, off)
                if section == 0 or section >= len(self.sections):
                    continue
                self.symbols.append(dict(name=self.string(strings, name), type=info & 15,
                                         section=section, address=address, size=size))

    @staticmethod
    def string(data, offset):
        return data[offset:data.index(b"\0", offset)].decode("utf-8", "replace")

    def section_data(self, section):
        return self.data[section["offset"]:section["offset"] + section["size"]]


@dataclass(slots=True)
class Instruction:
    address: int
    size: int
    mnemonic: str
    operand: str
    target: int | None
    indirect: bool

    @property
    def call(self):
        return self.mnemonic in ("call", "callq", "calll", "lcall", "lcallq")

    @property
    def jump(self):
        return self.mnemonic in ("jmp", "jmpq", "jmpl", "ljmp", "ljmpq")

    @property
    def conditional(self):
        return (self.mnemonic.startswith("j") and not self.jump) or self.mnemonic.startswith("loop")


@dataclass
class Function:
    address: int
    size: int
    name: str
    aliases: list
    section: str
    symbol_type: str
    inferred_size: bool = False
    instructions: list = field(default_factory=list)
    edges: set = field(default_factory=set)
    transfers: list = field(default_factory=list)
    indirect_calls: int = 0
    indirect_jumps: int = 0
    unresolved: list = field(default_factory=list)
    sink: str | None = None
    evidence: str | None = None
    nonalloc_sink: bool = False
    trap_addresses: list = field(default_factory=list)
    cfg_complete: bool = False


def demangled_names(elf_path, tmp):
    path = tmp / "symbols.txt"
    with path.open("w") as out:
        run(["rust-nm", "--defined-only", "--demangle", "--print-size", "--numeric-sort", elf_path], stdout=out)
    result = defaultdict(list)
    for line in path.read_text().splitlines():
        match = re.match(r"^([0-9a-f]+)\s+([0-9a-f]+)\s+([tTwW])\s+(.+)$", line)
        if match:
            result[int(match[1], 16)].append(match[4])
    return result


def functions_from_symbols(elf, names):
    groups = defaultdict(list)
    for s in elf.symbols:
        section = elf.sections[s["section"]]
        if s["type"] == 2 and section["flags"] & 4:
            groups[s["address"]].append(s)
    functions = []
    for address, symbols in sorted(groups.items()):
        aliases = sorted(set(names.get(address, [s["name"] for s in symbols])))
        functions.append(Function(address, max(s["size"] for s in symbols), aliases[0], aliases,
                                  elf.sections[symbols[0]["section"]]["name"], "STT_FUNC"))
    starts = [f.address for f in functions]
    # Assembly entry points are often STT_NOTYPE. Preserve uncovered labels as
    # explicit extra graph nodes, without inflating the STT_FUNC denominator.
    labels = defaultdict(list)
    for s in elf.symbols:
        section = elf.sections[s["section"]]
        if s["type"] != 0 or not section["flags"] & 4:
            continue
        i = bisect.bisect_right(starts, s["address"]) - 1
        if i >= 0 and s["address"] < functions[i].address + functions[i].size:
            continue
        if s["address"] in groups or not s["name"]:
            continue
        labels[s["address"]].append(s)
    for address, symbols in labels.items():
        aliases = sorted(set(names.get(address, [s["name"] for s in symbols])))
        functions.append(Function(address, max(s["size"] for s in symbols), aliases[0], aliases,
                                  elf.sections[symbols[0]["section"]]["name"], "STT_NOTYPE"))
    functions.sort(key=lambda f: f.address)
    sections = {s["name"]: s for s in elf.sections}
    for i, f in enumerate(functions):
        if not f.size:
            end = sections[f.section]["address"] + sections[f.section]["size"]
            if i + 1 < len(functions) and functions[i + 1].section == f.section:
                end = functions[i + 1].address
            f.size, f.inferred_size = end - f.address, True
    return functions


def parse_instruction(line):
    match = INSN.match(line)
    if not match:
        return None
    address, raw, mnemonic, operand = match.groups()
    operand = (operand or "").strip()
    # objdump prints instruction prefixes as a separate mnemonic token.
    while mnemonic in ("bnd", "notrack", "rep", "repz", "repnz", "lock", "data16", "addr32") and operand:
        parts = operand.split(None, 1)
        mnemonic, operand = parts[0], parts[1] if len(parts) > 1 else ""
    target = TARGET.match(operand)
    return Instruction(int(address, 16), len(raw.split()), mnemonic, operand,
                       int(target[1], 16) if target else None, operand.startswith("*"))


def disassemble(elf_path, functions, tmp):
    path = tmp / "disassembly.txt"
    with path.open("w") as out:
        run(["rust-objdump", "-d", "--demangle", elf_path], stdout=out)
    starts = [f.address for f in functions]
    gaps, gap_mnemonics, parsed, unknown_lines = Counter(), Counter(), 0, []
    unowned_transfers = []
    section = ""
    with path.open() as source:
        for line in source:
            if line.startswith("Disassembly of section "):
                section = line.strip().removeprefix("Disassembly of section ").removesuffix(":")
            inst = parse_instruction(line)
            if inst is None:
                if re.match(r"^\s*[0-9a-f]+:", line):
                    unknown_lines.append(line.strip())
                continue
            parsed += 1
            i = bisect.bisect_right(starts, inst.address) - 1
            if i >= 0 and functions[i].address <= inst.address < functions[i].address + functions[i].size:
                functions[i].instructions.append(inst)
            else:
                gaps[section] += inst.size
                gap_mnemonics[inst.mnemonic] += 1
                if inst.call or inst.jump or inst.conditional:
                    unowned_transfers.append(dict(address=hex(inst.address), instruction=inst.mnemonic + " " + inst.operand))
    return dict(parsed_instructions=parsed, unowned_disassembled_bytes=dict(gaps),
                unowned_instruction_mnemonics=dict(gap_mnemonics),
                unowned_control_transfers=unowned_transfers, unparsed_instruction_lines=unknown_lines)


def build_graph(functions):
    starts = [f.address for f in functions]
    by_address = {f.address: f for f in functions}

    def owner(address):
        if address is None:
            return None
        i = bisect.bisect_right(starts, address) - 1
        if i >= 0 and address < functions[i].address + functions[i].size:
            return functions[i]
        return None

    for f in functions:
        instructions = f.instructions
        addresses = {i.address for i in instructions}
        f.cfg_complete = bool(instructions) and instructions[0].address == f.address
        for i, inst in enumerate(instructions):
            if inst.mnemonic in ("ud2", "ud1"):
                f.trap_addresses.append(inst.address)
            if inst.mnemonic in ("<unknown>", "(bad)"):
                f.unresolved.append(dict(address=hex(inst.address), reason="unknown instruction"))
            if inst.call or inst.jump or inst.conditional:
                if inst.indirect:
                    if inst.call:
                        f.indirect_calls += 1
                    else:
                        f.indirect_jumps += 1
                    continue
                target = owner(inst.target)
                if inst.target is None or target is None:
                    f.unresolved.append(dict(address=hex(inst.address), reason="unresolved direct transfer",
                                             instruction=inst.mnemonic + " " + inst.operand))
                elif inst.call or target is not f or (inst.jump and inst.target == f.address):
                    f.edges.add(target.address)
                    f.transfers.append((inst, target.address))
                elif inst.target not in addresses:
                    f.unresolved.append(dict(address=hex(inst.address), reason="branch to undecoded address"))
            # Cross-symbol fallthrough matters for outlined/assembly code.
            terminal = inst.jump or inst.mnemonic.startswith(("ret", "iret", "lret")) or inst.mnemonic in ("ud2", "ud1")
            if not terminal:
                following = inst.address + inst.size
                if following not in addresses:
                    target = by_address.get(following)
                    if target and target is not f:
                        f.edges.add(target.address)
                        f.transfers.append((Instruction(inst.address, inst.size, "fallthrough", "", following, False), target.address))
                    else:
                        f.cfg_complete = False
        # Mixed-mode boot code cannot be validated by x86-64 disassembly.
        if f.section != ".text" or f.symbol_type != "STT_FUNC" or f.inferred_size:
            f.cfg_complete = False
    return owner


def named_sink(name):
    name = re.sub(r" \(\.llvm\..*\)$", "", name)
    if (name.startswith(("alloc::raw_vec::capacity_overflow", "alloc::raw_vec::handle_error",
                         "alloc::alloc::handle_alloc_error", "ostd::mm::heap::handle_alloc_error"))
            or re.search(r"(?:^|::)__rust_alloc_error_handler$", name)):
        return "alloc"
    if name.startswith("core::result::unwrap_failed"):
        return "unwrap_result"
    if name.startswith("core::option::unwrap_failed"):
        return "unwrap_option"
    if name.startswith("core::option::expect_failed"):
        return "expect_option"
    if name.startswith(("core::cell::panic_already_borrowed", "core::cell::panic_already_mutably_borrowed")):
        return "refcell"
    if (re.match(r"core::slice::index::[^<]*fail", name)
            or name.startswith(("core::slice::copy_from_slice_impl::len_mismatch_fail",
                                 "core::str::slice_error_fail"))):
        return "slice_index"
    if name.startswith("core::panicking::"):
        part = name.removeprefix("core::panicking::")
        if part.startswith("panic_const::"):
            return "arith"
        if part.startswith(("assert_failed", "assert_matches_failed")):
            return "assert"
        if part.startswith("panic_bounds_check"):
            return "bounds"
        if part.startswith(("panic", "unreachable_", "unimplemented_", "todo_")):
            return "explicit"
    if (name in ("rust_begin_unwind", "__rustc::rust_begin_unwind", "__ostd_panic_handler", "abort", "__rust_abort")
            or name.startswith(("ostd::panic::abort", "aster_core::thread::oops::panic_handler",
                                "core::slice::sort::shared::smallsort::panic_on_ord_violation",
                                "alloc::rcs::arc::panic_arc_overflow", "ostd::mm::dma::util::panic_page_convert_error"))):
        return "other"
    return None


def must_hit_sink(function, sinks, owner, allow_returning_calls=False):
    """Least fixed point: finite local paths end at a sink.

    Discovery rejects non-sink calls: a normal nonreturning callee (poweroff,
    scheduling) followed by unreachable! must not make its caller a panic sink.
    The relaxed mode is used only to diagnose already-named runtime APIs.

    Cycles, indirect transfers, returns, unknown targets and decoding gaps never
    prove a node. A call into the middle of a sink is deliberately not sufficient.
    """
    instructions = function.instructions
    if not instructions or function.section != ".text":
        return False
    by_pc = {inst.address: inst for inst in instructions}
    good = set()
    changed = True
    while changed:
        changed = False
        for inst in reversed(instructions):
            if inst.address in good or inst.indirect:
                continue
            if inst.mnemonic in ("ud2", "ud1"):
                proven = True
            elif inst.mnemonic.startswith(("ret", "iret", "lret")) or inst.mnemonic in ("hlt", "int3", "<unknown>", "(bad)", "sysretq", "sysexit"):
                proven = False
            else:
                def target_good(target):
                    if target is None:
                        return False
                    return target in good or (target not in by_pc and target in sinks)
                following = inst.address + inst.size
                if inst.jump:
                    proven = target_good(inst.target)
                elif inst.conditional:
                    proven = target_good(inst.target) and target_good(following)
                elif inst.call:
                    proven = inst.target in sinks or (allow_returning_calls and owner(inst.target) is not None and target_good(following))
                else:
                    proven = target_good(following)
            if proven:
                good.add(inst.address)
                changed = True
    return function.address in good


def identify_sinks(functions, owner):
    for f in functions:
        kinds = {named_sink(n) for n in f.aliases} - {None}
        if len(kinds) > 1:
            raise ValueError(f"Conflicting sink aliases: {f.aliases}")
        if kinds:
            f.sink = kinds.pop()
            f.nonalloc_sink = f.sink != "alloc"
            f.evidence = "named runtime failure API / inspected handler or abort implementation"
    # Only add genuinely unavoidable wrappers in the local CFG abstraction;
    # merely having a path to a handler does not make a function a sink.
    changed = True
    while changed:
        changed = False
        all_sinks = {f.address for f in functions if f.sink}
        nonalloc = {f.address for f in functions if f.nonalloc_sink}
        for f in functions:
            if f.sink or not must_hit_sink(f, all_sinks, owner):
                continue
            f.nonalloc_sink = must_hit_sink(f, nonalloc, owner)
            f.sink = "other" if f.nonalloc_sink else "alloc"
            f.evidence = "local CFG least fixed point: every modeled path hits a sink/trap; non-sink calls, indirect transfers and cycles rejected"
            changed = True
    return [f for f in functions if f.sink]


def reverse_reachable(seeds, functions, blocked=frozenset()):
    reverse = defaultdict(set)
    for f in functions:
        if f.address not in blocked:
            for target in f.edges - blocked:
                reverse[target].add(f.address)
    visited = set(seeds) - blocked
    queue = deque(visited)
    while queue:
        for parent in reverse[queue.popleft()] - visited:
            visited.add(parent)
            queue.append(parent)
    return visited


class Crates:
    def __init__(self, root):
        self.root = root
        self.packages = []
        # Discover manifests without traversing build output or hidden directories.
        for directory, dirs, files in os.walk(root):
            dirs[:] = [d for d in dirs if not d.startswith(".") and d not in ("target", "no-panic")]
            if "Cargo.toml" not in files:
                continue
            try:
                package = tomllib.loads((Path(directory) / "Cargo.toml").read_text()).get("package", {})
                if isinstance(package.get("name"), str):
                    relative = Path(directory).relative_to(root).as_posix()
                    self.packages.append((relative, package["name"]))
            except (OSError, tomllib.TOMLDecodeError):
                pass
        self.packages.sort(key=lambda pair: len(pair[0]), reverse=True)
        self.by_symbol = {name.replace("-", "_"): name for _, name in self.packages}

    def symbol(self, name):
        match = re.match(r"[<&\s]*(?:mut\s+)?([A-Za-z_][A-Za-z_0-9]*)::", name)
        return self.by_symbol.get(match[1], match[1]) if match else "unknown"

    def source(self, path):
        if not path or path == "??":
            return "unknown", "other/unknown", "unknown"
        normalized = path.replace("\\", "/")
        for crate in ("core", "alloc", "std", "compiler_builtins"):
            if f"/library/{crate}/" in normalized or normalized.startswith(f"library/{crate}/"):
                return crate, crate if crate in ("core", "alloc") else "other/unknown", normalized
        registry = re.search(r"/(?:registry/src/[^/]+|vendor)/([^/]+?)(?:-\d[^/]*)?/", normalized)
        if registry:
            return registry[1], "third-party", normalized
        relative = normalized
        root_prefix = str(self.root) + "/"
        if relative.startswith(root_prefix):
            relative = relative[len(root_prefix):]
        else:
            # Accommodate a build in another checkout; preserve original frame path.
            match = re.search(r"(?:^|/)((?:kernel|ostd|osdk|libs|components)/.*)", relative)
            if match:
                relative = match[1]
        for directory, name in self.packages:
            if relative.startswith(directory + "/"):
                group = ("aster-core" if name == "aster-core" else "other kernel" if directory.startswith("kernel")
                         else "ostd" if directory == "ostd" else "other/unknown")
                return name, group, relative
        if "/.cargo/git/checkouts/" in normalized:
            match = re.search(r"/checkouts/(.+)-[0-9a-f]+/", normalized)
            return match[1] if match else "unknown-git-crate", "third-party", normalized
        return "unknown", "other/unknown", relative


def symbolize(elf_path, addresses, tmp):
    tool = shutil.which("addr2line")
    if not tool:
        raise RuntimeError("GNU addr2line with -i support is required")
    input_path, output_path = tmp / "addresses.txt", tmp / "lines.txt"
    input_path.write_text("".join(f"{address:#x}\n" for address in addresses))
    with input_path.open() as inp, output_path.open("w") as out:
        run([tool, "-a", "-f", "-C", "-i", "-e", elf_path], stdin=inp, stdout=out)
    frames, current = {}, None
    lines = iter(output_path.read_text().splitlines())
    for line in lines:
        if re.fullmatch(r"0x[0-9a-fA-F]+", line):
            current = int(line, 16)
            frames[current] = []
        else:
            location = next(lines)
            match = re.match(r"^(.*):(\d+|\?)(?:\s+\(discriminator (\d+)\))?$", location)
            frames[current].append(dict(function=line, file=match[1] if match else location,
                                        line=int(match[2]) if match and match[2].isdigit() else 0,
                                        discriminator=int(match[3]) if match and match[3] else None))
    if set(frames) != set(addresses):
        raise RuntimeError("Symbolizer output does not cover requested addresses")
    return frames, run([tool, "--version"], capture_output=True).stdout.splitlines()[0]


def error_type(name):
    marker = "core::result::unwrap_failed::<"
    if marker not in name:
        return None
    text = name.split(marker, 1)[1]
    depth = 1
    for i, char in enumerate(text):
        if char == "<":
            depth += 1
        elif char == ">":
            depth -= 1
            if depth == 0:
                return text[:i]
    return None


def collect_sites(functions, crates):
    by_address = {f.address: f for f in functions}
    sites = []
    for f in functions:
        for inst, target in f.transfers:
            sink = by_address[target]
            if not sink.sink or not (inst.call or inst.jump):
                continue
            sites.append(dict(address=hex(inst.address), instruction=inst.mnemonic,
                              instruction_bytes=inst.size, target_address=hex(inst.target),
                              target_is_entry=inst.target == target,
                              sink_address=hex(target), sink=sink.name, kind=sink.sink,
                              error_type=error_type(sink.name), function_address=hex(f.address),
                              function=f.name, symbol_crate=crates.symbol(f.name),
                              containing_function_is_sink=f.sink is not None))
    return sorted(sites, key=lambda site: int(site["address"], 16))


def block_proxy(functions, sites):
    site_addresses = {int(site["address"], 16) for site in sites}
    blocks = []
    for f in functions:
        if not f.instructions:
            continue
        leaders = {f.address}
        for inst in f.instructions:
            if inst.jump or inst.conditional:
                if inst.target is not None:
                    leaders.add(inst.target)
            if inst.call or inst.jump or inst.conditional or inst.mnemonic.startswith(("ret", "iret")):
                leaders.add(inst.address + inst.size)
        size, start = 0, f.address
        for inst in f.instructions:
            if inst.address in leaders:
                start, size = inst.address, 0
            size += inst.size
            if inst.address in site_addresses:
                blocks.append(dict(start=hex(start), end=hex(inst.address + inst.size), bytes=size,
                                   site=hex(inst.address)))
                size = 0
    return dict(bytes=sum(b["bytes"] for b in blocks), blocks=len(blocks),
                sink_transfer_instruction_bytes=sum(s["instruction_bytes"] for s in sites),
                definition="Sum of decoded straight-line fragments ending at sink call/jmp; split at branch targets and after every call/branch. Not removable code size.")


def write_jsonl(path, records, compress=False):
    opener = gzip.open if compress else open
    with opener(path, "wt", encoding="utf-8") as out:
        for record in records:
            out.write(json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n")


def sample_sources(sites, crates, seed):
    candidates = [s for s in sites if s["source_crate"] == "aster-core" and s["innermost"]["line"] > 0]
    samples = random.Random(seed).sample(candidates, min(15, len(candidates)))
    result = []
    for site in samples:
        frame = site["innermost"]
        _, _, relative = crates.source(frame["file"])
        path = crates.root / relative
        number = frame["line"]
        lines = path.read_text().splitlines() if path.is_file() else []
        context = [{"line": i + 1, "text": lines[i]} for i in range(max(0, number - 4), min(len(lines), number + 3))]
        result.append(dict(address=site["address"], kind=site["kind"], file=relative, line=number,
                           function=site["function"], source_context=context,
                           construct="Pending manual inspection; see source context"))
    return result


def metric(functions, reached, local_clean, strict_clean, directly):
    ids = {f.address for f in functions}
    def count(values):
        n = len(ids & values)
        return dict(count=n, fraction=n / len(ids) if ids else 0)
    return dict(functions=len(ids), directly_contains_site=count(directly), can_reach_sink=count(reached),
                local_no_path_no_indirect=count(local_clean), strict_closed_direct_graph_clean=count(strict_clean),
                no_direct_path_with_local_indirect=count(ids - reached - local_clean),
                indirect_call_sites=sum(f.indirect_calls for f in functions),
                indirect_jump_sites=sum(f.indirect_jumps for f in functions))


def analyze(args):
    tmp, results = HERE / "tmp", HERE / "results"
    tmp.mkdir(exist_ok=True)
    results.mkdir(exist_ok=True)
    elf = None
    for attempt in range(2):
        if args.elf.is_file():
            elf = Elf(args.elf)
            if any(s["name"] == ".debug_line" and s["size"] for s in elf.sections):
                break
        if attempt == 0:
            log("ELF missing or lacking .debug_line; waiting two minutes before retry (no build).")
            for _ in range(4):
                time.sleep(30)
                log("Still waiting for the supplied ELF.")
    else:
        raise RuntimeError("ELF missing or lacking .debug_line after retry")
    digest = hashlib.sha256(elf.data).hexdigest()
    initial_stat = args.elf.stat()
    log("Reading symbols and disassembling ELF...")
    functions = functions_from_symbols(elf, demangled_names(args.elf, tmp))
    diagnostics = disassemble(args.elf, functions, tmp)
    diagnostics["overlapping_symbol_regions"] = [dict(first=hex(a.address), second=hex(b.address))
        for a, b in zip(functions, functions[1:]) if a.address + a.size > b.address]
    diagnostics["raw_stt_func_symbols"] = sum(s["type"] == 2 and bool(elf.sections[s["section"]]["flags"] & 4) for s in elf.symbols)
    owner = build_graph(functions)
    overlap_addresses = {int(item[key], 16) for item in diagnostics["overlapping_symbol_regions"] for key in ("first", "second")}
    for function in functions:
        if function.address in overlap_addresses or "::" not in function.name:
            function.cfg_complete = False
    log(f"Building graph over {len(functions)} symbol regions; inspecting sink wrappers...")
    sinks = identify_sinks(functions, owner)
    crates = Crates(args.root)
    sites = collect_sites(functions, crates)
    log(f"Symbolizing {len(sites)} sites in one addr2line batch...")
    frames, symbolizer_version = symbolize(args.elf, [int(s["address"], 16) for s in sites], tmp)
    for site in sites:
        stack = frames[int(site["address"], 16)]
        site["frames"] = stack
        site["innermost"], site["outermost"] = stack[0], stack[-1]
        crate, group, relative = crates.source(stack[0]["file"])
        site["source_crate"], site["source_crate_group"], site["source_file"] = crate, group, relative
        site["source_module"] = relative.removeprefix("kernel/core/src/").split("/")[0].removesuffix(".rs") if crate == "aster-core" else None
        site["outermost_source_crate"] = crates.source(stack[-1]["file"])[0]
        site["nearest_aster_core_frame"] = next((frame for frame in stack if crates.source(frame["file"])[0] == "aster-core" and frame["line"]), None)
    all_ids = {f.address for f in functions}
    alloc_ids = {f.address for f in sinks if f.sink == "alloc"}
    trap_functions = {f.address for f in functions if f.trap_addresses}
    reached = reverse_reachable({f.address for f in sinks}, functions)
    reached_noalloc = reverse_reachable({f.address for f in sinks if f.nonalloc_sink}, functions, alloc_ids)
    indirect = {f.address for f in functions if f.indirect_calls or f.indirect_jumps}
    uncertain = {f.address for f in functions if f.unresolved or not f.cfg_complete}
    local_clean = all_ids - reached - indirect
    local_clean_noalloc = all_ids - reached_noalloc - indirect
    strict_clean = all_ids - reached - reverse_reachable(indirect | uncertain | trap_functions, functions)
    strict_clean_noalloc = all_ids - reached_noalloc - reverse_reachable(indirect | uncertain | trap_functions, functions, alloc_ids) - alloc_ids
    directly = {int(s["function_address"], 16) for s in sites}
    directly_noalloc = {int(s["function_address"], 16) for s in sites if s["kind"] != "alloc"} - alloc_ids
    proper = [f for f in functions if f.symbol_type == "STT_FUNC"]
    aster = [f for f in proper if crates.symbol(f.name) == "aster-core"]
    kind_group = {kind: dict(Counter(s["source_crate_group"] for s in sites if s["kind"] == kind)) for kind in KINDS}
    aster_sites = [s for s in sites if s["source_crate"] == "aster-core"]
    module_kind = {module: dict(Counter(s["kind"] for s in aster_sites if s["source_module"] == module)) for module in sorted({s["source_module"] for s in aster_sites})}
    sink_inventory = [dict(address=hex(f.address), name=f.name, aliases=f.aliases, kind=f.sink,
                           size=f.size, evidence=f.evidence, nonalloc_sink=f.nonalloc_sink,
                           cfg_reaches_another_sink=must_hit_sink(f, {s.address for s in sinks if s is not f}, owner, allow_returning_calls=True)) for f in sinks]
    summary = dict(schema_version=1, elf=str(args.elf), sha256=digest,
                   audit_script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), elf_bytes=len(elf.data),
                   entry_address=hex(elf.entry), source_root=str(args.root),
                   tools=dict(objdump=run(["rust-objdump", "--version"], capture_output=True).stdout.splitlines()[0],
                              nm=run(["rust-nm", "--version"], capture_output=True).stdout.splitlines()[0], symbolizer=symbolizer_version),
                   total_functions=len(proper), function_symbol_aliases=diagnostics["raw_stt_func_symbols"],
                   assembly_label_regions=len(functions)-len(proper), total_graph_nodes=len(functions),
                   text_bytes=sum(s["size"] for s in elf.sections if s["name"] == ".text"),
                   executable_sections=[{k:s[k] for k in ("name", "address", "size")} for s in elf.sections if s["flags"] & 4],
                   panic_call_sites=len(sites), alloc_call_sites=sum(s["kind"] == "alloc" for s in sites),
                   unique_direct_edges=sum(len(f.edges) for f in functions),
                   indirect_call_sites=sum(f.indirect_calls for f in functions), indirect_jump_sites=sum(f.indirect_jumps for f in functions),
                   cross_function_conditional_transfers=sum(i.conditional for f in functions for i, _ in f.transfers),
                   cross_function_fallthrough_transfers=sum(i.mnemonic == "fallthrough" for f in functions for i, _ in f.transfers),
                   nonentry_sink_transfers=sum(not s["target_is_entry"] for s in sites),
                   sites_by_kind=dict(Counter(s["kind"] for s in sites)), sites_by_kind_source_group=kind_group,
                   aster_core_source_sites=len(aster_sites),
                   aster_core_symbol_sites=sum(s["symbol_crate"] == "aster-core" for s in sites),
                   aliases_cross_crate=sum(len({crates.symbol(n) for n in f.aliases}) > 1 for f in proper), aster_core_by_module_kind=module_kind,
                   aster_core_top_functions=Counter(s["function"] for s in aster_sites).most_common(25),
                   aster_core_top_files=Counter(s["source_file"] for s in aster_sites).most_common(25),
                   including_alloc=dict(overall=metric(proper, reached, local_clean, strict_clean, directly),
                                        aster_core=metric(aster, reached, local_clean, strict_clean, directly)),
                   excluding_alloc=dict(overall=metric(proper, reached_noalloc, local_clean_noalloc, strict_clean_noalloc, directly_noalloc),
                                        aster_core=metric(aster, reached_noalloc, local_clean_noalloc, strict_clean_noalloc, directly_noalloc)),
                   sink_inventory=sink_inventory, code_size_proxy=block_proxy(functions, sites),
                   direct_traps=[dict(function=f.name, function_address=hex(f.address), addresses=[hex(a) for a in f.trap_addresses]) for f in functions if f.trap_addresses],
                   attribution=dict(missing_innermost_line=sum(not s["innermost"]["line"] for s in sites),
                                    missing_outermost_line=sum(not s["outermost"]["line"] for s in sites),
                                    multiple_frames=sum(len(s["frames"]) > 1 for s in sites),
                                    symbol_core_source_elsewhere=sum(s["symbol_crate"] == "aster-core" and s["source_crate"] != "aster-core" for s in sites)),
                   diagnostics=diagnostics, sample_seed=args.seed,
                   sample_eligible_sites=sum(s["source_crate"] == "aster-core" and s["innermost"]["line"] > 0 for s in sites),
                   trap_instruction_count=sum(len(f.trap_addresses) for f in functions),
                   functions_reaching_traps=len(reverse_reachable(trap_functions, functions) & {f.address for f in proper}),
                   sample=sample_sources(sites, crates, args.seed))
    review_path = HERE / "sample_review.json"
    if review_path.exists():
        reviews = json.loads(review_path.read_text())
        if reviews["elf_sha256"] == digest and reviews["seed"] == args.seed:
            for sample in summary["sample"]:
                if sample["address"] in reviews["constructs"]:
                    sample["construct"] = reviews["constructs"][sample["address"]]
    graph_rows = []
    for f in functions:
        graph_rows.append(dict(address=hex(f.address), name=f.name, aliases=f.aliases, size=f.size,
                               symbol_type=f.symbol_type, section=f.section, inferred_size=f.inferred_size,
                               symbol_crate=crates.symbol(f.name), edges=[hex(a) for a in sorted(f.edges)],
                               indirect_calls=f.indirect_calls, indirect_jumps=f.indirect_jumps,
                               unresolved=f.unresolved, cfg_complete=f.cfg_complete, sink_kind=f.sink,
                               trap_addresses=[hex(a) for a in f.trap_addresses],
                               directly_contains_site=f.address in directly,
                               reaches_sink=f.address in reached, reaches_nonalloc_sink=f.address in reached_noalloc,
                               local_no_path_no_indirect=f.address in local_clean,
                               local_no_nonalloc_path_no_indirect=f.address in local_clean_noalloc,
                               strict_closed_direct_graph_clean=f.address in strict_clean,
                               strict_closed_direct_graph_clean_noalloc=f.address in strict_clean_noalloc))
    write_jsonl(results / "functions.jsonl.gz", graph_rows, compress=True)
    sites_path = results / "sites.jsonl"
    write_jsonl(sites_path, sites)
    compressed_path = results / "sites.jsonl.gz"
    if sites_path.stat().st_size > 5 * 1024 * 1024:
        with sites_path.open("rb") as source, gzip.open(compressed_path, "wb") as out:
            shutil.copyfileobj(source, out)
        sites_path.unlink()
        sites_path = compressed_path
    else:
        compressed_path.unlink(missing_ok=True)
    summary["sites_file"] = sites_path.name
    summary["temporary_bytes_before_cleanup"] = sum(p.stat().st_size for p in tmp.iterdir() if p.is_file())
    summary["retained_result_bytes_before_summary"] = sum(p.stat().st_size for p in results.iterdir() if p.is_file())
    final_stat = args.elf.stat()
    if (initial_stat.st_size, initial_stat.st_mtime_ns, initial_stat.st_ino) != (final_stat.st_size, final_stat.st_mtime_ns, final_stat.st_ino):
        raise RuntimeError("Input ELF changed during audit; rerun on a stable file")
    (results / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    write_report(summary, results / "REPORT.md")
    if not args.keep_tmp:
        for name in ("symbols.txt", "disassembly.txt", "addresses.txt", "lines.txt"):
            (tmp / name).unlink(missing_ok=True)
    print(json.dumps({k: summary[k] for k in ("total_functions", "text_bytes", "panic_call_sites", "alloc_call_sites", "aster_core_source_sites", "indirect_call_sites", "indirect_jump_sites", "including_alloc", "excluding_alloc")}, indent=2))
    return summary


def table(headers, rows):
    def escape(value):
        return str(value).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("|", "\\|").replace("\n", " ")
    return "\n".join(["| " + " | ".join(map(escape, headers)) + " |",
                      "| " + " | ".join("---" for _ in headers) + " |"] +
                     ["| " + " | ".join(map(escape, row)) + " |" for row in rows])


def write_report(s, path):
    parts = ["# Release kernel binary panic audit", "",
             f"Input: `{s['elf']}`  \nSHA-256: `{s['sha256']}`.",
             "This is a static binary census and direct-control-flow analysis, not a proof that the kernel is panic-free. No kernel-entry-point completeness argument or indirect target analysis is supplied.",
             "## Image and control flow", table(["Measure", "Value"], [
                 ["Distinct STT_FUNC entry addresses", s["total_functions"]],
                 ["Function symbol aliases", s["function_symbol_aliases"]],
                 ["Additional assembly label regions", s["assembly_label_regions"]],
                 ["Function addresses with aliases assigned to different crates", s["aliases_cross_crate"]],
                 [".text bytes", s["text_bytes"]],
                 ["Unique direct graph edges", s["unique_direct_edges"]],
                 ["Panic call/jmp sites (all kinds)", s["panic_call_sites"]],
                 ["Allocation-kind sites (excluded by assumption)", s["alloc_call_sites"]],
                 ["Non-allocation sites", s["panic_call_sites"] - s["alloc_call_sites"]],
                 ["Indirect calls / jumps (all regions)", f"{s['indirect_call_sites']} / {s['indirect_jump_sites']}"],
                 ["Cross-function conditional branches / fallthrough", f"{s['cross_function_conditional_transfers']} / {s['cross_function_fallthrough_transfers']}"],
                 ["Non-entry sink targets", s["nonentry_sink_transfers"]]]),
             "Counts below use distinct STT_FUNC addresses; aliases share a node. Assembly STT_NOTYPE regions are included in graph propagation and separately counted. The strict clean metric also rejects unmangled symbols and overlapping symbol ranges, because their assembly control-flow contracts are unvalidated. Symbol crate is a heuristic: the leading type/module, not any occurrence in a generic argument. For trait implementations on foreign types this may differ from the implementation crate; aliases use a deterministic lexicographically first representative. Source crate means the innermost DWARF file's nearest Cargo manifest (standard-library and registry paths handled separately).",
             "## Call sites by sink kind and innermost source crate",
             table(["Kind"] + GROUPS + ["Total"], [[kind] + [s["sites_by_kind_source_group"][kind].get(g, 0) for g in GROUPS] + [s["sites_by_kind"].get(kind, 0)] for kind in KINDS]),
             "Each machine instruction is counted once. Calls between sink helpers are included; `containing_function_is_sink` permits filtering them. An ordinary `assert!` often lowers to an explicit panic API, whereas `assert_eq!` can use `assert_failed`; these are sink kinds, not source-syntax counts. A Result `expect` and `unwrap` can use the same `unwrap_failed` sink; the kind is the binary API, not necessarily the exact Rust syntax. `error_type` preserves its monomorphized type, when present; the shared inner helper has none.",
             "## aster-core source attribution",
             f"{s['aster_core_source_sites']} sites have innermost source in aster-core; these can reside in symbols owned by other crates after monomorphization/inlining. Separately, {s['aster_core_symbol_sites']} sites occur in aster-core-owned symbols, including inline standard-library failures. `nearest_aster_core_frame` retains the closest available nonzero aster-core source frame without changing innermost attribution.",
             table(["Module"] + KINDS + ["Total"], [[module] + [counts.get(k, 0) for k in KINDS] + [sum(counts.values())] for module, counts in s["aster_core_by_module_kind"].items()]),
             "### Top 25 containing functions (aster-core source sites)",
             "Counts are grouped by demangled containing-function name, pooling duplicate names at distinct addresses. These tables use innermost source attribution, not symbol ownership.",
             table(["Function", "Sites"], s["aster_core_top_functions"]),
             "### Top 25 source files", table(["File", "Sites"], s["aster_core_top_files"]),
             "## Function reachability"]
    for mode, label in [("including_alloc", "Including allocation failures"), ("excluding_alloc", "Excluding allocation failures")]:
        rows = []
        for scope, metrics in s[mode].items():
            for key in ("directly_contains_site", "can_reach_sink", "local_no_path_no_indirect", "no_direct_path_with_local_indirect", "strict_closed_direct_graph_clean"):
                m = metrics[key]
                rows.append([scope, metrics["functions"], key, m["count"], f"{m['fraction']:.2%}"])
        parts.extend([f"### {label}", table(["Symbol scope", "Functions", "Metric", "Count", "Fraction"], rows)])
    parts.extend([table(["Symbol scope", "Indirect call sites", "Indirect jump sites"], [[scope, m["indirect_call_sites"], m["indirect_jump_sites"]] for scope, m in s["including_alloc"].items()]),
                  "`local_no_path_no_indirect` is the requested local criterion, **not a sound panic-freedom proof**: a direct callee may itself dispatch indirectly. `strict_closed_direct_graph_clean` additionally excludes every function that directly reaches an indirect transfer, unresolved instruction/transfer, incomplete function coverage, or unvalidated assembly region. It is a stronger result within this graph abstraction, not a formal machine-code proof. Hardware faults, interrupt handlers, unwinding/exception edges, decoding correctness and the completeness of sink recognition remain outside that claim.",
                  "Reachability includes each sink itself (zero-length paths). Inline UD2/UD1 instructions are reported separately and excluded from the strict clean set; they are not themselves call/jmp sites. Their mere presence does not make a function a sink. Allocation exclusion blocks allocation sink nodes and traversal through them; merely omitting allocation seeds would incorrectly reintroduce them through their calls to panic_fmt/abort. The caller remains subject to all its other branches. The direct-site metric without allocation also excludes allocation sink bodies. Capacity overflow and raw_vec::handle_error are excluded as requested, although abundant memory alone does not rule out invalid/overflowing capacity requests. Other aborts/invariant failures inside allocation routines remain included.",
                  "## Sink identification and evidence",
                  "Named failure APIs are matched by their defining path, never a generic substring such as 'panic'. The actual handler chain was inspected: core::panicking::panic_fmt → __rustc::rust_begin_unwind → __ostd_panic_handler → aster_core::thread::oops::panic_handler. The linked handler overrides OSTD's weak default. OSTD abort calls poweroff with Failure. The additional named helpers panic_arc_overflow, panic_on_ord_violation, panic_page_convert_error and slice copy length mismatch were inspected in the toolchain/repository sources. PanicInfo/Location formatting, print_stack_trace::callback, and catch_unwind are not sinks merely because their names mention panic. The complete accepted inventory is below; discovery of additional wrappers does not presume that every transitive caller is a sink.",
                  "Other wrappers are discovered by a least fixed point on instruction successors: all modeled paths from entry must reach a known sink or UD2/UD1, with no return, unresolved transfer, indirect transfer, or unproved cycle along those paths. Discovery rejects ordinary non-sink calls. This is essential: a call to a scheduler or successful poweroff followed by unreachable! does not imply unconditional panic. The relaxed diagnostic for already-named sinks assumes preceding direct calls return and is not used to add wrappers. This local CFG rule remains incomplete; it is not a general termination proof. Allocation-only wrappers are labeled alloc only when this test cannot establish a non-allocation failure. Sink names and per-symbol evidence follow; cfg_reaches_another_sink in summary.json independently records the structural check for named seeds.",
                  table(["Kind", "Address", "Bytes", "Symbol", "Evidence"], [[f["kind"], f["address"], f["size"], f["name"], f["evidence"]] for f in s["sink_inventory"]]),
                  "## Code-size estimate",
                  f"**{s['code_size_proxy']['bytes']:,} bytes** in {s['code_size_proxy']['blocks']:,} decoded straight-line fragments ending at a sink call/jmp ({s['code_size_proxy']['bytes'] / s['text_bytes']:.2%} of .text); sink transfer instructions alone occupy **{s['code_size_proxy']['sink_transfer_instruction_bytes']:,} bytes**. Fragments start at entry/branch targets or after a call/branch. This is a reproducible local footprint proxy, not an estimate of bytes that the linker could remove: it can overcount shared setup and undercount preceding guards, argument setup split by calls, sink bodies, messages, location records and alignment. No strings/location ownership claim is made. All sink transfers in this image are CALL instructions; tail JMP handling is implemented and regression-tested, but adds no sites in this image.",
                  "## Reproducible source cross-check",
                  f"Uniform random sample of 15 distinct sites from the {s['sample_eligible_sites']} sites with innermost source crate aster-core and a nonzero DWARF line, sorted by address before sampling, Python Random seed {s['sample_seed']}. Sites whose line is zero are in the census but cannot be line-checked and are excluded from this sample. The source line and ±3 lines were opened; notes are manual observations, not automatic syntax classifications. Source/ELF correspondence relies on this checkout matching the build; DWARF is not a source-content attestation.",
                  table(["Site", "Kind", "Innermost source", "Observed Rust construct"], [[v["address"], v["kind"], f"{v['file']}:{v['line']}", v["construct"]] for v in s["sample"]]),
                  "## Approximations, direction and scope",
                  "* Direct edges include call, inter-function jmp, cross-function conditional branches, and fallthrough. Intra-function jumps are CFG edges, not tail calls. A transfer into a function interior maps to its containing symbol, over-approximating whole-function behavior. All syntactic edges are included, including infeasible branches, so direct reachability can over-approximate executable paths. Edges after nonreturning calls or exception landing pads can likewise be infeasible; they are retained conservatively.",
                  "* Indirect calls/jumps are counted separately and never guessed. This under-approximates full reachability. Jump tables are counted as indirect jumps even when they stay inside one function, which makes the strict clean set smaller. No dispatch/vtable/interrupt/unwind target resolution is performed.",
                  "* Inlining places a callee's panic instruction in the caller's symbol. Every available DWARF inline frame is preserved, innermost and outermost are both explicit. Limited line tables may omit inline ancestry; no ancestry is invented. LLVM cold-block/site merging can merge multiple source failures into one instruction, so this is a machine-site census and can undercount source constructs. Outlined cold functions have separate graph nodes; their source can be unknown or compiler-generated.",
                  "* STT_FUNC ranges come from ELF sizes, aliases are coalesced, zero-size and uncovered assembly labels receive inferred boundaries. Their safety is not certified. Overlapping ranges assign each instruction to the latest entry address; fallthrough links shared suffixes, and both entries are excluded from the strict clean set. .bsp_boot/.ap_boot can contain mixed 16/32/64-bit code/data; objdump's x86-64 decoding there is not a valid boot proof. Unowned padding/data is reported separately. UD2/UD1 inside function ranges are separately reported as potential failure origins (possibly unreachable, hence over-approximation); INT3 padding and ordinary HLT are not automatically panic sinks. CPU exceptions/debug traps and arbitrary termination mechanisms can therefore be missed.",
                  "* Named sinks rely on inspected runtime contracts and symbol names. Structural discovery is deliberately incomplete for cycles, indirect dispatch and unsupported instructions. Unknown panic mechanisms or failure paths hidden in assembly can cause undercounting. The low TCB still includes this parser, ELF symbols/DWARF, rust-objdump's decoder and addr2line; formal verification would need to validate these or replace them with checked certificates.",
                  "* Allocation exclusion is an explicit path assumption, not derived from the binary. No kernel entry-point set has been proved complete, and direct reachability is syntactic rather than a feasibility proof. Compiler correctness alone is not sufficient for this prototype to certify the entire kernel.",
                  "### Attribution and decoding diagnostics", "```json", json.dumps(dict(attribution=s["attribution"], diagnostics=s["diagnostics"], trap_instruction_count=s["trap_instruction_count"], functions_reaching_traps=s["functions_reaching_traps"], tools=s["tools"]), indent=2), "```",
                  "## Machine-readable artifacts",
                  f"`{s['sites_file']}` contains all sites and complete available inline stacks. `summary.json` contains metrics, sink inventory, sample source excerpts and provenance. `functions.jsonl.gz` contains each graph node, aliases, direct successors, indirect counts, unresolved transfers and membership flags for the reachability/clean sets. Temporary disassembly/symbolizer files are removed by default."])
    validation_path = path.parent / "validation.json"
    if validation_path.exists():
        validation = json.loads(validation_path.read_text())
        if (validation.get("elf_sha256"), validation.get("audit_script_sha256")) == (s["sha256"], s["audit_script_sha256"]):
            parts.extend(["## Validation", table(["Check", "Result"], [[key, value] for key, value in validation["checks"].items()]),
                          "See validation.json for the validation implementation hash. All 15 manually reviewed source excerpts are stored in summary.json."])
    path.write_text("\n\n".join(parts) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--elf", type=Path, default=DEFAULT_ELF)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--seed", type=int, default=20261223)
    parser.add_argument("--keep-tmp", action="store_true")
    args = parser.parse_args()
    args.elf, args.root = args.elf.resolve(), args.root.resolve()
    analyze(args)


if __name__ == "__main__":
    main()
