#!/usr/bin/env python3
"""Lists, from a MIR dump of the crate, everything that can transfer control out of a
function body: calls (by callee), `drop` terminators (by type), `assert` terminators
(by message), and calls through a function pointer or a trait object.

Usage: mir_audit.py <plain.mir>
"""
import collections, re, sys

text = open(sys.argv[1]).read()
bodies = re.split(r"\n(?=(?:fn|const|static|promoted) )", "\n" + text)
calls, drops, asserts, indirect, consts = (collections.Counter() for _ in range(5))
nfn = 0

def callee_of(line):
    """Splits `_x = callee(args) -> [return: ..]` at the parenthesis that opens the
    argument list (types in the callee may contain parentheses themselves)."""
    head = re.split(r" -> (?:\[return|bb\d|unwind)", line)[0]
    if not head.endswith(")"):
        return None
    depth = 0
    for i in range(len(head) - 1, -1, -1):
        depth += head[i] == ")"
        depth -= head[i] == "("
        if depth == 0:
            return head[:i].split(" = ", 1)[-1]
    return None

for chunk in bodies:
    chunk = chunk.strip("\n")
    if not chunk:
        continue
    name = chunk.split("\n")[0]
    is_fn = name.startswith("fn ")
    nfn += is_fn
    for line in chunk.split("\n"):
        line = line.strip()
        if not re.search(r" -> (?:\[return|bb\d|unwind)|^drop\(|^assert\(", line):
            continue
        if not is_fn:
            consts["evaluated at compile time: " + line.split("(")[0].split(" = ")[-1][-40:]] += 1
        elif line.startswith("drop("):
            var = re.search(r"drop\((_\d+)\)", line).group(1)
            decl = re.search(r"let (?:mut )?%s: ([^;]+);" % var, chunk)
            drops[decl.group(1).strip() if decl else var] += 1
        elif line.startswith("assert("):
            asserts[re.sub(r'.*"(.*?)".*', r"\1", line)[:70]] += 1
        else:
            callee = callee_of(line)
            if callee is None:
                continue
            if re.match(r"(?:move |copy )?_\d+$", callee):
                indirect["through a function pointer: " + callee] += 1
            elif "dyn " in callee:
                indirect["through a trait object: " + callee] += 1
            else:
                calls[re.sub(r"(?<![\w>:])(?:[a-z_][a-z0-9_]*::)+(?=[A-Za-z_\[(]|<impl)", "", callee)] += 1

def show(title, c):
    print(f"\n{title}: {sum(c.values())} sites, {len(c)} distinct")
    for k, v in sorted(c.items(), key=lambda kv: (-kv[1], kv[0])):
        print(f"  {v:3d}  {k}")

print(f"function bodies: {nfn}")
show("calls", calls)
show("drop terminators (by type of the dropped place)", drops)
show("assert terminators", asserts)
show("indirect calls", indirect)
show("in constants (not part of any function body)", consts)
